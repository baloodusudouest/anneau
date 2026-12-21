"""Sauvegarde des réglages des applis maison (0.8 ; contrat de sauvegarde 1 du module commun).

Chaque jour à l'heure réglée (Réglages › Sauvegarde, défaut 03:30), et sur le bouton « Sauvegarder maintenant »,
l'Anneau demande à chaque appli maison de services.yaml ses réglages d'usage :

    GET <adresse de base>/externe/sauvegarde     Authorization: Bearer <MAISON_JETON>     10 s au plus

L'adresse de base est la sonde de la tuile sans son « /health » : seules les tuiles dont la sonde finit par
« /health » sont des applis maison (une tuile peut s'en retirer par « sauvegarde: false »). Une appli qui ne répond
pas, ou dont la réponse n'a pas « contrat == 1 », ou qui porte une clé qui ressemble à un secret, est notée ratée ;
rien n'est écrit pour elle et les autres continuent.

Fichiers, dans <données>/sauvegardes/ :
  AAAA-MM-JJ.json            {"contrat": 1, "le", "applis": {<id>: <réponse>}, "ratees": {<tuile>: <raison>},
                              "complete": ["mois", "trimestre", "annee"] | absent, "inchangees": [<id>] | absent,
                              "reportees": [<id>] | absent, "tuiles": {<tuile>: <id>}}
                             sauvegarde automatique (une par jour, remplacée le même jour). 0.25.0 (charte 0.17.0,
                             format.md § 8) : les 7 dernières, qui ne gardent que les applis dont les réglages ont changé
                             (ou dont la dernière copie sortirait des 7) ; plus la copie COMPLÈTE la plus récente du mois,
                             du trimestre et de l'année, faite au premier passage réussi de la période (une seule copie
                             quand mois, trimestre et année commencent le même jour) : 10 au plus
  AAAA-MM-JJ-HHMMSS-manuelle.json
                             même contenu, pour « Sauvegarder maintenant » (jamais remplacée ni touchée par
                             la collecte automatique ; 5 dernières gardées)
  etat.json                  dernière collecte, dernière réussie, journal court des collectes
  variables/AAAA-MM-JJ-HHMMSS.age   exports chiffrés des variables, fabriqués dans le navigateur (page Variables de l'Anneau depuis la 0.10)
                             (l'Anneau ne voit jamais le texte clair ; 30 derniers gardés)

Ces fichiers partent avec le dossier de l'Anneau dans Hyper Backup. Bibliothèque standard et httpx seulement.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from datetime import date, datetime
from pathlib import Path
from typing import Awaitable, Callable
from urllib.parse import urlsplit, urlunsplit

import httpx

from . import maison

log = logging.getLogger("anneau.sauvegardes")

DOSSIER = "sauvegardes"
GARDES_JOURS = 7             # 0.25.0 : dernières sauvegardes automatiques gardées (30 avant)
PERIODES = ("mois", "trimestre", "annee")   # 0.25.0 : une copie complète gardée pour chacune (la plus récente)
GARDES_MANUELLES = 5         # dernières sauvegardes « Sauvegarder maintenant » gardées
GARDES_VARIABLES = 30        # derniers exports chiffrés gardés
DELAI = 10                   # secondes au plus par appli
SILENCE = 36 * 3600          # sans collecte réussie depuis 36 h : « Sauvegarde ratée »
VIEIL_EXPORT = 30 * 86400    # 0.10 : le dernier export chiffré des variables a plus de 30 jours : « Export des variables ancien »
HISTORIQUE = 60              # lignes du journal des collectes gardées
TAILLE_VARIABLES = 1024 * 1024
DEBUT_AGE = "-----BEGIN AGE ENCRYPTED FILE-----"
FIN_AGE = "-----END AGE ENCRYPTED FILE-----"

# Réglages d'usage de l'Anneau (maison.Reglages dans <données>/reglages.json). Aucune ancienne variable à reprendre.
DEFAUTS = {"heure_sauvegarde": "03:30", "cle_publique": "",
           "coffre_adresse": "",   # 0.22.5 : adresse de SilverBullet (liens vers les notes du coffre) ; vide : pas de lien
           "veille": ""}      # 0.22 : clés des tuiles en veille, séparées par des virgules (« gazette,comptoir »)
# 0.22.5 : « coffre_obsidian » (nom du coffre pour les liens obsidian://, depuis la 0.10) n'est plus lu : Obsidian est retiré
# depuis le 18/11/2026. Une ancienne valeur dans reglages.json ou dans une sauvegarde est ignorée.      # 0.22 : clés des tuiles en veille, séparées par des virgules (« gazette,comptoir »)
EXCLUS = ("cle_publique",)   # jamais dans la sauvegarde de l'Anneau (est_secret l'écarte déjà : « cle »)

RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_APPLI = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
RE_HEURE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
RE_CLE_TUILE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
RE_CLE_AGE = re.compile(r"^age1[02-9ac-hj-np-z]{58}$")       # clé publique age : bech32, 62 caractères
RE_EXPORT = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{6}(-\d{1,3})?\.age$")
RE_ADRESSE_COFFRE = re.compile(r"^https?://[^\s/?#]+(/[^\s?#]*)?$")   # 0.22.5 : adresse de SilverBullet, sans ? ni #
RE_MANUELLE = re.compile(r"^(\d{4}-\d{2}-\d{2})-\d{6}(-\d{1,3})?-manuelle$")


class Refus(ValueError):
    """Une valeur reçue n'est pas acceptable ; le message se montre tel quel."""


