# L'Anneau 0.29.0 — firmware d'appareils flashés à la main

Demande du propriétaire, 30/12/2026 : être prévenu quand un firmware est à installer sur les cadres PicPak.

## Ce que fait l'Anneau

- Rubrique `firmwares:` de `services.yaml` :

```yaml
firmwares:
  - { nom: Cadres PicPak, depot: gottz/open-picpak, branche: root, dossier: firmware, version: 0.6.2, commit: "745c841" }
```

- Avec les images (toutes les 6 h et au bouton), il lit la dernière modification du `dossier` sur la `branche`. Différente de `commit` : une ligne dans « À faire quand tu veux », sans bouton. `dossier/version.txt` donne le numéro.
- Pourquoi un commit et pas une version : ce dépôt n'a ni publication ni étiquette, et son firmware a changé plusieurs fois sous le même numéro.

## Limites

- Les cadres n'envoient pas leur version : `version` et `commit` se changent à la main dans `services.yaml` après le flashage.
- Une modification du dossier n'est pas toujours utile (documentation) : lire l'historique avant de flasher.
- Il faut Portainer relié, comme pour toute la liste. Jamais essayé sur la vraie installation.
