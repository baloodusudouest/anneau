# L'Anneau 0.27.0 — des conteneurs mis à jour ensemble

Décision du propriétaire, 21/12/2026 : dans « Applis à mettre à jour », Immich se met à jour d'un seul geste.

## Ce que fait l'Anneau

- Une ligne « Immich » dès que l'un des deux conteneurs a une nouvelle image ; bouton « Mettre à jour Immich » ; deux confirmations (conteneurs protégés).
- Avant tout appel, chaque membre est relu chez Portainer (présent, étiquette de la stack, Watchtower permis). Un seul refus : rien ne part.
- `immich_server` d'abord, puis `immich_machine_learning`. Dans la stack, le serveur ne dépend pas de l'apprentissage (`depends_on` : base et cache seulement), et c'est lui qui migre la base : s'il échoue, l'apprentissage reste à la version qui allait avec l'ancien serveur.
- Le second n'est lancé que si le premier a fini (nouvelle image en marche, ou « déjà à jour »). Sinon la ligne dit la raison et « pas lancé ».
- Aucun membre ne se met à jour seul depuis l'Anneau : 409 « … se met à jour avec Immich ».
- Une ligne au Journal pour le geste, à la fin.

## Définir les groupes

Rubrique `groupes:` de `services.yaml` (noms exacts des conteneurs, dans l'ordre de mise à jour, au moins deux, chacun dans un seul groupe) :

```yaml
groupes:
  - { nom: Immich, conteneurs: [immich_server, immich_machine_learning] }
```

Sans cette rubrique, ce groupe d'Immich s'applique. La rubrique le remplace : l'y recopier si on en ajoute un autre ; `groupes: []` n'en laisse aucun. Un groupe vaut pour chaque machine séparément. Tous ses conteneurs doivent exister dans la stack.

## Limites

- La fin d'une étape ne regarde pas l'état de santé du conteneur.
- La mise à jour de 05:00 de Watchtower ignore les groupes.
- La base de données et le cache d'Immich ne sont pas dans le groupe (versions épinglées par empreinte dans la stack).
- Jamais essayé sur la vraie installation.