# ---------------------------------------------------------------- réglages de l'Anneau

def valider(valeurs: dict) -> dict:
    """Vérifie les réglages reçus de l'écran (PUT /api/reglages) avant de les ranger."""
    if not isinstance(valeurs, dict):
        raise Refus("Réglages attendus sous forme d'un objet.")
    propres = {}
    for k, v in valeurs.items():
        if k not in DEFAUTS:
            continue
        if not isinstance(v, str):
            raise Refus(f"{k} : texte attendu.")
        v = v.strip()
        if k == "heure_sauvegarde" and not RE_HEURE.match(v):
            raise Refus("heure_sauvegarde : une heure « HH:MM » est attendue (par exemple 03:30).")
        if k == "cle_publique":
            v = valider_cle(v)
        if k == "veille":
            v = joindre_veille(lire_veille(v, strict=True))
        if k == "coffre_adresse":
            v = v.rstrip("/")
            if v and (len(v) > 200 or not RE_ADRESSE_COFFRE.match(v)):
                raise Refus("coffre_adresse : l'adresse de SilverBullet, par exemple « https://<NAS>:9101 » (200 caractères au plus, sans ? ni #).")
        propres[k] = v
    return propres


def lire_veille(texte: str, strict: bool = False) -> list[str]:
    """0.22 : « gazette, comptoir » → ["comptoir", "gazette"] (triées, sans doublon). strict : une clé fausse est refusée."""
    sortie = set()
    for x in str(texte or "").split(","):
        x = x.strip()
        if not x:
            continue
        if not RE_CLE_TUILE.match(x):
            if strict:
                raise Refus(f"veille : « {x} » n'est pas une clé de tuile (minuscules, chiffres, « - »).")
            continue
        sortie.add(x)
    return sorted(sortie)


def joindre_veille(cles) -> str:
    return ",".join(sorted(set(cles)))


def valider_cle(v: str) -> str:
    v = (v or "").strip()
    if v.upper().startswith("AGE-SECRET-KEY-"):
        raise Refus("C'est une clé privée : elle ne doit jamais être donnée à l'Anneau. Seule la clé publique « age1… » se pose ici.")
    if v and not RE_CLE_AGE.match(v):
        raise Refus("cle_publique : une clé publique age est attendue (« age1… », 62 caractères).")
    return v


# ---------------------------------------------------------------- chemins

def dossier(data: Path) -> Path:
    return data / DOSSIER


