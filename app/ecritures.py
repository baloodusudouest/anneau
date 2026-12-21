"""Le Journal commun de l'Anneau (0.26.0, format.md § 11) : les phrases, et la reprise de l'ancien historique.

Avant la 0.26.0, l'Anneau gardait ses ordres (allumer, éteindre, mettre à jour, réveiller) dans `journal-ecritures.jsonl`,
une ligne JSON par ordre : `{"quand", "quoi", "tuile", "resultat", "conteneur"…}`. Ce fichier reste écrit (la route
`/api/conteneurs/journal` et les tests le lisent) ; chaque ligne s'écrit AUSSI au Journal commun, en phrase du quotidien,
et les anciennes lignes y sont reprises une fois, sans perte.

Ce module ne touche ni au réseau ni à Portainer : des fonctions pures (phrases, clés de reprise) et la reprise elle-même.
Jamais de secret : une ligne ancienne n'en porte pas, et `Journal.migrer` écarte de toute façon un champ qui en a l'air.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path

log = logging.getLogger("anneau")

# Nom de l'ordre → (nom de la chose faite, genre) : « Mise à jour de X : lancée ». Le genre accorde le participe.
ORDRES = {
    "allumer": ("Démarrage", "m"),
    "eteindre": ("Extinction", "f"),
    "mettre-a-jour": ("Mise à jour", "f"),
    "allumer-et-mettre-a-jour": ("Démarrage et mise à jour", "m"),
    "reveil": ("Réveil", "m"),
}
# Résultat noté → (participe au masculin, au féminin, vient d'une tâche de fond ?)
RESULTATS = (
    ("lancé", "lancé", "lancée", False),
    ("refusé", "refusé", "refusée", False),
    ("fini", "terminé", "terminée", True),
    ("échec", "raté", "ratée", True),
    ("délai dépassé", "trop long (délai dépassé)", "trop longue (délai dépassé)", True),
    ("perdu", "perdu de vue", "perdue de vue", True),
)
SANS_RESULTAT = {
    "veille": "{nom} mise en veille",
    "sortie de veille": "{nom} sortie de veille",
    "laissée allumée": "{nom} laissée allumée (retirée de la liste de veille)",
}
SERVICES = {"reveil": "home-assistant"}


def taille_lisible(octets: int) -> str:
    """« 9,1 Ko » (virgule française) ; moins de 1 Ko : « 812 o »."""
    n = max(0, int(octets))
    if n < 1024:
        return f"{n} o"
    if n < 1024 * 1024:
        return f"{round(n / 102.4) / 10:g}".replace(".", ",") + " Ko"
    return f"{round(n / 104857.6) / 10:g}".replace(".", ",") + " Mo"


_MOIS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.")


def date_courte(iso: str) -> str:
    """« 20 nov. 2026 » (heure de la machine) : la date commune (format.md § 11), jamais « 20/11 »."""
    d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    if d.tzinfo is not None:
        d = d.astimezone()
    return f"{d.day} {_MOIS[d.month - 1]} {d.year}"


def date_heure(iso: str) -> str:
    """« 20 déc. 2026, 12:29 » (heure de la machine : l'Anneau tourne à l'heure de Paris)."""
    d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    if d.tzinfo is not None:
        d = d.astimezone()
    return f"{d.day} {_MOIS[d.month - 1]} {d.year}, {d.hour:02d}:{d.minute:02d}"


def phrase_export(le: str, taille: int) -> str:
    """La ligne d'un export chiffré : « Export chiffré · 20 déc. 2026, 12:29 · 9,1 Ko »."""
    return f"Export chiffré · {date_heure(le)} · {taille_lisible(taille)}"


