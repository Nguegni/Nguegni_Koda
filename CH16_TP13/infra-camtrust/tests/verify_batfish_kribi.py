#!/usr/bin/env python3
"""
Verification de la matrice de flux de l'agence de Kribi (TP13.2 - Etape 3).
- Mode serveur Batfish : python verify_batfish_kribi.py --host <ip-batfish> --snapshot snapshot
- Mode analyseur ACL IOS hors-ligne : python verify_batfish_kribi.py --offline <fichier.cfg>
"""
import argparse
import ipaddress
import re
import sys
from pathlib import Path

TESTS_MATRICE = [
    # (id, description, filter_name, proto, src_ip, dst_ip, dst_port, expected)
    ("T1", "Guichet -> R-KRIBI SSH (interdit M4)", "ADMIN-SSH", "tcp", "10.40.20.15", "10.40.99.1", 22, "DENY"),
    ("T2", "Back-office -> R-KRIBI SSH (interdit M4)", "ADMIN-SSH", "tcp", "10.40.10.20", "10.40.99.1", 22, "DENY"),
    ("T3", "Bastion siege -> R-KRIBI SSH (F07 autorise)", "ADMIN-SSH", "tcp", "10.10.99.10", "10.40.99.1", 22, "PERMIT"),
    ("T4", "Guichet -> Core banking HTTPS (F04 autorise)", "ZONE-GUICHETS-IN", "tcp", "10.40.20.15", "10.10.100.15", 443, "PERMIT"),
    ("T5", "Guichet -> Base Core banking Oracle 1521 (interdit)", "ZONE-GUICHETS-IN", "tcp", "10.40.20.15", "10.10.110.10", 1521, "DENY"),
    ("T6", "Invites Wi-Fi -> Siege 10.10.100.15 (interdit)", "ZONE-INVITES-IN", "tcp", "10.40.50.25", "10.10.100.15", 443, "DENY"),
    ("T7", "Invites Wi-Fi -> Internet HTTPS (F09 autorise)", "ZONE-INVITES-IN", "tcp", "10.40.50.25", "198.51.100.10", 443, "PERMIT"),
]


def wildcard_match(ip_str: str, net_str: str, wild_str: str) -> bool:
    ip_int = int(ipaddress.IPv4Address(ip_str))
    net_int = int(ipaddress.IPv4Address(net_str))
    wild_int = int(ipaddress.IPv4Address(wild_str))
    mask_int = (~wild_int) & 0xFFFFFFFF
    return (ip_int & mask_int) == (net_int & mask_int)


def parse_ios_acls(cfg_text: str):
    acls = {}
    vty_acl = None
    cur_acl = None
    cur_type = None
    in_vty = False
    for raw in cfg_text.splitlines():
        line = raw.rstrip()
        m_acl = re.match(r"^ip access-list (standard|extended) (\S+)", line)
        if m_acl:
            cur_type, cur_acl = m_acl.group(1), m_acl.group(2)
            acls[cur_acl] = {"type": cur_type, "rules": []}
            in_vty = False
            continue
        if line.startswith("line vty"):
            cur_acl = None
            in_vty = True
            continue
        if not line.startswith(" "):
            cur_acl = None
            in_vty = False
            continue
        stripped = line.strip()
        if cur_acl and (stripped.startswith("permit ") or stripped.startswith("deny ")):
            acls[cur_acl]["rules"].append(stripped)
        elif in_vty:
            m_ac = re.match(r"^access-class (\S+) in", stripped)
            if m_ac:
                vty_acl = m_ac.group(1)
    return acls, vty_acl