def dossier_variables(data: Path) -> Path:
    return dossier(data) / "variables"


def date_valide(le: str) -> bool:
    if not isinstance(le, str) or not RE_DATE.match(le):
        return False
    try:
        date.fromisoformat(le)
        return True
    except ValueError:
        return False


def identifiant_valide(le: str) -> bool:
    """Une sauvegarde : « AAAA-MM-JJ » (automatique) ou « AAAA-MM-JJ-HHMMSS-manuelle » (à la demande)."""
    if date_valide(le):
        return True
    m = RE_MANUELLE.match(le) if isinstance(le, str) else None
    return bool(m) and date_valide(m.group(1))


def _nom_manuel(data: Path, t: datetime) -> str:
    base = t.strftime("%Y-%m-%d-%H%M%S")
    nom, n = f"{base}-manuelle", 1
    while (dossier(data) / f"{nom}.json").exists():
        n += 1
        nom = f"{base}-{n}-manuelle"
    return nom


def _ecrire_atomique(chemin: Path, contenu: str | bytes) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_name(chemin.name + ".tmp")
    try:
        if isinstance(contenu, bytes):
            tmp.write_bytes(contenu)
        else:
            tmp.write_text(contenu, encoding="utf-8")
        os.replace(tmp, chemin)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


# ---------------------------------------------------------------- état et journal des collectes

_EN_MEMOIRE: dict[str, dict] = {}     # état qui n'a pas pu être écrit (disque plein, dossier fermé) : gardé en mémoire


def lire_etat(data: Path) -> dict:
    if str(data) in _EN_MEMOIRE:
        return json.loads(json.dumps(_EN_MEMOIRE[str(data)]))
    try:
        e = json.loads((dossier(data) / "etat.json").read_text(encoding="utf-8"))
        if isinstance(e, dict):
            return e
    except (OSError, ValueError):
        pass
    return {}


def _garder_etat(data: Path, e: dict) -> None:
    try:
        _ecrire_atomique(dossier(data) / "etat.json", json.dumps(e, ensure_ascii=False, indent=1))
        _EN_MEMOIRE.pop(str(data), None)
    except OSError as exc:
        _EN_MEMOIRE[str(data)] = e        # la tuile « Sauvegarde ratée » s'affiche quand même jusqu'au redémarrage
        log.warning("État des sauvegardes non enregistré : %s", exc)


def demarrer(data: Path, maintenant: datetime | None = None) -> dict:
    """Au démarrage : note depuis quand l'Anneau attend une première collecte (pour la règle des 36 h)."""
    e = lire_etat(data)
    if not e.get("depuis"):
        e["depuis"] = (maintenant or datetime.now().astimezone()).isoformat(timespec="seconds")
        _garder_etat(data, e)
    return e


def a_traiter(data: Path, maintenant: datetime | None = None, cle_publique: str = "") -> list[dict]:
    """La tuile « Sauvegarde ratée » de l'écran : dernière collecte avec des ratées, écriture ratée,
    ou aucune collecte réussie depuis 36 h ; 0.10 : la tuile « Export des variables ancien » quand une clé
    publique est posée et que le dernier export chiffré a plus de 30 jours (ou qu'il n'y en a aucun).
    Rien n'est envoyé à Home Assistant."""
    t = maintenant or datetime.now().astimezone()
    tuiles = _tuile_export(data, t) if cle_publique else []
    e = lire_etat(data)
    d = e.get("derniere") or {}
    raisons = []
    if d.get("erreur"):
        raisons.append(f"le fichier n'a pas pu être écrit ({d['erreur']})")
    elif d.get("ratees"):
        noms = sorted(d["ratees"])
        raisons.append(f"{len(noms)} appli(s) non lue(s) : " + ", ".join(noms[:4]) + (" …" if len(noms) > 4 else ""))
    reference = e.get("derniere_reussie") or e.get("depuis")
    try:
        ecoule = (t - datetime.fromisoformat(reference)).total_seconds() if reference else 0
    except (TypeError, ValueError):
        ecoule = 0
    if ecoule > SILENCE:
        raisons.append("aucune collecte réussie depuis plus de 36 h")
    if not raisons:
        return tuiles
    return [{"cle": "sauvegarde", "sorte": "sauvegarde", "phrase": "Sauvegarde ratée",
             "detail": " ; ".join(raisons), "le": d.get("le", "")}] + tuiles


