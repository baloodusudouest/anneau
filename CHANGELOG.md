# Journal des versions

## 0.31.0 — 30 décembre 2026 (version du firmware et ses changements)

**Demande du propriétaire** (30/12/2026) : voir la version du firmware des cadres PicPak face à celle publiée, et ses changements en un clic.

- Réglages › Services › Versions : « Appareils flashés à la main », une ligne par rubrique `firmwares:` (« Installé 0.6.2 · Publié 0.6.2 », « à jour »).
- Un clic ouvre les 30 dernières modifications du firmware, les nouvelles marquées, celle installée aussi, chacune avec son lien GitHub.
- « À faire quand tu veux » : la ligne d'un firmware à installer mène à cette section.
- `GET /api/firmwares` (session, lecture seule), GitHub relu une fois par heure au plus ; marche sans Portainer.

### Jamais essayé sur la vraie installation

- La lecture du vrai dépôt par l'API GitHub depuis le NAS.

## 0.30.0 — 30 décembre 2026 (batteries à recharger)

**Demande du propriétaire** (30/12/2026) : voir dans l'Anneau les cadres PicPak à recharger.

- L'envoi horaire de Home Assistant (`POST /api/ha/etat`) accepte `batteries` : `{nom, groupe, pourcentage, faible}`. Home Assistant tient le seuil.
- « À faire quand tu veux » : une ligne par groupe, la plus vide d'abord (« Cadres PicPak à recharger : Ami porte (0 %) »). Ce n'est pas une panne : l'accueil reste « Tout va bien », rien ne repart vers l'iPhone.
- Un envoi sans `batteries` (ancien package) marche comme avant.

### Jamais essayé sur la vraie installation

- L'envoi du vrai Home Assistant. Après un redémarrage de l'Anneau, la ligne revient au prochain envoi (une heure au plus).

## 0.29.0 — 30 décembre 2026 (firmware des cadres PicPak)

**Demande du propriétaire** (30/12/2026) : l'Anneau dit quand un firmware est à installer sur les cadres PicPak.

- Nouvelle rubrique `firmwares:` de `services.yaml` : firmware d'appareils flashés à la main, suivi sur GitHub.
- « À faire quand tu veux » : une ligne sans bouton quand le dossier du firmware a changé depuis le commit installé, avec le numéro de version s'il a changé. Même vérification que les applis (toutes les 6 h et « Vérifier les mises à jour »).
- GitHub muet : la ligne d'avant reste, la raison est dite dans « Images non vérifiées ».
- Rien n'est flashé par l'Anneau ; aucune route d'ordre ne connaît ces lignes.

### Jamais essayé sur la vraie installation

- La lecture du vrai dépôt par l'API GitHub depuis le NAS.

## 0.28.0 — 22 décembre 2026 (rattrapage du socle 0.18.0)

### Interface

- Fiches des autres applis : nouvel état « En attente » (voyant gris, jamais rouge), avec la phrase qui dit ce qui est attendu.
- Boutons à bascule du socle : choisi en plein, pas choisi en contour. Les filtres de la carte gardent leur propre style ; le bouton « État » suit la règle (or plein quand il est ouvert), l'orange reste pour « à surveiller ».
- Réglages › Stack : « Afficher » / « Masquer » devient la bascule « Valeurs en clair ».
- Journal : une ligne dont l'annulation efface une donnée s'annule par un appui maintenu (un réglage passé de vide à rempli).
- Un seul tableau des états d'une fiche (`lib/etats.js`) ; Liaisons n'annonce plus d'état brut.
- Appui maintenu : un geste confirmé juste après un clic court ne peut plus l'être deux fois.

### Serveur

- Copie du socle 0.18.1 (`maison.py`, `journal.py`, `lib/services/*`, `Button`, `BoutonMaintenu`, `Journal`).
- La copie de nuit du Journal prend l'heure réservée à l'Anneau par le socle (02:30, inchangée).

### Jamais essayé sur la vraie installation

- Une fiche « En attente » venant d'une vraie appli ; l'ajout de la colonne au `journal.db` du NAS au démarrage ; le rendu des boutons sur un vrai iPhone.

## 0.27.0 — 21 décembre 2026 (Immich d'un seul geste)

**Décision du propriétaire** (21/12/2026) : dans « Applis à mettre à jour », Immich se met à jour d'un seul geste.

### Interface

- Une seule ligne « Immich » dès que `immich_server` ou `immich_machine_learning` a une nouvelle image, avec un seul bouton « Mettre à jour Immich » et les deux confirmations des conteneurs protégés. La ligne nomme les deux conteneurs, dit lequel est en cours et, en cas d'échec, lequel n'a pas été lancé.

### Serveur

- Groupes de conteneurs, rubrique `groupes:` de `services.yaml` ; sans elle, le seul groupe est Immich.
- Tous les membres sont contrôlés avant le premier appel à Watchtower. Le serveur passe en premier (c'est lui qui migre la base) ; l'apprentissage n'est lancé que si le serveur a fini. Chaque conteneur a son propre délai de 15 min.
- Un membre seul est refusé (409 « … se met à jour avec Immich »), depuis la liste comme depuis la fiche d'une tuile.
- Une seule ligne au Journal pour le geste, écrite à la fin (les refus restent notés).

### Jamais essayé sur la vraie installation

- La mise à jour des deux conteneurs d'Immich par le vrai Watchtower, l'un après l'autre.
- La fin d'une étape est jugée « nouvelle image et conteneur en marche » (pas à l'état de santé) : un serveur qui redémarre en boucle après sa migration pourrait passer pour fini.
- La mise à jour de 05:00 de Watchtower ne connaît pas les groupes et continue de traiter chaque conteneur.
- Un redémarrage de l'Anneau pendant le geste.

## 0.26.1 — 21 décembre 2026 (accueil sur téléphone)