def eval_acl(acls, vty_acl, filter_name, proto, src_ip, dst_ip, dst_port):
    if filter_name == "ADMIN-SSH" and vty_acl != "ADMIN-SSH":
        return "PERMIT", "AUCUN access-class ADMIN-SSH sur line vty 0 4 (ouvert par defaut)"
    if filter_name not in acls:
        return "PERMIT", f"ACL {filter_name} absente de la configuration"
    acl = acls[filter_name]
    for rule in acl["rules"]:
        parts = rule.split()
        action = parts[0].upper()
        if acl["type"] == "standard":
            if parts[1] == "any":
                return action, rule
            if parts[1] == "host" and src_ip == parts[2]:
                return action, rule
            if len(parts) >= 3 and wildcard_match(src_ip, parts[1], parts[2]):
                return action, rule
        else:
            r_proto = parts[1]
            if r_proto != "ip" and r_proto != proto:
                continue
            idx = 2
            if parts[idx] == "any":
                src_ok = True
                idx += 1
            elif parts[idx] == "host":
                src_ok = (src_ip == parts[idx + 1])
                idx += 2
            else:
                src_ok = wildcard_match(src_ip, parts[idx], parts[idx + 1])
                idx += 2
            if not src_ok:
                continue
            if parts[idx] == "any":
                dst_ok = True
                idx += 1
            elif parts[idx] == "host":
                dst_ok = (dst_ip == parts[idx + 1])
                idx += 2
            else:
                dst_ok = wildcard_match(dst_ip, parts[idx], parts[idx + 1])
                idx += 2
            if not dst_ok:
                continue
            if idx < len(parts) and parts[idx] == "eq":
                if int(parts[idx + 1]) != dst_port:
                    continue
            return action, rule
    return "DENY", "implicit deny any"


def run_offline(cfg_path: Path):
    text = cfg_path.read_text(encoding="utf-8")
    acls, vty_acl = parse_ios_acls(text)
    print(f"=== Verification matrice M4 sur : {cfg_path.name} ===")
    print(f"{'ID':<4} {'Filtre':<18} {'Flux':<34} {'Attendu':<8} {'Obtenu':<8} {'Verdict':<6} Regle correspondante")
    print("-" * 115)
    failures = 0
    for tid, desc, fname, proto, src, dst, port, exp in TESTS_MATRICE:
        act, rule = eval_acl(acls, vty_acl, fname, proto, src, dst, port)
        ok = (act == exp)
        if not ok:
            failures += 1
        verdict = "PASS" if ok else "FAIL"
        flux = f"{src} -> {dst}:{port}/{proto}"
        print(f"{tid:<4} {fname:<18} {flux:<34} {exp:<8} {act:<8} {verdict:<6} {rule}")
    print(f"Bilan : {len(TESTS_MATRICE) - failures}/{len(TESTS_MATRICE)} controles conformes ({failures} echec(s)).")
    return failures


def run_batfish(host: str, snapshot_dir: str):
    from pybatfish.client.session import Session
    from pybatfish.datamodel import HeaderConstraints
    bf = Session(host=host)
    bf.set_network("camtrust")
    bf.init_snapshot(snapshot_dir, name="kribi", overwrite=True)
    failures = 0
    for tid, desc, fname, proto, src, dst, port, exp in TESTS_MATRICE:
        r = bf.q.testFilters(
            headers=HeaderConstraints(srcIps=src, dstIps=dst, ipProtocols=[proto.upper()], dstPorts=str(port)),
            filters=fname,
        ).answer().frame()
        act = r["Action"].iloc[0] if not r.empty else "NO_MATCH"
        line = r["Line_Content"].iloc[0] if not r.empty else "-"
        ok = (act == exp)
        if not ok:
            failures += 1
        print(f"{tid} | {fname} | {src}->{dst}:{port} | attendu={exp} | obtenu={act} | {'PASS' if ok else 'FAIL'} | {line}")
    return failures


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--host", help="Adresse du serveur Batfish")
    p.add_argument("--snapshot", default="snapshot")
    p.add_argument("--offline", help="Fichier de configuration IOS a verifier hors-ligne")
    args = p.parse_args()
    if args.offline:
        rc = run_offline(Path(args.offline))
        sys.exit(0 if rc == 0 else 1)
    elif args.host:
        rc = run_batfish(args.host, args.snapshot)
        sys.exit(0 if rc == 0 else 1)
    else:
        print("Specifiez --host <ip> ou --offline <config.cfg>")
        sys.exit(2)