def _tuile_export(data: Path, t: datetime) -> list[dict]:
    exports = liste_variables(data)
    if not exports:
        return [{"cle": "export-variables", "sorte": "sauvegarde", "phrase": "Export des variables ancien",
                 "detail": "aucun export chiffré des variables : à faire dans Variables", "le": ""}]
    try:   # la date est celle du nom (AAAA-MM-JJ-HHMMSS.age), qui survit à une copie ou une restauration
        fait = datetime.strptime(exports[0]["nom"][:17], "%Y-%m-%d-%H%M%S").replace(tzinfo=t.tzinfo)
        ecoule = (t - fait).total_seconds()
    except (TypeError, ValueError):
        return []
    if ecoule <= VIEIL_EXPORT:
        return []
    return [{"cle": "export-variables", "sorte": "sauvegarde", "phrase": "Export des variables ancien",
             "detail": f"le dernier export chiffré date de {int(ecoule // 86400)} jours : refaire l'export dans Variables",
             "le": exports[0]["le"]}]


# ---------------------------------------------------------------- collecte

Lecteur = Callable[[str, str], Awaitable[tuple[int, object]]]


async def lire_http(url: str, jeton: str) -> tuple[int, object]:
    """GET avec le jeton commun ; rend (statut, JSON ou None)."""
    async with httpx.AsyncClient(timeout=DELAI, verify=False, follow_redirects=False) as c:
        r = await c.get(url, headers={"Authorization": f"Bearer {jeton}", "User-Agent": "anneau"})
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, None


def base(sonde: str) -> str:
    """Adresse de base d'une appli maison : sa sonde sans « /health » (vide si la sonde n'est pas un /health)."""
    try:
        m = urlsplit(sonde or "")
    except ValueError:
        return ""
    chemin = m.path.rstrip("/")
    if m.scheme not in ("http", "https") or not m.netloc or not chemin.endswith("/health"):
        return ""
    return urlunsplit((m.scheme, m.netloc, chemin[: -len("/health")], "", "")).rstrip("/")


def applis_maison(fichier) -> list[tuple[str, str]]:
    """(nom de tuile, adresse de base) des tuiles qui sont des applis maison.

    0.11.2 (audit M5) : dès qu'une tuile porte « sauvegarde: true », seules ces tuiles sont collectées (le jeton commun
    ne part plus vers un service qui a seulement une sonde en /health). Sans aucun « true » (ancien fichier), on garde
    l'ancienne règle : toute sonde en /health, sauf « sauvegarde: false »."""
    sortie = []
    choisies = any(getattr(s, "sauvegarde", None) is True for s in fichier.services)
    for s in fichier.services:
        drapeau = getattr(s, "sauvegarde", None)
        if drapeau is False or (choisies and drapeau is not True):
            continue
        b = base(s.sonde)
        if b:
            sortie.append((s.nom, b))
    return sortie


def _cles_secretes(v, chemin: str = "") -> list[str]:
    trouvees = []
    if isinstance(v, dict):
        for k, x in v.items():
            if maison.est_secret(str(k)):
                trouvees.append(chemin + str(k))
            trouvees += _cles_secretes(x, chemin + str(k) + ".")
    elif isinstance(v, list):
        for x in v:
            trouvees += _cles_secretes(x, chemin)
    return trouvees