**Remarque du propriétaire** (capture d'iPhone, Accueil après « Vérifier les mises à jour ») : les boutons « Mettre à jour » sortaient de l'écran à droite ; des conteneurs protégés disaient « l'Anneau ne le touche jamais depuis une fiche » à côté d'un bouton « Mettre à jour » ; « N applis à mettre à jour » était écrit deux fois.

- **Débordement** : un nom long sans espace élargissait toute la liste. Les lignes tiennent à 360 et 390 px : le nom passe à la ligne, le bouton passe sous le texte quand la place manque ; même garde pour « En panne », « À surveiller » et « À faire quand tu veux ».
- **Conteneurs protégés** : règle inchangée (choix du 22/11/2026 : la fiche d'une tuile n'y touche jamais ; la liste des mises à jour propose le bouton avec deux confirmations, et le serveur refuse sans elles). La phrase devient « Conteneur protégé : pas de boutons sur sa fiche ; ici, la mise à jour demande deux confirmations ».
- **Phrase répétée** : sous « Vérifier les mises à jour », le résultat est court (« Vérifié : 5 mises à jour. ») ; le Journal garde sa phrase complète.
- Tests : `tests/test_0261.py`, test d'écran `test_0261_…` (PC, 390 et 360 px : rien de l'accueil ne sort de l'écran).
- **Jamais essayé sur la vraie installation** : l'affichage sur un vrai iPhone, la mise à jour réelle d'un conteneur protégé depuis la liste.

## 0.26.0 — 21 décembre 2026 (lot écrans : charte commune 0.17.x, Journal commun, « Vérifier les mises à jour »)

### Interface

- **Réglages** : plus de surtitre ; le titre de la page est celui du thème, avec « Tous les réglages » et « Revenir à l'Anneau » (majuscule). La barre des thèmes tient dans l'écran (grille de trois sur téléphone, ligne qui passe à la ligne sur PC) : elle ne défile plus de côté. « **Connexions** » devient « **Liaisons** » (l'ancienne adresse `#/reglages/connexions` y mène) ; un sixième thème, **Journal**, porte l'historique commun. La version, en bas, ouvre le changelog (`Changelog.svelte`) ; « Se déconnecter » reste en dernier.
- **Dates communes** (`lib/dates.ts`, `lib/temps.js`) : « 20 déc. 2026, 12:29 » ; le relatif (« il y a 15 s ») seulement pour un état de moins d'un jour. Plus de « il y a 24 j », de « 10/11 » ni de `toLocale…` dans l'interface ; les phrases du serveur (image du conteneur, refus de Watchtower) suivent la même règle.
- **Boutons du socle** partout (`Button`, familles valider / relancer / supprimer, `attente`) ; `tools/controle_boutons.py` passe en CI. Plus de bouton plein grisé : « Enregistrer le homelab », « Chiffrer et ranger », « Utiliser cette paire » sont en **pourtour seul** tant qu'il n'y a rien à faire. Exceptions déclarées avec leur raison dans `tools/boutons_nus_permis.txt` (l'anneau et ses pastilles, la carte, les tuiles de services). Plus de `{@html}` (`IconeTheme.svelte`), aucun `confirm()`. Échelle de tailles `text-mini … text-affiche` partout.
- **Stack et variables**, dans l'ordre : **1. Le homelab** (importer, coller, enregistrer) ; **2. Environnements et variables de la stack** (coller l'environnement de Portainer, « Comparer avec la stack », valeurs ouvertes, variables à coller dans Portainer, homelab avec ses valeurs, liste des variables) ; **3. Chiffrement** (clé, « Chiffrer et ranger », exports). Les listes de noms (« À remplir », « La stack n'utilise plus », « Non remplies », liste des variables attendues) sont des blocs repliables, **un nom par ligne** ; « (laissées de côté dans la copie) » est remplacé par une phrase claire. Les exports chiffrés sont des lignes « Export chiffré · 20 déc. 2026, 12:29 · 9,1 Ko » avec Télécharger et Ouvrir : plus de nom de fichier, plus de bouton radio. La clé privée de l'ouverture se saisit une fois, au-dessus de la liste.
- **Sauvegardes** : le titre et le nombre ne sont plus répétés (le nombre est sur le bloc repliable) ; plus de case « Seulement les applis qui ont changé » ni de « Relire la liste » ; **Restaurer les réglages de l'Anneau** est un bloc à part (pourtour pointillé, marge, phrase d'avertissement), avec les dates communes et des noms lisibles (« Heure de la collecte de nuit », « Adresse du coffre », « Applis en veille »).
- **Accueil** : bouton **« Vérifier les mises à jour »**, toujours visible quand Portainer est relié ; il lance tout de suite la vérification des registres, refuse s'il y en a déjà une en cours, dit le résultat sous le bouton et en laisse une ligne au Journal. « En panne » : titre et pourtour en rouge de la charte (`--destructive`), liste toujours ouverte ; « Pris en compte » est un bouton (famille valider). La liste « À faire quand tu veux » garde son bloc des mises à jour, replié ; son bouton « Vérifier maintenant » est remplacé par celui de l'accueil.
- Contrastes : `--app-texte` (pâle `#e2c98a`, réservé à l'Anneau) pour le texte d'accent ; `test_contrastes` mesure (page / carte) : texte d'accent 11,4 / 10,5, texte 15,8 / 14,4, texte atténué 7,0 / 6,4, rouge `--destructive` 6,8 / 6,2 (seuil 4,5:1).

### Serveur

- **Journal commun** (socle 0.17.6, `app/journal.py`, signé ; `app/maison.py` 0.17.6) : `journal.db` dans le dossier de données, `GET /api/journal`, annulation vérifiée sur la ligne vue. Lignes écrites pour : réglages changés (annulable : l'ancienne valeur revient si rien n'a bougé depuis), clé publique, restauration, export chiffré rangé et ancien export retiré, homelab enregistré, services importés, panne prise en compte, collecte (de nuit ou à la demande), vérification des mises à jour, ordres Portainer (allumer, éteindre, mettre à jour : l'ancien `journal-ecritures.jsonl` est repris une fois, ligne par ligne, sans doublon). Le Journal n'est jamais nécessaire : s'il est en panne, le geste est fait quand même. Purge de nuit (`planifier_purge`).
- **`POST /api/majs/verifier`** : ordre strict (même origine exigée), 404 explicite si Portainer n'est pas relié, **409** si une vérification est déjà en cours (celle de la ronde ou un second toucher), sinon `{…, "resultat": phrase}`. La vérification de la ronde n'écrit au Journal que quand sa phrase change.
- **Même origine** pour toute écriture (`Sec-Fetch-Site`, puis `Origin` comparé à l'adresse servie, sans le schéma) ; les ordres (conteneurs, mises à jour, veille, réveil) gardent la vérification stricte, qui note aussi le refus.
- `GET /api/changelog` (lit `CHANGELOG.md`, copié dans l'image : `COPY CHANGELOG.md` au Dockerfile). `ranger_variables` rend aussi `le` et `retires`. CI : `pyflakes app` et `controle_boutons`.
- Tests : `tests/test_026.py`, `test_themes_js.py` (six thèmes, redirection), `test_019.py` (nouvelles routes classées), quatre tests d'écran (`test_026_…`, PC et iPhone, sans erreur de page ni débordement).
- **Pas dans ce lot** : lire le homelab directement dans le dossier du coffre ; les commentaires dans `homelab.env` ; la période de 6 h.
- **Jamais essayé sur la vraie installation** : le Journal sur le NAS (migration de l'ancien fichier d'ordres, purge de nuit), un vrai clic sur « Vérifier les mises à jour » avec les registres réels (limites de débit, durée), la barre des thèmes sur un vrai iPhone, l'annulation d'un réglage depuis le Journal, la lecture du changelog dans l'image construite, l'ouverture d'un export chiffré avec une vraie clé.

Corrections après relecture (0.26.0, même version) : un ordre refusé n'écrit jamais d'adresse au Journal (phrase fixe « Ordre refusé : il ne vient pas d'une page de l'Anneau », origine externe, une ligne par minute au plus) ; garde « même origine » générale, vérification stricte en plus sous les préfixes d'ordres ; une ligne d'ordre et sa clé de reprise s'écrivent dans une seule transaction (rang libre, reprise qui ignore les lignes postérieures au démarrage) ; `PUT /api/reglages` refuse `cle_publique` et `veille` ; `Button` accepte `pourquoi` (phrase au clic en attente) ; « Vérifié il y a N s » (409) sous 60 s et version publiée gardée 1 h ; export sans nom de fichier ; Journal : déconnexion, retraits de sauvegardes (nombre), « Vu » ; `journal.db` copié chaque nuit (02:30) ; carte et Anneau en `Button` (Anneau.svelte plafonné à cinq boutons dessinés).

## 0.25.0 — 20 décembre 2026 (lot 0 de la charte commune : contrat 3 nouvelle forme, sauvegardes 7 jours + mois, trimestre, année)

- **Charte commune 0.17.0, lot 0** (décision du coffre « 2026-12-20 — Charte commune 0-17-0 »). Copie du socle **0.17.1** : `app/maison.py` (signé), `lib/services/FicheService.svelte` et `Services.svelte` (signés), `lib/dates.ts`, `lib/utils.ts` (échelle des tailles déclarée à tailwind-merge) ; échelle des tailles `--text-*` ajoutée à `app.css` pour les fiches communes. Le reste de l'écran de l'Anneau n'est pas encore passé à la charte (rail, boutons, Journal : lot à part).
- **Fiches « Connexion » des applis, ancienne et nouvelle forme du contrat 3** (`app/fiches.py`, `FichesAppli.svelte`) : une **source importée** (`genre: "source"`) montre son contenu et sa date d'import, voyant plein si importée, **jamais « Vérifier »** ; les **réglages du lien** s'affichent par leur nom (« Réglages de ce lien, dans <appli> : … »), une valeur envoyée par erreur est jetée ; états croisés ramenés à la bonne forme. Une appli d'avant le socle 0.17.1 est lue comme avant.
- **Sauvegardes des réglages** (`app/sauvegardes.py`, `format.md` § 8, choix de Julien du 20/12/2026) :
  - les **7 dernières** sauvegardes de nuit (30 avant), qui ne recopient que les applis **dont les réglages ont changé** (ou dont la dernière copie sortirait des 7 jours) : champ `inchangees` ;
  - une **copie complète du mois, du trimestre et de l'année** (la plus récente de chaque), faite au **premier passage réussi** de la période, une seule copie quand les trois commencent le même jour : champ `complete` ; **10 au plus** ; les 5 dernières faites à la main restent à part, complètes ;
  - une appli **éteinte ou non lue** cette nuit garde sa dernière copie, **reportée** dans la sauvegarde du jour (champ `reportees`, tuile retrouvée par le champ `tuiles`, ou par son nom pour les sauvegardes d'avant) : elle ne sort jamais des sauvegardes ;
  - passage à la 0.25.0 : rien d'automatique n'est retiré avant la première copie complète (la première nuit) ; ensuite les anciennes sauvegardes au-delà des 7 dernières sont retirées ;
  - écran Sauvegardes : « Complète » sur la ligne, chaque appli comparée à **sa** copie précédente (et plus à la sauvegarde d'avant, qui peut ne pas la contenir), phrase de la règle de garde.
- Tests : `tests/test_025.py` (10), retenue réécrite dans `test_sauvegardes.py`, test d'écran `test_025_source_importee_et_reglages_du_lien` (PC et iPhone). **Jamais essayé sur la vraie installation** : la première nuit sous la 0.25.0 (copie complète, retrait des anciennes), une appli réellement en veille plusieurs jours, une vraie appli au socle 0.17.1 avec une source importée.

## 0.24.0 — 19 décembre 2026 (listes repliables)

- Choix de Julien (19/12/2026) : toute liste vit dans un bloc qu'on peut replier (socle 0.15.0, composant `Repliable`) :
  ouverte au départ jusqu'à 5 éléments, repliée au-delà, sans mémoire de l'état (aucun localStorage). Une liste de
  pannes ou d'erreurs reste ouverte.
- Listes passées dans `Repliable` (écran › liste) :
  - Accueil › En panne (toujours ouverte), À surveiller, À faire quand tu veux ;
  - À traiter › L'Anneau, Non lues ;
  - Fiche « État » › Tâches de fond ; fiche d'une appli › Services de l'appli (Connexion) ;
  - Mis à jour depuis votre dernière visite › Applis mises à jour ;
  - Réglages › Services › Lignes écartées (ouverte), Versions par tuile ;
  - Réglages › Connexions › Services joints ;
  - Réglages › Maison › Volumes, Pannes closes ; carte en liste › une liste par machine (elle s'ouvre quand on choisit
    un service voisin), panneau d'un service › Ce qui le nourrit, Ce qu'il écrit ou fournit, Ce qu'il échange, Accès ;
  - Réglages › Sauvegardes › Applis éteintes, Applis non lues (ouverte), Sauvegardes, Réglages par appli, Différences.
- Laissées telles quelles : l'anneau et ses pastilles, la colonne des familles, les tuiles de « À traiter », la liste des
  mises à jour (déjà repliée à la main), la liste des variables (déjà pliable), les cases à cocher de « Applis en
  veille », les exports chiffrés (boutons radio), les fiches communes `FicheService` et `Services` (copie du socle, liste
  principale de leur écran), la légende de la carte.
- Tests : `test_024_listes_repliables` (PC et iPhone) ; `test_018` ouvre la liste avant de chercher dans la fiche.

## 0.23.1 — 13/12/2026 — « À traiter » : seules les applis au socle 0.12.0 sont lues

- Vu par Julien : six applis sans écran « À traiter » (ou pas encore à jour) étaient dites « refusent la clé de
  l'Anneau ». Leur garde répond 401 à une adresse qu'elle ne connaît pas. L'Anneau ne lit plus que les applis dont le
  `/health` annonce `version_socle` 0.12.0 ou plus (`atraiter.a_le_contrat`).

## 0.23.0 — 13/12/2026 — « À traiter » de toutes les applis

- Choix de Julien : au centre de l'anneau, sous « Tout va bien », une icône **À traiter** avec le nombre total (Anneau +
  applis). Elle ouvre l'écran **À traiter** (`#/a-traiter`) : d'abord ceux de l'Anneau (sauvegarde ratée, appli revenue
  de veille, avec leurs gestes ; ils quittent l'accueil), puis **chaque tuile de chaque appli**, groupées par appli
  (nombre > 0 seulement). Un toucher ouvre l'appli **dans un nouvel onglet, sur cette tuile** (`#/a-traiter?tuile=<id>`).
- Lecture côté serveur (`app/atraiter.py`, contrat 4, socle 0.14.0) : `GET <appli>/api/maison/a-traiter` avec
  `ANNEAU_CLE`, toutes les 10 minutes dans la veille et à l'ouverture de l'écran (au plus une fois par minute ;
  « Relire » force). Applis éteintes ou en veille : pas lues ; 404 : pas d'écran « À traiter », rien de montré ;
  refus ou silence : liste « Non lues ». Lien refait par l'Anneau, jamais repris tel quel.
- `GET /api/a-traiter` ; `/api/etat` donne `a_traiter_applis`. « N choses à faire » au centre ne compte plus « À traiter ».
- maison.py 0.12.0. `tests/test_023.py`, test d'écran `test_023_a_traiter_des_applis`.

## 0.22.8 — 13/12/2026 — jamais de flèche vers une version plus ancienne

- Vu sur la vraie installation : « 0.3.3 → 0.3.0 » sur la ligne de mise à jour de Racines. La dernière version publiée
  n'est relue sur GitHub qu'une fois par heure ; quatre versions sorties dans l'heure la laissaient plus vieille que
  celle en service. L'image installée était bien la plus récente (la mise à jour se décide par l'empreinte).
- `majs._examiner` : quand la version connue comme publiée n'est pas plus récente que celle en service, la ligne dit
  « nouvelle image publiée » au lieu d'une flèche. Test `test_0228_jamais_de_fleche_vers_une_version_plus_ancienne`.

## 0.22.7 — 12 décembre 2026 (haut de la fiche « État » toujours atteignable)

- **Signalé par Julien** : dans la fiche « État » de Carnet, impossible de trouver « Mettre à jour ». Cause : `.fiche-etat { justify-content: flex-start }` était annulée par la règle `.fiche { justify-content: center }`, de même poids et écrite plus bas. Une fiche centrée plus haute que la zone (carnet : 11 fiches « Connexion » et ses tâches de fond) débordait **au-dessus** du défilement : le titre, la version et le bloc du conteneur (Mettre en veille, Mettre à jour) étaient inatteignables (visibles seulement en dézoomant).
- Correctif : `.fiche.fiche-etat` (`frontend/src/pages/Anneau.svelte`) : la fiche « État » part du haut et défile.
- Test d'écran `test_0227_haut_de_la_fiche_etat_atteignable` (PC et iPhone, hauteur réduite pour forcer le débordement) : rouge avant le correctif (titre 36 px au-dessus du haut de la fiche), vert après.
- Tests : 240 du serveur, 61 d'écran.
- Jamais essayé sur la vraie installation.

## 0.22.6 — 12 décembre 2026 (pictogramme « clé » pour la famille Hôte)

- Demandé par Julien : une septième famille sur l'anneau, **Hôte**, qui regroupe les applis de l'accueil des invités (séjours, Gazette, Sillage, Douze points). Les familles se règlent dans `services.yaml` (le fichier du coffre) ; l'Anneau n'apporte que le pictogramme **`cle`** (`frontend/src/lib/icones.js`) : la clé de la chambre remise à l'arrivée. Un fichier qui l'appelle avant cette version garde le pictogramme par défaut (le point).
- Le serveur de démonstration a une famille Hôte (service inventé « Séjours ») : l'anneau à sept familles est essayé sur PC et iPhone.
- Tests : 240 du serveur (`tests/test_icones_js.py`), 59 d'écran (`test_1`, `test_3`, `test_7`, `test_8` : sept familles, 13 services).
- Jamais essayé sur la vraie installation.

## 0.22.5 — 29 novembre 2026 (liens vers les notes du coffre : SilverBullet)

- **Liens morts depuis le 18/11** (audit du 29/11/2026) : « Note dans Obsidian » (Réglages › Stack et variables) et « Sa note dans le coffre » (carte de la maison, graphe et liste) ouvraient `obsidian://…`, alors qu'Obsidian est retiré et que le coffre se lit dans SilverBullet. Ils ouvrent maintenant la note dans SilverBullet.
- **Une seule fonction** : `lienNote(adresse, chemin)` dans `frontend/src/lib/environnement.js` (chaque morceau du chemin encodé, « .md » retiré ; rien sans adresse), et `noteVariable(nom)` pour les variables. La copie de `lib/carte/modele.js` est retirée ; `Graphe.svelte` et `Liste.svelte` reçoivent l'adresse (`coffre`) de `Maison.svelte`.
- **Réglage** : `coffre_adresse` (Réglages › Stack et variables, « Adresse de SilverBullet ») remplace `coffre_obsidian` ; vide par défaut, donc aucun lien tant qu'il n'est pas rempli (choix de Julien du 29/11 : l'adresse HTTPS Tailscale, port 9101). Adresse en `http(s)://`, 200 caractères au plus, sans `?` ni `#`, « / » final retiré. L'ancien réglage est ignoré, dans `reglages.json` comme dans une sauvegarde. `GET /api/stack`, `POST /api/stack` et `GET /api/carte` renvoient l'adresse dans `coffre`. Aucune adresse réelle dans le dépôt.
- Textes du serveur qui parlaient encore d'Obsidian (`app/stack.py`, `app/carte.py`) remis à jour.
- Tests : 239 du serveur (`test_adresse_du_coffre`, `test_lien_note_vers_silverbullet` avec Node), 59 d'écran.
- Jamais essayé sur la vraie installation.

## 0.22.4 — 29 novembre 2026 (toutes les phrases du conteneur sur la ligne du nom)

- Signalé par Julien : « démarrage… » débordait sur l'anneau (moitié basse, au-dessus du nom retourné). Toutes les phrases du conteneur (« démarrage… », « extinction… », « mise à jour en cours… », « déjà à jour », « image du … », « en veille ») s'écrivent maintenant sur la ligne du nom, juste après lui, et leur place est comptée dans l'arc (`Cercle.svelte` : `suffixe`, `tspan.suffixe-conteneur`, bleu pendant un ordre en cours). Seul « à surveiller » reste au-dessus du nom.
- Tests : 238 du serveur, 59 d'écran (`test_017` et `test_022` lisent la phrase sur la ligne du nom).

## 0.22.3 — 29 novembre 2026 (« en veille » sur la ligne du nom)

- Signalé par Julien : sur la moitié basse de l'anneau (noms retournés), « en veille » s'écrivait au-dessus du nom, donc entre deux rangées, et semblait appartenir au voisin intérieur (« Plex en veille » alors que c'était Audiobookshelf). Il s'écrit maintenant sur la ligne du nom, juste après lui (`Cercle.svelte` : `enVeille`, `tspan.suffixe-veille`, largeur comptée dans la place de la tuile). Les autres phrases du conteneur (« démarrage… », « déjà à jour »…) restent au-dessus. Tout le nom est cliquable, espaces compris (`pointer-events: bounding-box`) : un clic entre « Séries » et « en veille » tombait sur l'anneau.
- Numéro : une autre session a publié la 0.22.2 (réveil du PC) en parallèle ; ce changement devient la 0.22.3.
- Tests : 238 du serveur, 59 d'écran (`test_022` cherche le suffixe sur la ligne du nom ; capture de l'anneau).

## 0.22.2 — 28 novembre 2026 (réveil du PC : adresse de diffusion en secret)
- `ha/packages/systeme/reveil_pc.yaml` **v1.1** : l'adresse de diffusion du réseau de la maison passe dans le secret `reveil_pc_diffusion` (`broadcast_address: !secret reveil_pc_diffusion`) ; plus aucune adresse du réseau dans ce dépôt public (revue du 28/11/2026). À poser : ajouter la ligne `reveil_pc_diffusion` dans `secrets.yaml` de Home Assistant **avant** de remplacer le fichier.
- Aucun changement de code de l'Anneau. **Jamais essayé sur la vraie installation.**

## 0.22.1 — 28 novembre 2026 (mise à jour d'une appli arrêtée depuis « À faire quand tu veux »)

- Oubli de la 0.22.0, signalé par Julien : la liste des mises à jour (`app/majs.py`) refusait encore une appli arrêtée (« Watchtower ne met à jour que les conteneurs allumés, l'allumer d'abord »). Elle garde désormais son bouton : Watchtower la met à jour sans la rallumer (`WATCHTOWER_INCLUDE_STOPPED=true`, `WATCHTOWER_REVIVE_STOPPED=false`). La fin se juge à la nouvelle image seule (« mis à jour (toujours arrêté). ») ; sans ces variables, la ligne dit de les vérifier.
- Tests : 238 du serveur (2 nouveaux dans `tests/test_majs.py`). Jamais essayé sur la vraie installation.

## 0.22.0 — 28 novembre 2026 (les applis en veille)

Demande de Julien du 28/11/2026 : éteindre les applis qu'il n'utilise pas sans qu'elles sortent en rouge dans l'Anneau, avec un réglage à cocher et la possibilité de démarrer depuis l'Anneau. Mode Évolution : cadrage par questions à choix, dossier, Ultron, arbitrages de Julien (`docs/ajout-0.22.0.md`).

- **Réglages › Services › « Applis en veille »** : une case par tuile marquée `conteneur:`, rangée par famille (Synology et QNAP). Cocher arrête l'appli puis ses compagnons ; décocher la démarre. Une case impossible est grisée avec sa raison (interdite, hors stack, compagnon inconnu, QNAP pas réglé, ordre en cours, lecture seule) ; le serveur refuse aussi.
- **Un seul état éteint, la veille** : la liste est le réglage `veille` de l'Anneau (clés des tuiles), donc dans la sauvegarde de nuit et la restauration. « Éteindre » et « Allumer » d'une fiche deviennent « Mettre en veille » et « Démarrer » (mêmes routes). Une appli en veille est un arrêt attendu : grise, phrase « en veille », jamais rouge, même Portainer injoignable ; la collecte de nuit la saute.
- **Clic sur une tuile grise en veille** (anneau, pastilles sur téléphone) : fenêtre « Démarrer … ? » ; l'appli sort de la veille et la tuile tourne jusqu'au vert. « Voir sa fiche » reste possible.
- **Compagnons** : champ de tuile `compagnons: [base, cache]` (même format et mêmes interdits que `conteneur:`, même étiquette de stack exigée). Mise en veille : l'appli, puis ses compagnons ; démarrage : les compagnons (attente de « running »), puis l'appli. Un compagnon qui sert une autre tuile hors veille n'est jamais arrêté.
- **Retour sans ordre** (choix de Julien : prévenir, jamais réarrêter seul) : une appli en veille qui tourne sans ordre de l'Anneau (redéploiement de la stack, démarrage dans Portainer) donne la tuile « À traiter » « Revenue de veille » avec « Remettre en veille » et « La laisser allumée ».
- **Mise à jour d'une appli en veille** (choix de Julien) : « Mettre à jour » reste sur la fiche ; Watchtower la met à jour sans la rallumer (`WATCHTOWER_INCLUDE_STOPPED=true`, `WATCHTOWER_REVIVE_STOPPED=false` à poser dans les deux stacks). L'Anneau conclut à la nouvelle empreinte d'image, sans attendre « running » ; sans ces variables, la fiche le dit.
- Routes : `GET /api/veille`, `POST /api/veille/{cle}` (`{"veille": vrai|faux}` : session, Origin, jamais en lecture seule), `POST /api/veille/{cle}/laisser` (aucun ordre).
- Tests : 236 du serveur (dont 13 nouveaux : `tests/test_022.py` ; faux Watchtower avec `include_stopped`) et 59 d'écran (dont 2 nouveaux : `test_022`, PC et iPhone ; `test_017` suit les nouveaux libellés). **Jamais essayé sur la vraie installation** : `WATCHTOWER_INCLUDE_STOPPED` avec `?image=` sur un vrai conteneur arrêté (lu dans le code de nickfedor/watchtower seulement), l'ordre réel des compagnons d'une vraie appli, le retour après un vrai redéploiement de la stack.

## 0.21.0 — 27 novembre 2026 (le QNAP comme le Synology)

Demande de Julien du 27/11/2026 : suivre les versions et mettre à jour la stack « media » du QNAP, comme la stack homelab. Cadrage par questions à choix, dossier et Conseil (`docs/ajout-0.21.0.md`) ; arbitrages de Julien après le Conseil : trois boutons gardés sur les fiches du QNAP, risque de l'accès de l'équipe « anneau » à la stack media accepté, mise à jour en paire gluetun/qBittorrent coupée (test de `depends-on` à la main d'abord), version codée en parallèle des essais de la 0.18.

- **Deux machines** (`conteneurs.Machine`) : le Synology comme avant, et le QNAP par le même Portainer et la même clé, sur l'environnement écrit dans `ANNEAU_QNAP_PORTAINER_ENV` (jamais deviné), projet Compose `media`, avec son propre Watchtower (`ANNEAU_QNAP_WATCHTOWER_URL`, `ANNEAU_QNAP_WATCHTOWER_JETON`, jeton propre au QNAP). Sans ces variables, rien ne change.
- **« À faire quand tu veux »** : une seule liste ; avec deux machines, chaque ligne porte une pastille Synology ou QNAP. Les lignes du QNAP ont l'identifiant `qnap:<conteneur>` (celles du Synology gardent le nom seul : `majs.json` d'avant reste lisible). QNAP injoignable : une ligne « QNAP injoignable : … », ses anciennes lignes restent, le Synology n'est pas bloqué.
- **Fiches des tuiles du QNAP** (`machine: Qnap`, réglable par `ANNEAU_QNAP_MACHINE`) marquées `conteneur:` : Allumer, Éteindre par l'environnement du QNAP, Mettre à jour par le Watchtower du QNAP ; étiquette `com.docker.compose.project=media` exigée. QNAP pas réglé : la fiche dit pourquoi, pas de bouton.
- **Nouveautés de la nuit** : la version d'une appli tierce sans `/health` est lue dans l'étiquette `org.opencontainers.image.version` de son image (Portainer) ; un changement entre au journal des versions avec sa machine (« · Qnap » dans « Mis à jour depuis votre dernière visite »).
- **Connexions** : fiches « Portainer (QNAP) » (Vérifier : liste des conteneurs de la stack media) et « Watchtower (QNAP) » (Vérifier : sans effet).
- `portainer_agent` rejoint la liste des conteneurs que l'Anneau ne touche jamais.
- Tests : 223 du serveur (dont 14 nouveaux : `tests/test_021.py`, deux faux Portainer et deux faux Watchtower). **Jamais essayé sur la vraie installation** : l'environnement de l'agent du QNAP relayé par Portainer pour l'utilisateur standard « anneau » (droits, réglages de sécurité à refaire pour cet environnement), l'API du Watchtower du QNAP depuis le conteneur de l'Anneau (port 8099 du réseau local), l'étiquette de version des images linuxserver/hotio.

## 0.20.0 — 26 novembre 2026 (coller le homelab, variables à coller, homelab avec ses valeurs)

Demande de Julien du 26/11/2026 : coller le homelab, avec en dessous les variables à coller, puis le homelab où les variables sont remplacées par leurs valeurs. Cadrage par questions à choix, dossier court (`docs/ajout-0.20.0.md`), sans Conseil (choix de Julien).

- **Coller le homelab** (Réglages › Stack et variables › Fichiers de la stack) : zone « Ou coller le homelab » et « Enregistrer le homelab ». Le texte remplace `homelab.yml` comme un import (même route `POST /api/stack`, mêmes refus : valeur en clair, aucun service). Les lignes de bloc Markdown (```` ```yaml ````, ```` ``` ````) copiées avec la note du coffre sont retirées dans la page avant l'envoi.
- **Variables à coller dans Portainer** : le texte `NOM=valeur` est toujours affiché dès que des valeurs sont ouvertes (avant : derrière « Voir le texte »), avec « Copier les variables » et « Télécharger homelab.env ».
- **Homelab avec ses valeurs** : `resoudre` (`lib/environnement.js`), règles de Docker Compose (`${VAR}`, `${VAR:-défaut}`, `${VAR-défaut}`, `$$` laissé) ; une variable sans valeur reste `${VAR}` et est listée « non remplie » ; **les commentaires ne sont jamais touchés**. Bloc replié, valeurs masquées jusqu'à « Afficher », « Copier le homelab », « Télécharger » (`homelab-avec-valeurs.yml`) ; dans la page seulement, jamais envoyé au serveur ; effacé par « Oublier les valeurs ». Aucune route nouvelle.
- Tests : 209 du serveur (dont 3 nouveaux avec Node : `tests/test_environnement_js.py`) et 57 d'écran (dont 2 nouveaux : `test_0194`, PC et iPhone). Jamais essayé sur la vraie installation (collage d'un long homelab depuis SilverBullet sur iPhone).

## 0.19.0 — 26 novembre 2026 (réglages unifiés, écarts de l'audit, réveil du PC)

Demande de Julien du 26/11/2026 : « il faudrait unifier les réglages ». Cadrage par questions à choix, dossier et conseil (`docs/ajout-0.19.0.md`, `docs/conseil-0.19.0.md`). Une seule version (choix de Julien), codée en trois étapes testées une à une.

- **Réglages en un seul écran** : l'accueil montre cinq thèmes (Services, Stack et variables, Sauvegardes, Connexions, Maison), chacun avec son état, un chiffre et, s'il y a lieu, une pastille avec un texte (rouge lave : en panne ; bleu : à faire ; or : à traiter). Un clic ouvre le thème (`#/reglages/<thème>`), avec le fil, la barre des cinq thèmes (le thème ouvert souligné, jamais en or) et « Revenir à l'anneau ». Les pages Variables, Sauvegardes et Carte sont retirées : leur contenu est rangé dans les thèmes, chaque chose à un seul endroit (le téléchargement de `services.yaml` passe dans Services ; les exports chiffrés ne sont plus évoqués dans Sauvegardes). Les anciennes adresses mènent au bon thème ; une section se vise par `#/reglages/<thème>/<section>` (la tuile « À traiter » des exports arrive sur la section des exports). Raccourci « Maison » (carte, disques, pannes closes) à côté de la roue de l'anneau. « Recharger le fichier » devient « Relire le fichier ».
- **Écart de l'audit — secrets en https vérifié par le serveur** : `PUT /api/cle-publique` et `POST /api/variables-chiffrees` répondent 403 quand la page n'est pas sûre (https direct, `X-Forwarded-Proto` de Tailscale Serve, `Origin` en https, ou la machine même). Lire et télécharger un export chiffré restent permis en http (arbitrage de Julien après le conseil). `ANNEAU_GARDE_HTTPS=non` coupe la garde pour un dépannage. `GET /api/https` dit ce que voit le serveur, affiché en haut de Stack et variables.
- **Écart de l'audit — lecture seule** : vérifié dans le code, les seules routes qui écrivent chez un autre service (Portainer, Watchtower, et maintenant Home Assistant) refusent déjà en lecture seule ; toutes les autres n'écrivent que dans le dossier de l'Anneau ou lisent. Nouveau test « table des routes » : chaque route est classée (ailleurs, secret, chez soi, lecture, publique) ; une route nouvelle non classée fait échouer les tests. Bandeau « Lecture seule » dans l'accueil des réglages.
- **Réveil du PC de calcul** : champ de tuile `reveil: true` (bouton « Réveiller » dans la fiche quand elle est éteinte) et `besoin: <tuile>` (Millésime : le bouton apparaît aussi dans sa fiche « État »). `POST /api/reveil/{tuile}` appelle le webhook de Home Assistant (`ANNEAU_HA_URL`, `ANNEAU_HA_WEBHOOK_REVEIL`), qui envoie le paquet Wake-on-LAN ; aucun jeton de Home Assistant dans l'Anneau. Confirmation dans une fenêtre, suivi par la sonde (3 min), jamais en lecture seule, journal des écritures. Fiche « Connexion » Home Assistant : « Vérifier » ne fait que `GET /api/` et n'appelle jamais le webhook.
- Tests : 206 du serveur (dont 29 nouveaux : `tests/test_019.py`, `tests/test_themes_js.py` avec Node) et 55 d'écran (dont 6 nouveaux : accueil et barre des thèmes, section visée, réveil, chacun sur PC et iPhone ; faux Home Assistant dans le serveur de démonstration). **Jamais essayé sur la vraie installation** : l'en-tête réellement envoyé par Tailscale Serve, le paquet Wake-on-LAN depuis Home Assistant OS jusqu'au PC, le réveil depuis l'arrêt (démarrage rapide de Windows), la durée réelle du réveil.

## 0.18.4 — 23 novembre 2026 (« Watchtower a sauté le conteneur »)

- **Message trompeur** (panne du 23/11/2026, Dîme et cinq autres applis) : Watchtower ne pouvait pas lire l'image (`config.json` mal formé, puis ghcr.io qui refuse le jeton : « denied ») ; il répond alors `scanned=0, skipped=1`, et l'Anneau disait « aucun conteneur en marche de cette image ». Il dit maintenant : « Watchtower a sauté le conteneur : il n'a pas pu lire l'image (identifiants des images privées dans config.json, registre injoignable ?), voir le journal de Watchtower : rien n'a changé. » (bouton des lignes à mettre à jour et des fiches).
- Tests : 227 (dont 2 nouveaux, faux Watchtower qui saute un conteneur). Jamais essayé sur la vraie installation.

## 0.18.3 — 23 novembre 2026 (listes déroulantes lisibles en sombre)

- **Listes déroulantes illisibles sur PC** (constaté par Julien dans Dîme, 23/11/2026) : la liste ouverte d'un `<select>` gardait un fond blanc tout en reprenant le texte crème de l'appli. `frontend/src/app.css` reprend le bloc du socle 0.12.2 (« Listes déroulantes (socle 0.12.2) ») : choix aux couleurs des menus, titres de groupe en gras, choix désactivés en gris.
- Jamais essayé sur la vraie installation.

## 0.18.2 — 22 novembre 2026 (images privées : Dîme)
- Signalé par Julien : « Dîme : le registre refuse un accès anonyme (401) : image privée ? ». L'image de Dîme est privée sur ghcr.io : l'Anneau ne pouvait pas la comparer, et Watchtower, sans identifiant, ne pouvait pas la mettre à jour (ni par le bouton, ni la nuit). Choix de Julien : un jeton pour les deux, l'image reste privée.
- `ANNEAU_GHCR_JETON` (jeton GitHub classic `read:packages`, compte `ANNEAU_GHCR_UTILISATEUR`, `baloodusudouest` par défaut) : envoyé seulement au service de jetons de ghcr.io (jamais à Docker Hub ni ailleurs), jamais montré ni écrit. Sans lui : « poser ANNEAU_GHCR_JETON » ; jeton refusé : « expiré ou sans read:packages ? ».
- Watchtower : `DOCKER_CONFIG=/config` et le dossier `${DOCKER_ROOT}/watchtower` (fichier `config.json`, ghcr.io seulement) dans la stack ; voir le README.
- Tests : 175 du serveur. **Jamais essayé sur la vraie installation.**

## 0.18.1 — 22 novembre 2026 (étiquettes qui suivent les versions)
- Signalé par Julien le soir même de la 0.18.0 : « immich_server : version 3.4.2 publiée, tu as 3 ». L'étiquette « 3 » (`IMMICH_VERSION=3`) n'est pas figée : l'éditeur la déplace à chaque 3.x et Watchtower la suit chaque nuit. Une étiquette n'est plus « figée » que si elle porte un numéro complet (1.19.0, v2.3.1, 1.2.3-alpine) ; une étiquette incomplète (« 3 », « 1 », « 16-alpine », « 11.8-noble ») est comparée par empreinte, comme `latest` : elle n'apparaît que si une image plus récente attend vraiment, avec le bouton.
- La mention « Conteneur protégé… » ne s'écrit plus que sur les lignes qui ont un bouton à confirmer (plus sur les versions figées).
- Va avec le passage de Watchtower sur l'étiquette `1` dans la stack (choix de Julien du 22/11/2026 : suit les 1.x, jamais une 2.0 sans lui) ; la ligne `figees:` de Watchtower ne sert plus.
- Tests : 174 du serveur. **Jamais essayé sur la vraie installation.**

## 0.18.0 — 22 novembre 2026 (les applis à mettre à jour dans « À faire quand tu veux »)
- Demande de Julien du 22/11/2026 : voir, à côté de « Mise à jour du système disponible pour Synology », quelles applications sont à mettre à jour. Choix : **toutes les applis de la stack homelab**, en **une ligne repliée** « N applis à mettre à jour » qui se déplie, avec **un bouton « Mettre à jour » sur chaque ligne**, **même pour les conteneurs protégés** (double confirmation), et les **versions figées** dites sans bouton. Sans Conseil. Dossier : `docs/ajout-0.18.0.md`.
- **Détection** : Portainer CE n'a pas d'API qui dise si une image est en retard (la route `image_status` n'existe que dans la version payante ; vérifié dans le code de Portainer CE du 20/11/2026). L'Anneau lit la liste des conteneurs de la stack chez Portainer (`GET …/containers/json?all=1&filters={"label":["com.docker.compose.project=homelab"]}`), l'empreinte de leur image (`RepoDigests`), puis l'empreinte publiée dans le registre de chaque image (`HEAD /v2/<dépôt>/manifests/<étiquette>`, jeton anonyme donné par le registre ; ghcr.io, Docker Hub, lscr.io qui redirige vers ghcr.io). Lecture seule, rien n'est téléchargé. Toutes les 6 h (première fois 1 min après le démarrage) et sur « Vérifier maintenant ». Nouvelle tâche de fond `mises-a-jour-des-applis`.
- **Versions figées** : une étiquette qui est un numéro de version (Immich par `IMMICH_VERSION`, Watchtower `1.19.0`) n'est pas comparée au registre ; si une ligne `figees:` de `services.yaml` la relie à un dépôt GitHub, la dernière publication est lue et la ligne dit « version X publiée, tu as Y : changer <VARIABLE> dans la stack », sans bouton.
- **Mettre à jour** : par Watchtower (`POST /v1/update?image=…`), comme la fiche. La route `POST /api/majs/<ligne>/mettre-a-jour` reçoit l'identifiant d'une ligne de la liste lue par l'Anneau, jamais un nom libre ; le conteneur est relu chez Portainer (même nom, étiquette de la stack, en marche, sans `watchtower.enable=false`) ; session, en-tête `Origin` et lecture seule comme pour la fiche. Conteneurs protégés (liste d'interdits de la fiche : l'Anneau, Immich, Portainer, Watchtower, coffre-git, SilverBullet) et bases de données (postgres, redis, valkey, mariadb, mysql, mongo, pgvecto, vectorchord) : le serveur exige `protege: true` (seconde confirmation à l'écran, raison écrite). La fiche, elle, garde sa liste d'interdits.
- **Suivi** à l'état réel : nouvelle image et conteneur en marche → « mis à jour. » (la ligne quitte la liste) ; Watchtower a répondu sans changer l'image → « déjà à jour » ou son échec ; 15 min → « pas de réponse ». L'ordre est gardé dans `/data/majs.json` : il survit à un redémarrage, y compris celui de l'Anneau mis à jour par lui-même. Chaque ordre et chaque refus va au journal des écritures (`liste: a-faire`).
- **Écran** : la ligne repliée compte pour une « chose à faire » ; dépliée, une ligne par appli (nom de la tuile s'il y en a une, sinon le nom du conteneur ; « 0.9.3 → 0.9.4 » pour une appli maison dont la version publiée est connue, sinon « nouvelle image publiée »), « Pas de bouton : … » quand il manque (arrêté, Watchtower absent, lecture seule…), images non vérifiées (registre injoignable, image privée) dans un volet, « Vérifié il y a … · Vérifier maintenant ». L'écran se relit toutes les 2,5 s pendant une mise à jour.
- `services.yaml` : nouvelle rubrique `figees:` (`conteneur` = motif, `depot` = propriétaire/dépôt GitHub, `variable`).
- Tests : faux registres et fausse API GitHub (`tests/faux_registre.py`), liste du faux Portainer ; 11 nouveaux tests du serveur, 1 test d'écran (PC et iPhone : confirmation simple, double confirmation, version figée).
- **Jamais essayé sur la vraie installation** : la sortie du conteneur de l'Anneau vers les registres, la limite de Docker Hub sur les demandes anonymes, et la mise à jour de l'Anneau par lui-même.

## 0.17.3 — 22 novembre 2026 (barre d'onglets des applis collée en bas)
- **Téléphone** : le cadre d'une appli ouverte dans l'Anneau descend maintenant jusqu'au bord bas, sans bordure. La barre d'onglets de l'appli, désormais collée en bas (socle 0.12.1, demande de Julien du 22/11/2026), se pose juste au-dessus de la barre d'accueil de l'iPhone. La barre de l'Anneau reste en haut.
- **Jamais essayé sur la vraie installation.**

## 0.17.2 — 21 novembre 2026 (« Vérifier » de la fiche GitHub)
- Panne signalée par Julien : Réglages › Connexion › GitHub › « Vérifier » ne faisait rien. La fiche n'avait aucun essai branché : le bouton renvoyait la fiche telle quelle, sans message.
- « Vérifier » lit maintenant les informations de `carte.json` dans le dépôt réglé (`ANNEAU_ATLAS_DEPOT`) avec `ANNEAU_GITHUB_JETON`, en lecture seule (la copie locale de la carte ne change pas) : « répond » (jeton accepté, fichier lisible, demandes restantes) ou la raison (jeton refusé ou expiré, carte introuvable ou dépôt invisible, GitHub injoignable, autre code). Le jeton n'apparaît jamais dans la phrase.

## 0.17.1 — 21 novembre 2026 (« Mettre à jour » par Watchtower)
- Pourquoi : dans Portainer CE, dès qu'un réglage « Hide … for non-administrators » (Docker security settings) est actif, la recréation (recreate, duplicate, edit) est interdite aux non-admins. Julien les active tous (obligatoire pour la sécurité de la clé « anneau »). Choix de Julien du 21/11/2026 : **« Mettre à jour » passe par l'API HTTP de Watchtower** ; Allumer et Éteindre restent par Portainer.
- **Nouvelles variables** : `ANNEAU_WATCHTOWER_URL` (vide : pas de « Mettre à jour » ; valeur de la stack `http://watchtower:8080`) et `ANNEAU_WATCHTOWER_JETON` (même valeur que `WATCHTOWER_HTTP_API_TOKEN` ; en-tête `Authorization: Bearer` vers Watchtower seulement, jamais dans un journal, une page, une réponse ni la sauvegarde).
- **Mettre à jour** : l'image (`Config.Image` sans l'étiquette, ex. `ghcr.io/exemple/bac-a-sable`) et son empreinte avant sont lues par Portainer ; `POST /v1/update?image=…` part dans une tâche de fond (délai 11 min : Watchtower coupe lui-même une réponse au-delà de 10 min) ; le suivi juge la fin à l'état réel : conteneur en marche + /health + empreinte d'image → « image du JJ/MM → JJ/MM », ou « déjà à jour » seulement après la réponse de Watchtower et une relecture postérieure (sinon il attend peut-être son verrou, partagé avec la mise à jour de 05:00). Résumé de Watchtower : `failed` → « Watchtower signale un échec » ; `scanned` = 0 → « aucun conteneur en marche de cette image ». Délai avant « pas de réponse, voir Watchtower et Portainer » : 15 min.
- **Allumer et mettre à jour** : démarrage par Portainer, attente de « running » (60 s au plus), puis Watchtower (qui ignore un conteneur arrêté).
- **Refus clairs** : 401/403 de Watchtower → « jeton refusé par Watchtower » ; Watchtower injoignable → « Watchtower ne répond pas : pas de mise à jour. » (rien ne change) ; 429 → « trop de demandes » ; 404/405 → « pas l'API de mise à jour ». Un 403 de Portainer sur start/stop → « Portainer refuse : vérifier l'accès de l'équipe « anneau » à la stack ».
- **Pas de bouton « Mettre à jour »** (la fiche dit pourquoi) : Watchtower pas relié (nom de la variable vide), conteneur étiqueté `com.centurylinklabs.watchtower.enable=false`, image épinglée par empreinte ou registre avec port.
- **Retiré** : la recréation par Portainer (`POST /api/docker/{env}/containers/{id}/recreate`), sa mémoire « route absente » (`recreate_absent` de `conteneurs.json`, ignorée à la relecture) et la route du faux Portainer.
- **Réglages › Connexion** : fiche « Watchtower » (voyant, « Vérifier » sans effet : `GET /v1/containers` puis `/v1/metrics` s'ils sont activés — le jeton est alors vérifié —, sinon « adresse et jeton présents » ; redit un jeton refusé à la dernière mise à jour ; n'envoie jamais `/v1/update`).
- Écran : textes de la fenêtre de confirmation (Watchtower, autres conteneurs de la même image, allumé d'abord).
- Tests : faux Watchtower `tests/faux_watchtower.py` d'après la documentation et le code de nickfedor/watchtower 1.19.0 (POST seulement, 401, verrou, 429, async, `/v1/containers` et `/v1/metrics` facultatifs) ; nouveaux tests : bouton absent sans jeton ou avec l'étiquette false, jeton refusé, Watchtower injoignable, verrou tenu par la mise à jour planifiée, mise à jour lente jusqu'à la nouvelle empreinte, déjà à jour, allumer et mettre à jour, échec signalé, 403 de Portainer sur un ordre, « Vérifier » sans effet, aucune fuite du jeton. Tests : 161 du serveur, 47 d'écran.
- **Jamais essayé sur la vraie installation** (voir REPRISE.md).

## 0.17.0 — 21 novembre 2026 (allumer, éteindre et mettre à jour un conteneur)
- Demande de Julien du 21/11/2026 (éteindre le Bac à sable pour libérer des ressources, et le mettre à jour sans attendre la nuit) ; dossier `docs/ajout-0.17.0.md`, avis du conseil et arbitrages `docs/conseil-0.17.0.md`.
- **Fiche de la tuile** : « Éteindre » et « Mettre à jour » (conteneur allumé), « Allumer » et « Allumer et mettre à jour » (éteint ; « Ouvrir » laisse la place). Affichée dans le cadre, l'appli a le bouton « État » qui mène aux mêmes boutons. Confirmation dans une fenêtre avant Éteindre et Mettre à jour, pas avant Allumer.
- **Portainer CE** : nouvelles variables `ANNEAU_PORTAINER_URL` (vide : fonction absente), `ANNEAU_PORTAINER_CLE` (en-tête `X-API-Key`, utilisateur standard « anneau » ; jamais dans un journal, une page ni la sauvegarde), `ANNEAU_PORTAINER_ENV` (vide : premier environnement Docker local de `GET /api/endpoints`). Arrêt et démarrage par `…/containers/{nom}/stop|start` ; mise à jour par `POST /api/docker/{env}/containers/{id}/recreate {"PullImage": true}` (identifiant relu par le nom à chaque fois ; route absente : plus de bouton, la fiche dit pourquoi).
- **Barrières** : nouveau champ de tuile `conteneur:` (liste blanche, format vérifié à la lecture, un conteneur par tuile) ; liste d'interdits insensible à la casse sur le champ et sur le nom réel rendu par Portainer (`anneau`, `immich*`, `portainer`, `watchtower`, `coffre-git`, `silverbullet*`) ; nom réel exactement égal au champ ; étiquette `com.docker.compose.project=homelab` exigée ; lecture seule (`MAISON_LECTURE_SEULE`, `ANNEAU_LECTURE_SEULE`) ; connexion à l'Anneau ; en-tête `Origin` exactement égal à une adresse de l'Anneau (le cookie est commun à toutes les applis : « même site » ne suffit pas). La route reçoit la clé de la tuile, jamais un nom de conteneur.
- **Suivi** sans se fier à la réponse (leçon du 13/11/2026) : la veille relit l'état du conteneur avant chaque tour, et plus vite (5 s) pendant 5 min après un ordre (la ronde est réveillée) ; fini quand le conteneur tourne et que sa sonde répond, ou qu'il est `exited` ; au-delà de 10 min : « pas de réponse, voir Portainer ». Ordre en cours gardé dans `/data/conteneurs.json` : il survit à un redémarrage.
- **Tuile** : grise « éteint » (le gris vaut aussi pour un arrêt attendu), « démarrage… », « mise à jour en cours… » (petit cercle qui tourne), puis « déjà à jour » ou « image du 20/11 → 21/11 » (empreinte de l'image avant et après) pendant 30 min. Âge de l'image sur une tuile éteinte ; mémoire et processeur sur la fiche (`stats?stream=false`) ; avertissement si le redémarrage est `always` ; rappel « un redéploiement de la stack le rallume ».
- **Panne et sauvegarde** : un conteneur `exited` chez Portainer (arrêté depuis l'Anneau ou ailleurs) est « éteint », jamais « en panne » ; la collecte de la nuit ne le demande pas et ne le compte pas en échec (« éteinte, pas sauvegardée cette nuit », champ `eteintes`).
- **Journal des écritures** (nouveau) : `/data/journal-ecritures.jsonl`, une ligne JSON par ordre refusé, lancé ou fini (`quand`, `quoi`, `tuile`, `resultat`, `conteneur`) ; `GET /api/conteneurs/journal`.
- **Réglages › Connexion** (nouveau) : fiches communes (contrat 3) de l'Anneau lui-même, Portainer (ce qu'il lit et écrit, voyant, « Vérifier ») et GitHub ; `/api/maison/services`.
- Correction : sur téléphone, une tuile gardée au-delà du bord de la rangée des pastilles élargissait la page (texte pour lecteur d'écran hors de la rangée).
- Tests : `tests/test_conteneurs.py` (26) contre un faux Portainer (`tests/faux_portainer.py`, d'après la documentation : ces routes, `X-API-Key`, 401/403/404, recréation lente) ; écran `test_017`, `test_018` (PC et iPhone). Tests : 153 du serveur, 47 d'écran.
- **Jamais essayé sur la vraie installation** (voir REPRISE.md).

## 0.16.2 — 20 novembre 2026 (« Ouvrir » qui ne faisait rien)
- **« Ouvrir <service> »** (service qui s'ouvre à côté, ex. Bac à sable) et « Ouvrir en grand » : quand l'onglet de ce service était déjà ouvert quelque part (autre fenêtre, onglet du fond), le navigateur le rechargeait sans le montrer : « rien ne se passe » (signalé par Julien le 20/11/2026, Anneau en https Tailscale sur le PC). Désormais cet onglet est fermé puis rouvert : il passe devant. Toujours un seul onglet par service ; fenêtre refusée par le navigateur : un onglet à part.
- Test : `test_3_un_service_dans_le_cadre_un_autre_a_cote` (second clic : l'ancienne fenêtre fermée, la nouvelle devant), `test_014`. Tests : 170.
- **Jamais essayé sur la vraie installation.**

## 0.16.1 — 20 novembre 2026 (socle 0.11.1)
- Copies communes du socle 0.11.1 : sur une fiche « Connexion », le titre devient « Pour le relier » quand le réglage se fait dans Réglages de l'appli (et non dans la stack).
- **Jamais essayé sur la vraie installation.**

## 0.16.0 — 20 novembre 2026 (fiches « Connexion » des applis dans la fiche « État »)
- La fiche « État » d'une appli maison montre ses fiches « Connexion » (contrat 3, socle 0.11.0) au même format que dans l'appli : de 1 à 3 services, fiches dépliées ; à partir de 4, tuiles puis la fiche ; guide (réglages lus, « Allumer normalement », « En cas de problème ») quand l'appli en donne un.
- Lues une seule fois, à l'ouverture de la fiche (jamais en boucle), par `/api/applis/{cle}/services` ; « Vérifier » relayé par `/api/applis/{cle}/services/{service}/verifier`. Les deux partent du serveur avec **`ANNEAU_CLE`** (nouvelle variable, la même que dans les applis) : la clé ne va jamais au navigateur. Aucun geste qui écrit (ils restent dans l'appli).
- Réponse de l'appli relue champ par champ, détail et guide nettoyés une seconde fois. Une appli d'avant le contrat 3 : « n'a pas encore les fiches communes » (jamais « en panne »). `ANNEAU_CLE` vide : une phrase le dit.
- `/api/etat` : chaque tuile porte `fiches` (vrai pour une appli maison, l'Anneau lui-même exclu). Module `app/fiches.py`, composant `lib/FichesAppli.svelte`, interface commune `lib/services/` copiée du socle.
- `maison.py` du socle 0.11.0. Tests : `tests/test_fiches.py`, écran `test_016`.
- Revient sur l'écart « pas d'écran Connexion dans l'Anneau » (format commun § 7) : décision du 20/11/2026.
- **Jamais essayé sur la vraie installation.**

## 0.15.0 — 19 novembre 2026 (lien vers le Bac à sable)
- **Réglages › Bac à sable** : bouton « Ouvrir le bac à sable », dans un nouvel onglet. Adresse de la tuile « Bac à sable » si elle existe ; sinon le même hôte que l'Anneau, port 8104, en http. Le Bac à sable (nouvelle appli, dépôt `bac-a-sable`) lance les applis maison sur une fausse maison (décision de Julien du 19/11/2026). Test : `test_015_lien_vers_le_bac_a_sable`.

## 0.14.0 — 19 novembre 2026 (ouvrir en grand depuis le cadre)
- Un service affiché dans le cadre de l'Anneau a un bouton **« Ouvrir en grand »** (à côté de « État ») : il l'ouvre dans sa propre fenêtre, toujours la même, comme « Ouvrir ». Sert au coffre Maison (SilverBullet), affiché désormais dans l'Anneau (décision de Julien du 19/11/2026 ; tuile sans `cadre: false`).

## 0.13.0 — 18 novembre 2026 (versions et nouveautés de la nuit)
- **Versions publiées** (E1) : nouvelle tâche régulière horaire `versions-publiees` (registre `maison.TACHES`) qui lit les étiquettes Git de chaque dépôt donné par le nouveau champ de tuile `depot:` (ex. `depot: carnet`), sur l'API publique de GitHub, sans jeton, et garde la plus haute étiquette `v<semver>`. Dernière lecture gardée dans `/data/versions.json` ; GitHub injoignable ou limite atteinte (403/429) : l'ancienne reste, seule la tâche passe en erreur.
- **Version en service** : lue dans le `/health` (`version`) comme avant ; pour une tuile tierce, nouveau champ `version_url:` (Immich : `/api/server/version`, `{"major", "minor", "patch"}` → « 3.x.y » ; accepte aussi `{"version": "…"}`), lu sans jeton.
- **Fiche de la tuile** : « Version 0.12.0 — dernière publiée 0.12.0 (à jour) » ou « … dernière publiée 0.13.0 : pas encore en service » ; jamais d'orange pour un retard. Le bouton « État » apparaît aussi pour une tuile dont on ne connaît que la version.
- **Réglages › Versions** : tableau tuile, en service, dernière publiée, mise à jour le.
- **Journal des changements de version** : la veille ajoute chaque changement vu (tuile, de, vers, le) à `/data/journal-versions.json`, 200 entrées au plus ; la dernière version connue de chaque tuile est gardée dans `versions-en-service.json`, pour voir un changement fait pendant que l'Anneau redémarrait (Watchtower le met à jour aussi).
- **Fenêtre « Mis à jour depuis votre dernière visite »** à l'ouverture de l'Anneau (après une connexion, ou premier chargement avec une session valide) quand des versions ont changé depuis le dernier « Vu » : « carnet 2.32.0 → 2.33.0 (cette nuit, 05:04) ». « Vu » enregistre l'heure côté Anneau (`versions-vues.json`), pas par navigateur. Routes `GET /api/versions`, `GET /api/versions/nouveautes`, `POST /api/versions/vues` (session).
- Tests : 119 (dont 12 dans `test_versions.py`) et 37 tests d'écran (2 de plus : PC et iPhone).
- La mise à jour de l'Anneau lui-même entre aussi au journal (au démarrage), même sans tuile qui le sonde.

## 0.12.0 — 18 novembre 2026 (santé des tâches de fond)
- **Tuile « à surveiller »** (orange braise, distincte de « en panne ») : la veille lit en plus `taches`, `copie_base` et `version_socle` dans le `/health` des applis (socle 0.9.1). Orange si une tâche régulière est « en retard » ou « bloquée », ou si la copie des bases a raté ou a plus de 36 h ; une tâche à la demande ne rend jamais orange ; une appli sans ces champs ne change rien. La phrase (« synchro-icloud n'a pas réussi depuis 3 h ») est écrite sur la pastille de la tuile et dans le nouveau rang « À surveiller » ; sur l'anneau, « à surveiller » au-dessus du nom.
- **Fiche « État »** d'une tuile (vue réduite, bouton « État », ou « Voir » du rang) : chaque tâche (période, état, dernière réussite, dernière erreur et son message), la dernière copie des bases, la version du socle.
- **Bouton « Vu »** : la tuile redevient normale (petit signe « vu ») jusqu'au prochain changement — une autre tâche qui casse, ou celle-ci qui se répare puis recasse. Gardé dans `vus.json` ; route `POST /api/sante/vu` (session).
- **Jeton commun seulement vers les applis maison** : il part avec la sonde `/health` des seules tuiles `sauvegarde: true` (pour avoir les messages d'erreur), jamais ailleurs.
- **L'Anneau se surveille** : sans boucle de veille finie depuis plus de 10 min, bandeau orange en haut « La veille de l'Anneau est arrêtée depuis … » (le serveur le calcule à chaque lecture de l'écran ; le navigateur aussi quand l'API ne répond plus).
- **`/health` de l'Anneau** : `version_socle`, `taches` (veille, collecte de nuit, relecture de la carte, suivies par `maison.TACHES`) et `copie_base: null` ; messages d'erreur seulement avec le jeton commun ou une session. Passe par `maison.sante()` du socle 0.9.0 ; avec un `maison.py` plus ancien, l'Anneau tourne comme avant (tâches vides).
- Tests : 107 (dont 21 dans `test_sante.py`) et 35 tests d'écran (4 de plus : PC et iPhone).

## 0.11.2 — 18 novembre 2026 (constats moyens de l'audit)
- **Collecte des sauvegardes sur accord explicite** (M5) : dès qu'une tuile porte `sauvegarde: true` (ou `oui`), seules ces tuiles reçoivent le jeton commun à 03:30. Un fichier de tuiles sans aucun `true` garde l'ancienne règle (toute sonde finissant par `/health`, sauf `sauvegarde: false`) : rien ne casse avant la mise à jour du fichier.
- **Remplacer la clé publique se confirme** (M7) : une fois une clé posée, la changer ou la retirer exige la clé actuelle (case « Remplacer la clé actuelle » dans Variables ; sinon 409). Un export rangé doit porter l'en-tête d'age (`age-encryption.org/v1`) sous son enveloppe, plus seulement les lignes BEGIN/END.
- **Mémoire de l'ancien Atlas effacée** (M49) : au chargement, l'Anneau efface `atlas-environnement` de la mémoire du navigateur (là où Atlas avait été ouvert à l'adresse de l'Anneau).
- `maison.py` du socle 0.8.2 (réglages secrets reconnus par mots, champ `ecartes` dans la sauvegarde).

## 0.11.1 — 18 novembre 2026 (voyants de la carte)
- Les voyants de la carte retrouvent leur tuile quand la clé de la tuile a des tirets (« kit-d-urgence ») ou que le nom du service porte une parenthèse (« Éphéméride (vérification des dates) ») : comparaison sans accents, espaces ni tirets. Vu sur la vraie installation à la mise en service de la 0.11.0 (Kit d'urgence, Douze points, Chambre noire, Home Assistant, Éphéméride sans voyant).
- « Tuiles hors carte » ne liste plus les machines (Synology, QNAP, PC de calcul).

## 0.11.0 — 18 novembre 2026 (la carte de la maison, Atlas basculé)
- **Carte de la maison dans Réglages** (décision du 18/11/2026, avis du conseil) : la carte d'Atlas (machines, quartiers, services, flux) s'ouvre par Réglages › Carte de la maison (`#/carte`). Graphe sur les écrans larges (Svelte Flow + dagre, ordre stable), liste machine › services sur téléphone. Chaque service porte le **voyant de sa tuile** (en service, en panne, éteint, sans tuile) ; filtre « En panne » ; panneau d'un service : rôle, ce qui le nourrit, ce qu'il fournit, ce qu'il échange, lien vers sa note dans le coffre Obsidian.
- La carte est **fabriquée par le coffre** à chaque envoi (action GitHub « carte » du coffre) et poussée dans le dépôt privé d'Atlas, réduit à `carte.json`. L'Anneau la relit **toutes les heures** et sur « Relire la carte », avec le jeton en lecture seule `ANNEAU_GITHUB_JETON` (côté serveur seulement, jamais envoyé au navigateur), vérifie son format (`schema` 1, flux vers des services connus) et garde la dernière carte valide dans `/data/documents/carte.json` : GitHub ou Internet en panne, la carte reste, avec son âge.
- Routes `/api/carte` et `/api/carte/relire` (derrière la session). **Retirés** : la page `/documents/atlas.html`, `/api/documents`, le téléchargement de la publication d'Atlas (`app/documents.py`). Variables inchangées (`ANNEAU_ATLAS_DEPOT`, `ANNEAU_GITHUB_JETON`).

## 0.10.6 — 18 novembre 2026 (cookies Secure)
- **Cookies `Secure` en https** (audit du 17/11/2026, même correctif dans toutes les applis maison) : ouverte en https (directement, derrière Tailscale Serve qui le dit par `X-Forwarded-Proto`, ou d'après l'origine de la page), l'appli pose ses cookies de session avec l'attribut `Secure` : ils ne partent jamais en clair. En http (adresse locale), rien ne change.
- `entrypoint.sh` refuse de lancer l'appli en root quand `/data` appartient à root (dossier créé par Docker) et dit le remède ; dépannage seulement : `MAISON_ROOT_ACCEPTE=oui`.

## 0.10.5 — 18 novembre 2026 (révocation du cookie commun)
- **« Se déconnecter » dans l'Anneau ferme vraiment la connexion commune** (audit du 17/11/2026, même correctif dans toutes les applis maison) : le cookie commun `maison_session` porte maintenant la génération tenue par l'Anneau (« génération.expiration.signature ») ; « Se déconnecter » l'augmente, et chaque appli la lit dans l'annuaire de l'Anneau (`/externe/services`, au plus une minute de retard) : un cookie commun d'avant la déconnexion ne vaut plus nulle part. Si l'Anneau ne répond pas, le cookie reste accepté comme avant (rien ne se bloque). **Toutes les applis doivent être à jour ensemble** ; une seule reconnexion est demandée après la mise à jour.
- Module commun `maison.py` (socle 0.8.0) : `generation_commune()`, `definir_generation_commune()` ; l'annuaire lit aussi `generation_commune` (une ancienne réponse de l'Anneau, liste seule, reste lue).
- L'Anneau publie `generation_commune` dans `/externe/services` et sa génération des sessions sert aussi au cookie commun.

## 0.10.4 — 17 novembre 2026 (corrections de l'audit, suite)
- Import de `homelab.yml` : la détection d'une valeur en clair reconnaît aussi `PASSWD`, `PWD`, les clés (`TS_AUTHKEY`…), `WEBHOOK`, `DSN`, et les valeurs courtes ou avec ponctuation ; aucun faux positif sur le `homelab.yml` du coffre (vérifié).
- Un pourcentage de disque `NaN` envoyé par Home Assistant ne casse plus `/api/etat`.

## 0.10.3 — 17 novembre 2026 (connexion plus sûre)
- **Connexion plus sûre** (audit du 17/11/2026, même correctif dans toutes les applis maison) :
  - un cookie portant un caractère non ASCII donnait une erreur 500 sur toute l'API ; il est maintenant simplement refusé ;
  - les clés qui signent les cookies (celui de l'appli et le cookie commun `maison_session` posé par l'Anneau) sont tirées du mot de passe par PBKDF2 : un cookie capté sur le réseau local ne permet plus de chercher le mot de passe à grande vitesse. **Toutes les applis doivent être à jour ensemble** ; une seule reconnexion est demandée après la mise à jour ;
  - des essais de mot de passe lancés en parallèle ne contournent plus le délai : au-delà de 30 essais en 5 minutes, tout est refusé sans comparer.
- Module commun `maison.py` (socle 0.7.0) : l'annuaire de l'Anneau est relu 30 s après un échec (avant : 10 min sans adresses après un redémarrage de la stack) ; un réglage `nan` ou infini est refusé ; un `reglages.json` abîmé est mis de côté (`.corrompu`) au lieu d'être écrasé.

## 0.10.2 — 17 novembre 2026 (corrections de l'audit)
- **Bug** : une seule tuile avec une adresse au port invalide (ex. `http://nas:80a/health`) arrêtait toute la veille, sans rien afficher. Le port est contrôlé à la lecture de `services.yaml` (la ligne est signalée et écartée), et une sonde qui plante compte comme « ne répond pas » sans priver les autres de leur résultat.
- **Bug** : un `services.yaml` illisible (modifié à la main) empêchait l'Anneau de démarrer. L'exemple s'affiche alors à la place, avec l'erreur en tête des Réglages ; réimporter le bon fichier suffit.
- Exemples d'adresses du journal remplacés par des adresses inventées (règle des dépôts publics).
- Tests : 103 (dont `test_veille_robuste.py`).

## 0.10.1 — 17 novembre 2026
- **Lien vers l'adresse https dans la page Variables.** Ouverte en http (adresse locale), la page Variables donne maintenant un lien cliquable « Ouvrir cette page en https ». L'adresse est tirée des tuiles : les applis du NAS dont la tuile ouvre en https et sonde en http sur l'hôte de la maison donnent le nom Tailscale et l'écart de port (+1000). Exemple : `http://192.0.2.90:8094` mène à `https://nas.exemple.ts.net:9094/#/variables`. Sans tuile qui le permette, le texte d'avant reste.
- Serveur : `GET /api/stack` rend aussi `adresse_https`. Aucune variable nouvelle.
- Vérifié le 17/11 sur le PC de Julien : en https, la page ne charge rien en http (ni ressource, ni image, ni cadre) et Edge la tient pour un contexte sûr. L'alerte « connexion non sécurisée » vue une fois venait de l'état d'avant le rechargement.
- Tests : 99 (dont la page ouverte par un nom non sûr, avec et sans tuile https).

## 0.10.0 — 17 novembre 2026
**Toute la sauvegarde dans l'Anneau** (décision du 17/11, après le conseil) : ce qu'Atlas faisait pour la sauvegarde passe ici.
- **Page Sauvegardes** (`#/sauvegardes`, lien depuis Réglages) : chaque sauvegarde se déplie — par appli, version et réglages, ce qui a changé depuis la précédente, applis ratées ; « Seulement les applis qui ont changé » ; Télécharger. Réglages ne garde que l'heure, « Sauvegarder maintenant », la dernière collecte et un lien.
- **Page Variables** (`#/variables`) :
  - **Fichiers de la stack** : importer `homelab.yml` (refusé en entier s'il porte une valeur en clair ou du balisage Markdown), le télécharger, télécharger le `services.yaml` actuel.
  - **Clé de chiffrement** : générer une paire age dans la page (clé privée montrée une fois, à cocher « rangée hors de la maison », jamais gardée ni envoyée) ; empreinte de la clé publique à comparer avec la copie du coffre.
  - **Chiffrer l'export de Portainer** (coller ou choisir un fichier) puis le ranger ; seul le texte chiffré part ; le texte clair est effacé.
  - **Exports chiffrés** : ouvrir un export avec la clé privée (déchiffré dans la page, compatible avec l'outil `age`) ; valeurs masquées avec « Afficher », variables à remplir manquantes, variables que la stack n'utilise plus ; « Copier toutes les variables (avec valeurs) », « Télécharger homelab.env », « Voir le texte », « Oublier ».
  - **Variables de la stack** : liste pliable avec recherche, défaut ou « à remplir », services qui la lisent, lien vers sa note dans Obsidian (nom du coffre réglable, « Maison » au départ).
- **HTTPS seulement pour les secrets** : générer, chiffrer et ouvrir sont désactivés quand la page n'est pas en contexte sûr (http par l'adresse locale) ; la page renvoie à l'adresse https (Tailscale, :9094) ou à `age` en ligne de commande.
- **Tuile « Export des variables ancien »** (À traiter) quand une clé publique est posée et que le dernier export a plus de 30 jours, ou qu'il n'y en a aucun ; « Voir » mène à Variables.
- Serveur : routes `/api/stack` (lire, importer), `/api/stack/fichier`, `/api/services/fichier` ; réglage `coffre_obsidian`. Aucune variable nouvelle.
- Atlas et sa relecture restent en service jusqu'à la bascule (après 7 jours d'essai sans écart) ; `ANNEAU_ATLAS_DEPOT` et `ANNEAU_GITHUB_JETON` partiront à ce moment-là.
- Tests : 96 (dont l'aller-retour de chiffrement avec l'outil `age`, clé privée et texte clair jamais envoyés ni gardés).

## 0.9.1 — 16 novembre 2026
- **Rétention des sauvegardes** (décision du 16/11 au soir) : fini le premier de chaque mois. On garde les **30 dernières sauvegardes automatiques**, la **première de chaque trimestre pour les 3 derniers trimestres**, et les **5 dernières sauvegardes à la demande**.
- Tests : 80.

## 0.9.0 — 16 novembre 2026
- **Deux familles de sauvegardes.** « Sauvegarder maintenant » écrit désormais son propre fichier, horodaté (`AAAA-MM-JJ-HHMMSS-manuelle.json`) : il n'écrase plus la sauvegarde automatique du jour. On garde les **5 dernières sauvegardes à la demande** et les **30 dernières automatiques** (plus la première de chaque mois, comme avant).
- Les routes `/api/sauvegardes/{...}`, `/api/restaurer` et `/externe/sauvegardes/{appli}` acceptent les deux formes d'identifiant ; une restauration se fait à partir de l'une ou l'autre.
- Tests : 79 (dont la rétention des deux familles et le non-écrasement de l'automatique).

## 0.8.0 — 16 novembre 2026
- **Sauvegarde des réglages des applis maison.** Chaque jour à l'heure choisie (03:30 au départ), l'Anneau demande ses réglages à chaque appli maison du fichier des services et les range dans son dossier, un fichier par jour (les 30 derniers jours, plus le premier de chaque mois). Une appli qui ne répond pas, ou qui enverrait un secret, est notée « ratée » sans gêner les autres. Bouton « Sauvegarder maintenant ».
- **Tuile « Sauvegarde ratée »**, en or, dans un nouveau rang « À traiter » de l'écran d'accueil, quand la dernière collecte a raté une appli, quand le fichier n'a pas pu être écrit, ou quand rien n'a réussi depuis 36 heures. Ce n'est pas une panne, et rien ne part vers Home Assistant.
- **Réglages › Sauvegarde** : l'heure, la dernière collecte (applis lues, ratées et pourquoi), les fichiers à télécharger, la clé publique où Atlas chiffre l'export des variables, et les exports chiffrés reçus. Une clé privée est refusée dès le navigateur. **Réglages › Restaurer** : remettre les réglages de l'Anneau d'une sauvegarde.
- Les applis maison relisent leurs sauvegardes chez l'Anneau pour leur bouton « Restaurer » (jeton commun).
- Atlas peut déposer un export **chiffré** des variables (jamais de texte clair accepté) ; les 30 derniers sont gardés et partent avec Hyper Backup.
- Une tuile peut se retirer de la collecte par `sauvegarde: false` dans le fichier des services.
- **Ancien nom retiré** : `ANNEAU_PASSWORD` n'est plus lu, seulement `MAISON_PASSWORD`.
- Tests : 53 du serveur, 24 d'écran.

## 0.7.0 — 16 novembre 2026
- **Annuaire pour les applis maison** : `GET /externe/services` (jeton commun `MAISON_JETON` ; vide : adresse fermée ; `MAISON_JETON_ANCIEN` accepté pendant un changement) rend le nom, la famille, l'adresse locale et l'adresse privée de chaque tuile. Les applis y lisent les liens vers les autres au lieu d'une IP et d'un port codés chez elles (module commun du socle 0.5.0). Rien d'autre n'en sort : ni sonde, ni état, ni secret.
- Module commun `app/maison.py` (contrat 1) ; le mot de passe se lit dans `MAISON_PASSWORD`, avec repli sur `ANNEAU_PASSWORD`.
- Tests : annuaire fermé, jeton refusé, contenu limité ; copie du module non retouchée.

## 0.6.0 — 15 novembre 2026
- **Importer le fichier des services depuis Réglages**, au lieu de le déposer dans le dossier de données : « Importer un fichier », choisir le `services.yaml` (celui qu'Atlas donne dans Fichiers), « Remplacer ». L'Anneau le lit en entier avant d'écrire : un fichier illisible, ou sans aucun service valable, est refusé et rien ne change. L'ancien fichier est gardé à côté sous le nom `services.precedent.yaml` (un seul secours : celui d'avant le dernier import).
- Le fichier peut toujours se poser à la main, puis « Recharger le fichier ». L'Anneau écrit désormais `services.yaml` dans son dossier de données, et seulement à cet import ; toujours pas d'éditeur dans l'interface.
- Tests : 33 du serveur, 22 d'écran.

## 0.5.1 — 14 novembre 2026
- Un service ouvert, les **réglages** restent à portée : une icône tout en bas de la colonne des familles, à gauche (au bout de la ligne des familles sur téléphone).

## 0.5.0 — 14 novembre 2026
- **Atlas dans l'Anneau.** L'Anneau relit chaque jour la carte de la maison (le fichier `atlas.html` de la publication « derniere » du dépôt privé d'Atlas) et la garde dans son dossier (`documents/`). Elle s'ouvre par une tuile, comme un service, à l'adresse `/documents/atlas.html` — seulement avec une session de l'Anneau ou le cookie commun.
- Deux variables nouvelles, facultatives : `ANNEAU_ATLAS_DEPOT` (« baloodusudouest/atlas ») et `ANNEAU_GITHUB_JETON` (jeton GitHub en lecture seule sur ce dépôt). Vides : pas d'Atlas, rien d'autre ne change.
- **Réglages › Atlas** : reçue quand, dernier essai, l'erreur s'il y en a une (jeton refusé, publication introuvable…), « Relire Atlas maintenant » et « Ouvrir Atlas à côté ». Un échec garde l'ancienne carte ; le jeton n'est jamais montré et ne part pas vers le stockage où GitHub redirige.

## 0.4.2 — 13 novembre 2026
- **Les notifications disent le passage d'un état à l'autre**, avec une flèche : « Grimmory : répond → ne répond plus », « Grimmory : ne répond plus → répond de nouveau », « Volume 1 de Synology : plein à 99,9 % → 99,1 % », « Home Assistant : muet → envoie de nouveau son état ».
- **Une panne ouverte puis close entre deux envois de Home Assistant ne fait plus qu'une ligne** : « Grimmory : ne répond plus → répond de nouveau (coupure brève) », au lieu d'une ligne rouge puis d'une verte, et le titre ne la compte plus comme une panne.
- L'écran de l'Anneau ne change pas. Rien à changer dans Home Assistant.

## 0.4.1 — 13 novembre 2026
- **Home Assistant n'envoie plus qu'une fois par heure** (et dès qu'un état de volume ou la mise à jour de DSM change). L'Anneau le dit muet après 90 minutes sans envoi, au lieu de 5. Réglable dans le fichier des services : `reglages: silence_ha: <minutes>`.
- Tests : 20 du serveur, 18 d'écran.

## 0.4.0 — 13 novembre 2026
- **Les services ouverts restent chargés.** Passer d'un service à l'autre, ou revenir à l'anneau, ne recharge plus rien : on retrouve chaque service où on l'avait laissé. Huit au plus restent ouverts, le plus ancien cède sa place. Un point sur la pastille dit qu'un service est resté ouvert. Toucher le service déjà affiché le recharge.
- Tests : 19 du serveur, 18 d'écran.

## 0.3.1 — 13 novembre 2026
- **iPhone : le service ouvert prend toute la largeur de l'écran.** Les icônes des familles passent en ligne en haut, à côté de l'anneau ; les services de la famille dessous ; le cadre en dessous, bord à bord. À côté de la colonne d'icônes, le cadre n'avait que les trois quarts de l'écran : les applis y débordaient et se lisaient coupées. Sur PC, rien ne change.

## 0.3.0 — 13 novembre 2026
- **Connexion commune.** À la connexion, l'Anneau pose un cookie « maison_session » que les applis de la maison acceptent : elles s'ouvrent dans le cadre sans redemander le mot de passe, quand elles sont servies par la même adresse que lui (voir `hote_local`). Les services qui ont leurs propres comptes ne sont pas concernés. Le cookie est signé avec le mot de passe commun : une appli qui a un autre mot de passe continue de demander le sien. Il vaut trente jours, ou jusqu'au changement du mot de passe ; « Se déconnecter » le retire du navigateur.

## 0.2.2 — 13 novembre 2026
- **Se connecter à un service dans le cadre.** Quand l'Anneau était ouvert par un autre nom ou une autre adresse que celle des services (nom du NAS, adresse Tailscale), le navigateur traitait le service comme un site tiers et refusait son cookie : le mot de passe était accepté mais la page de connexion revenait. Réglage `hote_local` : l'Anneau donne alors les services de cet hôte sous le nom par lequel il est lui-même ouvert, port gardé (en http seulement).
- Tests : 18 du serveur, 16 d'écran.

## 0.2.1 — 13 novembre 2026
- **iPhone : les noms de famille ne sont plus rognés** quand une autre famille est dépliée (le « M » de Médias, le « n » de Maison perdaient un morceau). Les familles en retrait changent de couleur au lieu de devenir translucides.

## 0.2.0 — 13 novembre 2026
- **Tout s'ouvre dans l'Anneau, sauf refus.** Un service sans réglage `cadre` est désormais affiché dans l'Anneau. L'Anneau lit ce que chaque service dit de son affichage dans une autre page (`X-Frame-Options`, `Content-Security-Policy : frame-ancestors`) : s'il l'interdit, il s'ouvre à côté et la fiche dit pourquoi. Relu tous les dix tours et à « Recharger le fichier ».
- Dans le fichier : `cadre: true` force le cadre, `cadre: false` l'interdit, rien (ou `auto`) laisse l'Anneau essayer.
- Un service éteint exprès n'est pas affiché dans un cadre vide.
- Tests : 17 du serveur, 16 d'écran.

## 0.1.2 — 13 novembre 2026
- **Le cadre laisse passer l'appareil photo**, le plein écran et la copie : une appli de numérisation peut s'ouvrir dans l'Anneau. L'appareil photo en direct demande que l'Anneau et le service soient tous deux ouverts en HTTPS ; le navigateur demande toujours l'accord.
- Tests : 15 du serveur, 16 d'écran.

## 0.1.1 — 13 novembre 2026
- **Le bouton du milieu de la souris** sur un service (sur l'anneau ou dans les pastilles) l'ouvre dans un nouvel onglet du navigateur, sans quitter l'anneau ni changer le service affiché.
- Tests : 15 du serveur, 16 d'écran.

## 0.1.0 — 13 novembre 2026
Première version : la vue, sans aucun pouvoir d'écrire.

- **L'anneau** : les familles écrites à la plume le long du cercle, en texte seul. Toucher une famille la déplie ; toucher un service l'ouvre.
- **La vue réduite** : l'anneau d'or en haut à gauche (retour), une colonne d'icônes par famille, les services en pastilles, et le service — dans un cadre s'il l'accepte, sinon son état et « Ouvrir », qui réutilise toujours la même fenêtre.
- **La veille** : chaque service interrogé toutes les minutes ; trois échecs ouvrent une panne, trois réussites la closent ; une machine qui tombe fait une seule panne ; un arrêt attendu n'en est pas une.
- **Deux rangs** : « en panne » (rouge lave) et « à faire quand tu veux » (bleu spectral), avec « Pris en compte ».
- **Home Assistant envoie** l'état des machines (volumes, mises à jour) ; l'Anneau ne détient aucun jeton. Un volume est en panne à partir du seuil du fichier (99,8 %). Sans envoi depuis cinq minutes : « Home Assistant est muet ».
- **Adresses** : ouvert par le réseau privé, l'Anneau donne les adresses du réseau privé ; sinon les locales.
- **Fraîcheur** affichée : dernière vérification, dernier envoi de Home Assistant, date du fichier des services.
- Le fichier des services se pose à la main dans le dossier de données ; sans lui, l'Anneau montre un exemple inventé.
- Tests : 15 du serveur, 14 d'écran (PC et iPhone).
