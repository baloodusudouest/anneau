"""« À traiter » des applis maison, réunis sur un écran de l'Anneau (0.23, contrat 4, socle 0.12.0).

Choix de Julien (13/12/2026) : une icône « À traiter » au centre de l'anneau ouvre un écran qui reprend CHAQUE tuile
« À traiter » de chaque appli (groupées par appli, celles de l'Anneau en premier) ; un toucher ouvre l'appli dans un
nouvel onglet, sur cette tuile.

L'Anneau lit GET <appli>/api/maison/a-traiter avec sa clé ANNEAU_CLE, côté serveur (la clé ne va jamais au
navigateur) : toutes les 10 minutes dans la veille, et quand l'écran s'ouvre (relecture si la dernière a plus d'une
minute). Les applis visées sont les mêmes que pour les fiches « Connexion » (fiches.cibles). Une appli qui répond 404
n'a pas d'écran « À traiter » (ou pas encore le contrat 4) : elle n'apparaît pas. Une appli éteinte ou en veille n'est
pas lue. La réponse est relue champ par champ ; seules les tuiles dont le nombre est > 0 sont gardées.
Bibliothèque standard et httpx seulement.
"""
from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime, timezone

from . import maison
from .fiches import Lecteur, lire_http

CHEMIN = "/api/maison/a-traiter"
DELAI = 10.0                     # secondes : l'appli répond en 8 s au plus (socle), un peu de marge
PERIODE = 600                    # relecture dans la veille : toutes les 10 minutes
FRAIS = 60                       # à l'ouverture de l'écran : relu si la dernière lecture a plus d'une minute
_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
_LIEN = re.compile(r"^#/[A-Za-z0-9/_-]{0,60}$")


def _tuiles(corps: dict) -> list[dict]:
    lien = corps.get("lien") if isinstance(corps.get("lien"), str) and _LIEN.match(corps["lien"]) else "#/a-traiter"
    sortie = []
    for b in corps.get("tuiles") or []:
        if not isinstance(b, dict):
            continue
        ident, n = str(b.get("id") or ""), b.get("nombre")
        if not _ID.match(ident) or isinstance(n, bool) or not isinstance(n, int) or n <= 0:
            continue
        sortie.append({"id": ident, "nom": (maison.nettoyer_detail(str(b.get("nom") or "")) or ident)[:60],
                       "nombre": n, "lien": f"{lien}?tuile={ident}"})       # le lien est refait ici, jamais repris tel quel
    return sortie


async def lire_une(cle_tuile: str, nom: str, b: str, cle: str, lire: Lecteur | None = None) -> dict | None:
    """{"cle", "nom", "etat": ok | refus | injoignable | erreur, "phrase", "tuiles", "total"} ; None : pas de contrat 4."""
    vide = {"cle": cle_tuile, "nom": nom, "tuiles": [], "total": 0}
    try:
        statut, corps = await asyncio.wait_for((lire or lire_http)("GET", b + CHEMIN, cle), timeout=DELAI + 1)
    except asyncio.TimeoutError:
        return {**vide, "etat": "injoignable", "phrase": f"{nom} n'a pas répondu en {int(DELAI)} s."}
    except Exception as exc:                                    # noqa: BLE001 — réseau, nom inconnu…
        return {**vide, "etat": "injoignable", "phrase": f"{nom} n'a pas répondu ({exc.__class__.__name__})."}
    if statut == 404:
        return None
    if statut == 401:
        return {**vide, "etat": "refus",
                "phrase": f"{nom} refuse la clé de l'Anneau : ANNEAU_CLE n'est pas la même des deux côtés."}
    if statut != 200 or not isinstance(corps, dict):
        return {**vide, "etat": "erreur", "phrase": f"{nom} a répondu {statut}."}
    tuiles = _tuiles(corps)
    if corps.get("erreur") and not tuiles:
        return {**vide, "etat": "erreur",
                "phrase": f"{nom} : {maison.nettoyer_detail(str(corps['erreur'])) or 'calcul impossible'}."}
    return {**vide, "etat": "ok", "phrase": "", "tuiles": tuiles, "total": sum(t["nombre"] for t in tuiles)}


SOCLE_MIN = (0, 12, 0)           # contrat 4 : une appli plus ancienne n'a pas /api/maison/a-traiter


def a_le_contrat(version_socle) -> bool:
    """0.23.1 : une appli n'est lue que si son /health annonce le socle 0.12.0 ou plus. Sans cela, sa garde répond 401
    à une adresse qu'elle ne connaît pas, et l'Anneau croyait à une clé refusée (vu par Julien le 13/12/2026)."""
    try:
        return tuple(int(x) for x in str(version_socle or "").split(".")[:3]) >= SOCLE_MIN
    except ValueError:
        return False


class Collecte:
    """Dernière lecture de toutes les applis ; une seule lecture à la fois."""

    def __init__(self, horloge=time.monotonic):
        self.horloge = horloge
        self.applis: list[dict] = []
        self.le: str | None = None
        self._quand = float("-inf")
        self._verrou = asyncio.Lock()

    def age(self) -> float:
        return self.horloge() - self._quand

    async def lire(self, cibles: dict[str, tuple[str, str]], cle: str, eteints: set[str] = frozenset(),
                   lire: Lecteur | None = None) -> None:
        async with self._verrou:
            if not cle:
                self.applis, self._quand = [], self.horloge()
                self.le = datetime.now(timezone.utc).isoformat(timespec="seconds")
                return
            visees = [(k, n, b) for k, (n, b) in cibles.items() if k not in eteints]
            res = await asyncio.gather(*(lire_une(k, n, b, cle, lire) for k, n, b in visees))
            self.applis = sorted((r for r in res if r is not None), key=lambda r: r["nom"].lower())
            self._quand = self.horloge()
            self.le = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def vue(self, cle: str) -> dict:
        """Ce que l'écran montre : applis avec des tuiles, applis en défaut (refus, injoignable, erreur), total."""
        avec = [a for a in self.applis if a["tuiles"]]
        defauts = [{"cle": a["cle"], "nom": a["nom"], "etat": a["etat"], "phrase": a["phrase"]}
                   for a in self.applis if a["etat"] != "ok"]
        return {"applis": avec, "defauts": defauts, "total": sum(a["total"] for a in avec), "le": self.le,
                "ferme": not cle}