def examiner_reponse(reponse) -> str:
    """Raison du refus d'une réponse ; vide si elle est acceptable."""
    if not isinstance(reponse, dict):
        return "réponse illisible"
    if reponse.get("contrat") != maison.CONTRAT_SAUVEGARDE:
        return f"contrat {reponse.get('contrat')!r} au lieu de {maison.CONTRAT_SAUVEGARDE}"
    if not isinstance(reponse.get("appli"), str) or not RE_APPLI.match(reponse["appli"]):
        return "nom d'appli manquant ou invalide"
    if not isinstance(reponse.get("reglages"), dict):
        return "réglages manquants"
    secretes = _cles_secretes(reponse)
    if secretes:
        return "clé qui ressemble à un secret : " + ", ".join(secretes[:3])
    return ""


async def _une(nom: str, b: str, jeton: str, lire: Lecteur) -> tuple[str, dict | None, str]:
    try:
        statut, corps = await asyncio.wait_for(lire(b + "/externe/sauvegarde", jeton), timeout=DELAI + 1)
    except asyncio.TimeoutError:
        return nom, None, "pas de réponse en 10 s"
    except Exception as exc:                                    # noqa: BLE001 — une appli ratée n'arrête pas les autres
        return nom, None, f"injoignable ({exc.__class__.__name__})"
    if statut != 200:
        return nom, None, {401: "jeton refusé (401)", 404: "pas de sauvegarde ou porte fermée (404)"}.get(statut, f"réponse {statut}")
    raison = examiner_reponse(corps)
    return (nom, None, raison) if raison else (nom, corps, "")


def periode(sorte: str, jour: str) -> str:
    """Clé de la période d'une date « AAAA-MM-JJ » : « 2026-12 », « 2026-T4 » ou « 2026 »."""
    if sorte == "mois":
        return jour[:7]
    if sorte == "trimestre":
        return f"{jour[:4]}-T{(int(jour[5:7]) - 1) // 3 + 1}"
    return jour[:4]


def _autos(data: Path, sauf: str = "") -> list[tuple[str, dict]]:
    """Sauvegardes automatiques lisibles, de la plus ancienne à la plus récente (sans celle du jour `sauf`)."""
    sortie = []
    for f in sorted(dossier(data).glob("*.json")):
        if date_valide(f.stem) and f.stem != sauf:
            d = _lire_jour(data, f.stem)
            if d is not None:
                sortie.append((f.stem, d))
    return sortie


def periodes_a_ouvrir(data: Path, jour: str) -> list[str]:
    """0.25.0 : les périodes (mois, trimestre, année) qui n'ont pas encore de copie complète écrite pour `jour`.
    Une collecte ratée n'écrit rien : la copie se fait au premier passage réussi de la période."""
    faites = {(k, periode(k, n)) for n, d in _autos(data, sauf=jour) for k in (d.get("complete") or []) if k in PERIODES}
    return [k for k in PERIODES if (k, periode(k, jour)) not in faites]


def alleger(data: Path, jour: str, applis: dict) -> list[str]:
    """0.25.0 : retire de `applis` celles dont les réglages n'ont pas changé depuis leur dernière copie gardée, si cette
    copie reste parmi les 6 sauvegardes automatiques précédentes (avec celle du jour : 7 gardées). Rend les retirées."""
    autos = _autos(data, sauf=jour)
    recentes = {n for n, _ in autos[-(GARDES_JOURS - 1):]} if GARDES_JOURS > 1 else set()
    retirees = []
    for appli, corps in list(applis.items()):
        derniere = next(((n, d["applis"][appli]) for n, d in reversed(autos)
                         if isinstance((d.get("applis") or {}).get(appli), dict)), None)
        if derniere and derniere[0] in recentes and (derniere[1].get("reglages") or {}) == (corps.get("reglages") or {}):
            retirees.append(appli)
            del applis[appli]
    return sorted(retirees)


