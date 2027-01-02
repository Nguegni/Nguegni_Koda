# infra-camtrust — Depot NetDevOps de CamTrust Bank (ACX401.1 · M13)

- **Etudiant** : NGUEGNI ONGOLO Antoine Depadoux (ITT3-IR · SUP'PTIC · ENX-2026-05028)
- **Contexte** : Automatisation du durcissement, versionnage de configuration et verification avant deploiement pour les agences CamTrust Bank (Yaounde, Douala, Garoua, Kribi, Bafoussam).

## Arborescence du depot

- `ansible.cfg` : configuration locale Ansible (`host_key_checking = True`, `command_timeout = 60`).
- `inventaire.yml` : groupes `agences_ios` (Cisco IOS) et `agences_vyos` (VyOS).
- `group_vars/` et `host_vars/kribi.yml` : parametres communs, variables specifiques Kribi et coffres chiffres Ansible Vault (`vault.yml`).
- `playbooks/durcissement-ios.yml` : durcissement complet M3/NSA d'un routeur d'agence IOS en moins de 5 minutes.
- `playbooks/timeout-inactivite-pssi.yml` : regle PSSI d'inactivite 10 minutes sur IOS (`exec-timeout 10 0`) et VyOS (`set system login timeout 600`).
- `playbooks/durcissement-test-corrige.yml` : playbook corrige de la mini-evaluation pratique.
- `oxidized/` : configuration Oxidized (sans mot de passe en clair) et inventaire `router.db`.
- `wazuh/local_rules_oxidized_100400.xml` : regles SIEM `100400` / `100401` sur derive de configuration.
- `snapshot/configs/` et `tests/verify_batfish_kribi.py` : verification Batfish / matrice de flux M4 avant deploiement.

## Procedure officielle de changement (cycle NetDevOps — TP13.2 Etape 4)

1. **Creation d'une branche Git dediee** : `git checkout -b chg/YYYYMMDD-objet` (aucun commit direct sur `main`).
2. **Modification declarative et controle secrets** : mise a jour des variables/playbooks, chiffrement des secrets dans Ansible Vault, verification obligatoire `git grep -i password` (0 resultat en clair).
3. **Relecture par un pair (Merge/Pull Request)** : validation de la conformite PSSI et du respect de l'idempotence (`save_when: modified`).
4. **Verification pre-deploiement Batfish** : execution de `tests/verify_batfish_kribi.py` contre la matrice de flux M4 (refus bloquant si un flux interdit est ouvert ou si un flux metier est casse).
5. **Simulation a blanc (`--check --diff`)** :
   ```bash
   ansible-playbook -i inventaire.yml playbooks/durcissement-ios.yml --ask-vault-pass --check --diff
   ```
6. **Application sur un equipement pilote** (`--limit kribi`), verification fonctionnelle et seconde execution confirmant `changed=0` (idempotence).
7. **Deploiement progressif sur le parc** apres validation du pilote.
8. **Enregistrement automatique par Oxidized & correlation SIEM** : capture post-changement dans `configs.git`, verification du `git diff` et rapprochement avec l'alerte Wazuh `100400` dans la fenetre de maintenance autorisee.
9. **Cloture de la demande de changement** : archivage du numero de commit, du diff Oxidized et du compte rendu de test.