def phrase_ordre(ligne: dict) -> dict | None:
    """Une ligne du journal des écritures → {phrase, detail, origine, service}, ou None si elle n'est pas lisible.
    `origine` : « ecran » pour un geste (lancé, refusé, liste changée), « automatique » pour ce que l'Anneau constate
    seul ensuite (fini, échec, délai, perdu)."""
    quoi = str(ligne.get("quoi") or "").strip()
    nom = str(ligne.get("tuile") or "").strip()
    resultat = str(ligne.get("resultat") or "").strip()
    if not quoi or not nom:
        return None
    origine = "ecran"
    if quoi in SANS_RESULTAT:
        phrase = SANS_RESULTAT[quoi].format(nom=nom)
    else:
        chose, genre = ORDRES.get(quoi, (quoi.capitalize(), "m"))
        etat = ""
        for debut, m, f, seul in RESULTATS:
            if resultat == debut or resultat.startswith(debut + " :") or resultat.startswith(debut + ":"):
                etat = f if genre == "f" else m
                if seul:
                    origine = "automatique"
                break
        de = "d'" if ligne.get("groupe") and nom[:1].upper() in "AEIOUÉÈ" else "de "      # « d'Immich »
        phrase = f"{chose} {de}{nom} : {etat}" if etat else f"{chose} {de}{nom}"
    # le détail technique (replié à l'écran) : ce que Portainer ou Watchtower ont dit, le conteneur, la machine
    morceaux = []
    if resultat:
        morceaux.append(f"résultat : {resultat}")
    for k in ("conteneur", "machine", "liste"):
        if ligne.get(k) not in (None, ""):
            morceaux.append(f"{k} : {ligne[k]}")
    return {"phrase": phrase, "detail": " ; ".join(morceaux) or None, "origine": origine,
            "service": SERVICES.get(quoi, "portainer")}


def cle_de_reprise(brut: str, rang: int = 0) -> str:
    """Clé stable d'une ligne de l'ancien fichier : empreinte du texte exact de la ligne (et son rang parmi des lignes
    identiques). Jamais de marque globale : un fichier restauré en arrière, ou un journal refait, se rattrape au démarrage
    suivant sans rien écrire deux fois."""
    h = hashlib.sha256(brut.encode("utf-8")).hexdigest()[:20]
    return f"ecriture-{h}" + (f"-{rang}" if rang else "")


def ecrire_ordre(journal, ligne: dict, texte: str) -> bool:
    """Un ordre qui vient d'être noté dans le fichier : la ligne du Journal ET la clé de reprise s'écrivent dans UNE seule
    transaction (tout ou rien). La clé prend le premier rang libre : deux ordres identiques dans la même seconde font deux
    lignes, et la reprise du fichier, au démarrage suivant, ne les réécrit pas."""
    p = phrase_ordre(ligne)
    if p is None:
        return False
    brut = texte.strip()
    with journal._transaction() as c:                 # BEGIN IMMEDIATE … COMMIT ; une erreur annule les deux
        rang = 0
        while c.execute("SELECT 1 FROM migrations WHERE cle = ?", (cle_de_reprise(brut, rang),)).fetchone():
            rang += 1
        c.execute("INSERT INTO migrations (cle, le) VALUES (?, ?)",
                  (cle_de_reprise(brut, rang), journal._maintenant().isoformat(timespec="seconds")))
        journal._inserer(c, "ordre", p["phrase"], p["origine"], p["service"], None, None, None, False, p["detail"])
    return True


def _instant(texte):
    try:
        d = datetime.fromisoformat(str(texte).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.astimezone() if d.tzinfo is None else d


def reprendre_ecritures(journal, chemin: Path, avant: datetime | None = None) -> int:
    """Reprend `journal-ecritures.jsonl` dans le Journal commun, ligne par ligne (non annulables, jamais purgées).
    `avant` : l'instant du démarrage ; une ligne plus récente est un ordre du fonctionnement en cours, déjà écrit au Journal
    par `ecrire_ordre` : elle n'est pas reprise. Rend le nombre de lignes reprises. Fichier absent ou ligne illisible :
    sautés, jamais d'erreur (le démarrage n'attend pas : appelé dans un fil)."""
    try:
        lignes = chemin.read_text(encoding="utf-8").splitlines()
    except OSError:
        return 0
    vus: dict[str, int] = {}
    reprises = 0
    for brut in lignes:
        brut = brut.strip()
        if not brut:
            continue
        rang = vus.get(brut, 0)
        vus[brut] = rang + 1
        try:
            ligne = json.loads(brut)
            p = phrase_ordre(ligne) if isinstance(ligne, dict) else None
            if p is None:
                continue
            quand = _instant(ligne.get("quand"))
            if avant is not None and quand is not None and quand > avant:
                continue
            ancienne = {"phrase": p["phrase"], "origine": p["origine"], "service": p["service"], "detail": p["detail"],
                        "le": str(ligne.get("quand") or "") or None}
            reprises += journal.migrer([ancienne], cle_de_reprise(brut, rang))
        except Exception as exc:      # noqa: BLE001 — une ligne illisible ne bloque pas les autres
            log.warning("reprise d'une ligne de l'ancien journal des écritures ratée (%s)", type(exc).__name__)
    return reprises
