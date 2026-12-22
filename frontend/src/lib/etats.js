// 0.28.0 : les états d'une fiche « Connexion » (maison.ETATS_SERVICE, contrat 3) : leur mot et leur voyant, en un seul
// endroit pour les fiches des applis (FichesAppli) et les services de l'Anneau (Liaisons). tests/test_028.py exige que
// chaque état du socle ait les deux.
export const MOTS = {
  repond: 'Répond', ne_repond_pas: 'Ne répond pas', relie: 'Relié', pas_relie: 'Pas relié', importe: 'Importé',
  vide: 'Rien d’importé', attente: 'En attente',
}

export const VOYANTS = {
  repond: 'bg-primary', ne_repond_pas: 'bg-destructive', relie: 'bg-muted-foreground',
  pas_relie: 'border-2 border-muted-foreground', importe: 'bg-primary', vide: 'border-2 border-muted-foreground',
  attente: 'bg-muted-foreground',
}

export const mot = (etat) => MOTS[etat] ?? 'État inconnu'
export const voyant = (etat) => VOYANTS[etat] ?? 'border-2 border-muted-foreground'