def _cle_de_tuile(nom: str) -> str:
    """« Douze points » -> « douze-points », « Kit d'urgence » -> « kit-d-urgence » (repli, jamais garanti)."""
    import unicodedata
    t = unicodedata.normalize("NFKD", nom or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def reporter(data: Path, jour: str, applis: dict, non_lues: set[str]) -> list[tuple[str, str]]:
    """0.25.0 : une appli éteinte ou non lue cette nuit garde sa dernière copie : elle est recopiée telle quelle dans la
    sauvegarde du jour (puis allégée comme les autres), sinon elle sortirait des 7 jours puis des copies complètes.
    La tuile est retrouvée par le champ « tuiles » des sauvegardes précédentes. Rend les (tuile, appli) reportées."""
    autos = _autos(data, sauf=jour)
    sortie = []
    for tuile in sorted(non_lues):
        appli = next((d["tuiles"][tuile] for _, d in reversed(autos)
                      if isinstance(d.get("tuiles"), dict) and isinstance(d["tuiles"].get(tuile), str)), None)
        if not appli:                       # sauvegardes d'avant la 0.25.0 (sans « tuiles ») : nom de tuile en clé
            appli = _cle_de_tuile(tuile)
        if not appli or appli in applis:
            continue
        copie = next((d["applis"][appli] for _, d in reversed(autos)
                      if isinstance((d.get("applis") or {}).get(appli), dict)), None)
        if copie:
            applis[appli] = copie
            sortie.append((tuile, appli))
    return sortie


def retention(data: Path) -> list[str]:
    """0.25.0 : garde les 7 dernières sauvegardes automatiques, la copie complète la plus récente du mois, du trimestre
    et de l'année (10 au plus), et les 5 dernières « à la demande » ; rend les noms retirés."""
    noms = [f.stem for f in dossier(data).glob("*.json")]
    autos = _autos(data)
    manuelles = sorted(n for n in noms if RE_MANUELLE.match(n) and date_valide(n[:10]))
    garder = {n for n, _ in autos[-GARDES_JOURS:]} | set(manuelles[-GARDES_MANUELLES:])
    if not any(d.get("complete") for _, d in autos):
        garder |= {n for n, _ in autos}     # passage à la 0.25.0 : rien d'automatique n'est retiré avant la 1re copie complète
    for k in PERIODES:
        completes = [n for n, d in autos if k in (d.get("complete") or [])]
        if completes:
            garder.add(completes[-1])
    retirees = [n for n in [n for n, _ in autos] + manuelles if n not in garder]
    for n in retirees:
        (dossier(data) / f"{n}.json").unlink(missing_ok=True)
    return retirees        # un fichier illisible n'est jamais effacé d'office : il reste pour qu'on le regarde
ETEINTE = "éteinte, pas sauvegardée cette nuit"    # 0.17


async def collecter(data: Path, fichier, propre: dict, jeton: str | None = None, lire: Lecteur | None = None,
                    maintenant: datetime | None = None, automatique: bool = False,
                    eteintes: set[str] | frozenset[str] = frozenset()) -> dict:
    """Une collecte : toutes les applis maison en même temps, puis un fichier (automatique : celui du jour, remplacé
    s'il existe ; à la demande : un fichier neuf, horodaté).
    `propre` est la sauvegarde de l'Anneau lui-même (sans passer par le réseau).
    0.17 : `eteintes` (noms de tuiles dont le conteneur est arrêté chez Portainer) ne sont pas demandées et ne comptent pas
    comme ratées : « éteinte, pas sauvegardée cette nuit » (champ `eteintes` du fichier et de la dernière collecte)."""
    t = maintenant or datetime.now().astimezone()
    jeton = maison.jeton_a_envoyer() if jeton is None else jeton
    lire = lire or lire_http
    cibles = applis_maison(fichier)
    eteintes_ici = {nom: ETEINTE for nom, _ in cibles if nom in eteintes}
    cibles = [(nom, b) for nom, b in cibles if nom not in eteintes_ici]
    applis: dict[str, dict] = {}
    ratees: dict[str, str] = {}
    if propre:
        applis[propre["appli"]] = propre
    if not jeton:
        ratees = {nom: "MAISON_JETON est vide : rien n'a été demandé" for nom, _ in cibles}
    tuiles: dict[str, str] = {}             # 0.25.0 : nom de tuile -> appli, pour reporter une appli non lue
    if jeton:
        for nom, corps, raison in await asyncio.gather(*(_une(nom, b, jeton, lire) for nom, b in cibles)):
            if corps is None:
                ratees[nom] = raison
            elif corps["appli"] != (propre or {}).get("appli"):     # la tuile d'Atlas peut renvoyer l'Anneau lui-même
                applis[corps["appli"]] = corps
                tuiles[nom] = corps["appli"]
    jour = t.date().isoformat()
    nom = jour if automatique else _nom_manuel(data, t)
    complete, inchangees, reportees = [], [], []
    if automatique:
        paires = reporter(data, jour, applis, set(ratees) | set(eteintes_ici))
        tuiles.update(dict(paires))
        reportees = sorted(a for _, a in paires)                         # 0.25.0 : copie complète au premier passage de la période, sinon allégée
        complete = periodes_a_ouvrir(data, jour)
        if not complete:
            inchangees = alleger(data, jour, applis)
    contenu = {"contrat": maison.CONTRAT_SAUVEGARDE, "le": t.isoformat(timespec="seconds"),
               "applis": applis, "ratees": ratees}
    if complete:
        contenu["complete"] = complete
    if inchangees:
        contenu["inchangees"] = inchangees
    if reportees:
        contenu["reportees"] = reportees
    if tuiles:
        contenu["tuiles"] = tuiles
    if eteintes_ici:
        contenu["eteintes"] = eteintes_ici
    erreur = ""
    retirees = 0
    try:
        _ecrire_atomique(dossier(data) / f"{nom}.json", json.dumps(contenu, ensure_ascii=False, indent=1))
        retirees = len(retention(data))
    except OSError as exc:
        erreur = str(exc) or exc.__class__.__name__
    e = lire_etat(data)
    derniere = {"le": contenu["le"], "fichier": f"{nom}.json", "applis": sorted(applis), "ratees": ratees,
                "eteintes": eteintes_ici, "erreur": erreur, "automatique": automatique,
                "complete": complete, "inchangees": inchangees, "retirees": retirees}
    e["derniere"] = derniere
    if automatique:
        e["auto_le"] = jour
    if not erreur:
        e["derniere_reussie"] = contenu["le"]
    ligne = (f"{contenu['le']} — " + ("collecte automatique" if automatique else "collecte à la demande")
             + (" complète (" + ", ".join(complete) + ")" if complete else "")
             + f" : {len(applis) + len(inchangees)} appli(s) lue(s)"
             + (f", {len(inchangees)} sans changement (pas recopiée(s))" if inchangees else "") + (f", {len(ratees)} ratée(s) ({', '.join(sorted(ratees))})" if ratees else "")
             + (f", {len(eteintes_ici)} éteinte(s), pas sauvegardée(s) ({', '.join(sorted(eteintes_ici))})" if eteintes_ici else "")
             + (f", fichier non écrit : {erreur}" if erreur else ""))
    e["historique"] = ([ligne] + list(e.get("historique") or []))[:HISTORIQUE]
    _garder_etat(data, e)
    (log.warning if (ratees or erreur) else log.info)("Sauvegarde : %s", ligne)
    return derniere


def a_lancer(data: Path, heure: str, maintenant: datetime) -> bool:
    """Vrai si la collecte automatique du jour est due (heure passée, pas encore faite aujourd'hui)."""
    if not RE_HEURE.match(heure or ""):
        heure = DEFAUTS["heure_sauvegarde"]
    return maintenant.strftime("%H:%M") >= heure and lire_etat(data).get("auto_le") != maintenant.date().isoformat()


# ---------------------------------------------------------------- lecture des fichiers

def _lire_jour(data: Path, le: str) -> dict | None:
    if not identifiant_valide(le):
        return None
    try:
        d = json.loads((dossier(data) / f"{le}.json").read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def liste(data: Path) -> list[dict]:
    """Pour la page Sauvegardes et Réglages : chaque fichier, la plus récente d'abord."""
    sortie = []
    for f in sorted(dossier(data).glob("*.json"), reverse=True):
        if not identifiant_valide(f.stem):
            continue
        d = _lire_jour(data, f.stem) or {}
        sortie.append({"date": f.stem, "le": d.get("le", ""), "applis": sorted((d.get("applis") or {})),
                       "ratees": d.get("ratees") or {}, "taille": f.stat().st_size,
                       "complete": [k for k in (d.get("complete") or []) if k in PERIODES],
                       "inchangees": [x for x in (d.get("inchangees") or []) if isinstance(x, str)]})
    return sortie


def fichier_du_jour(data: Path, le: str) -> dict | None:
    return _lire_jour(data, le)


def dates_de(data: Path, appli: str) -> list[str]:
    return [x["date"] for x in liste(data) if appli in x["applis"]]


def reglages_de(data: Path, appli: str, le: str) -> dict | None:
    d = _lire_jour(data, le)
    a = ((d or {}).get("applis") or {}).get(appli)
    if not isinstance(a, dict):
        return None
    return {"le": le, "version": a.get("version", ""), "reglages": a.get("reglages") or {}}


# ---------------------------------------------------------------- exports chiffrés des variables (page Variables, 0.10 ; Atlas avant)

def _entete_age(texte: str) -> bool:
    """Le contenu de l'armure, décodé, commence par l'en-tête d'age « age-encryption.org/v1 »."""
    import base64
    lignes = [l.strip() for l in texte.strip().splitlines()[1:-1] if l.strip()]
    try:
        brut = base64.b64decode("".join(lignes), validate=False)
    except (ValueError, TypeError):
        return False
    return brut.startswith(b"age-encryption.org/v1\n")


def ranger_variables(data: Path, texte: str, maintenant: datetime | None = None) -> dict:
    """Range un export chiffré par age (armure texte). Tout autre contenu est refusé : jamais de texte clair."""
    if len(texte.encode("utf-8")) > TAILLE_VARIABLES:
        raise Refus("Fichier trop gros (1 Mo au plus).")
    if not texte.startswith(DEBUT_AGE) or not texte.rstrip().endswith(FIN_AGE):
        raise Refus("Seul un fichier chiffré par age (« -----BEGIN AGE ENCRYPTED FILE----- ») est accepté : rien n'a été rangé.")
    if not _entete_age(texte):   # 0.11.2 (audit M7) : l'armure seule ne suffit pas, l'en-tête age doit être là
        raise Refus("Ce fichier a l'enveloppe d'age mais pas son en-tête (« age-encryption.org/v1 ») : rien n'a été rangé.")
    t = maintenant or datetime.now().astimezone()
    base_nom = t.strftime("%Y-%m-%d-%H%M%S")
    nom, n = f"{base_nom}.age", 1
    while (dossier_variables(data) / nom).exists():
        n += 1
        nom = f"{base_nom}-{n}.age"
    _ecrire_atomique(dossier_variables(data) / nom, texte)
    exports = sorted(dossier_variables(data).glob("*.age"))
    retires = []
    for f in exports[:-GARDES_VARIABLES]:
        f.unlink(missing_ok=True)
        retires.append(f.name)
    # 0.26.0 : « le » (l'instant du rangement) et « retires » (les plus anciens, au-delà de GARDES_VARIABLES) servent au Journal
    return {"nom": nom, "taille": len(texte.encode("utf-8")), "le": t.isoformat(timespec="seconds"), "retires": retires}


def liste_variables(data: Path) -> list[dict]:
    return [{"nom": f.name, "taille": f.stat().st_size,
             "le": datetime.fromtimestamp(f.stat().st_mtime).astimezone().isoformat(timespec="seconds")}
            for f in sorted(dossier_variables(data).glob("*.age"), reverse=True) if RE_EXPORT.match(f.name)]


def chemin_variables(data: Path, nom: str) -> Path | None:
    if not isinstance(nom, str) or not RE_EXPORT.match(nom):
        return None
    f = dossier_variables(data) / nom
    return f if f.is_file() else None

