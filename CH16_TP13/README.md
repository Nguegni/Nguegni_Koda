# Chapitre 16 (M13) — Audit de conformité et automatisation NetDevOps (TP13.1 & TP13.2)

- **Binôme** : NGUEGNI ONGOLO Antoine Depadoux (ENX-2026-05028) & NKODA Xavier *(travail réalisé individuellement sur Ch. 9–16 suite à l'empêchement technique du binôme signalé aux encadreurs ; voir rubrique « Qui a fait quoi »)*
- **Module** : ACX401.1 — Sécurité des réseaux pour l'entreprise (ITT3-IR · SUP'PTIC · Académie ENIX)

## Contenu du dossier
- ACX401.1_CH16_Rapport_Audit_Final_CamTrust_Bank_NGUEGNI_ONGOLO.docx / .pdf : rapport d'audit final de CamTrust Bank (synthèse direction générale 2 pages, périmètre/référentiel/méthode, 15 domaines d'audit prouvés M1–M13, conformité légale Lois 2010/012, 2010/013 et 2024/017, plan d'action priorisé sur 12 mois en FCFA, « Qui a fait quoi »).
- ACX401.1_CH16_TP_Lab_NetDevOps_Oxidized_Ansible_Batfish_NGUEGNI_ONGOLO.docx / .pdf : compte rendu TP13.1 (Oxidized + Git diff/rollback + règles Wazuh 100400/100401) et TP13.2 (durcissement R-KRIBI < 5 min + 7 contrôles matrice M4 Batfish/ACL + détection erreur volontaire).
- infra-camtrust/ et ACX401.1_CH16_infra-camtrust_NGUEGNI_ONGOLO.zip : dépôt d'infrastructure NetDevOps complet (inventaire, group_vars/host_vars, coffres chiffrés Ansible Vault AES256, playbooks validés, Oxidized, Wazuh, snapshots Kribi, tests Batfish, README procédure de changement — aucun secret en clair).