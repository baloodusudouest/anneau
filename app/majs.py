"""0.18 : les applis de la stack homelab à mettre à jour, dans « À faire quand tu veux », avec un bouton par ligne.

Décisions de Julien du 22/11/2026 (docs/ajout-0.18.0.md) :
- toutes les applis de la stack homelab (étiquette com.docker.compose.project=homelab, lue chez Portainer), en une ligne
  repliée « N applis à mettre à jour » qui se déplie ;
- Portainer CE n'a pas d'API qui dise si une image est en retard (la route image_status est réservée à la version
  payante) : l'Anneau compare lui-même l'empreinte de l'image locale (RepoDigests) à celle du registre (registres.py),
  toutes les 6 h et sur « Vérifier maintenant » ;
- un bouton « Mettre à jour » par ligne, par Watchtower (POST /v1/update?image=…), comme celui des fiches ; les conteneurs
  protégés (ceux que la fiche ne touche jamais : l'Anneau, Immich, Watchtower, coffre-git, SilverBullet, Portainer) et
  les bases de données ont le bouton, avec une double confirmation (le serveur exige « protege: true ») ;
- une appli à version figée dans la stack (étiquette = numéro de version, ligne `figees:` de services.yaml) : ligne
  sans bouton « version X publiée, tu as Y : changer <VARIABLE> dans la stack » (dernière publication GitHub) ;
- la route reçoit l'identifiant d'une ligne de la liste lue par l'Anneau (le nom du conteneur relevé chez Portainer),
  jamais un nom libre ; le conteneur est relu chez Portainer (étiquette de la stack, en marche) avant l'ordre ;
- on ne se fie pas à la réponse de Watchtower : l'état réel est relu (nouvelle image, conteneur en marche) ;
  l'ordre est gardé sur le disque (majs.json) : il survit à un redémarrage, y compris celui de l'Anneau lui-même.

0.21 (27/11/2026, docs/ajout-0.21.0.md) : le QNAP (stack « media ») dans la même liste. Chaque ligne dit sa machine
(Synology ou QNAP) ; l'identifiant d'une ligne du QNAP est « qnap:<conteneur> » (celles du Synology gardent le nom seul :
un majs.json d'avant reste lisible). Une machine injoignable n'efface pas ses anciennes lignes et ne bloque pas
l'autre : elle est dite à part (« QNAP injoignable »). Le QNAP a son propre Watchtower.

0.22.1 (28/11/2026) : une appli arrêtée (en veille) garde son bouton : Watchtower la met à jour sans la rallumer
(WATCHTOWER_INCLUDE_STOPPED=true, WATCHTOWER_REVIVE_STOPPED=false dans les deux stacks). La fin se juge alors à la
nouvelle image seule, sans attendre « en marche » ; Watchtower qui ne voit aucun conteneur dit de vérifier ces variables.

0.27.0 (21/12/2026, décision du propriétaire) : des conteneurs d'un même groupe (Immich : serveur puis apprentissage) font
une seule ligne et un seul geste. Les lignes restent lues et gardées par conteneur ; le regroupement se fait à l'affichage
et à l'ordre (docs/ajout-0.27.0.md). Tous sont contrôlés avant le premier appel ; ils partent l'un après l'autre, et le
suivant n'est lancé que si le précédent a fini. Une seule ligne au Journal, à la fin du geste.

0.29.0 (30/12/2026, demande du propriétaire) : le firmware d'appareils flashés à la main (cadres PicPak), rubrique
`firmwares:` de services.yaml. Une ligne sans bouton quand le dossier du firmware a changé sur GitHub depuis le commit
installé. Ces lignes vivent à part (`self.firmwares`) : aucune route d'ordre ne les connaît (docs/ajout-0.29.0.md).
"""
from __future__ import annotations

import asyncio
import fnmatch
import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Callable

from .conteneurs import (DELAI_MAJ, ETIQUETTE_PROJET, ETIQUETTE_WATCHTOWER, GROUPES_DEFAUT, NOM_VALIDE, PROJET,
                         ErreurPortainer, ErreurWatchtower, Machine, Portainer, Refus, Watchtower, groupe_de,
                         image_pour_watchtower, interdit, maintenant)
from .registres import ErreurRegistre, Registres, cle_version, est_figee, etiquette

log = logging.getLogger("anneau.majs")

FICHIER = "majs.json"
PERIODE = 6 * 3600               # s : vérification des registres
RESULTAT_VISIBLE = 1800          # s : « mis à jour » reste écrit sur la ligne 30 min
EN_PARALLELE = 6                 # demandes simultanées aux registres
ETIQUETTE_VERSION = "org.opencontainers.image.version"
BASES = re.compile(r"(^|/)(postgres|postgresql|pgvecto[-a-z]*|vectorchord|redis|valkey|mariadb|mysql|mongo|mongodb)$")
PROTEGES = "conteneur protégé : pas de boutons sur sa fiche ; ici, la mise à jour demande deux confirmations"


def _depot_image(ref: str) -> str:
    return (ref or "").split("@")[0].rsplit(":", 1)[0] if ":" in (ref or "").split("/")[-1] else (ref or "").split("@")[0]


def protection(nom: str, ref: str) -> str:
    """Pourquoi ce conteneur demande une double confirmation (vide : une seule)."""
    if interdit(nom):
        return PROTEGES
    if BASES.search(_depot_image(ref).lower()):
        return "base de données : une nouvelle version peut demander une migration, sauvegarde conseillée"
    return ""


class MisesAJour:
    def __init__(self, data: Path, portainer: Portainer | None, watchtower: Watchtower | None = None,
                 watchtower_manque: str = "", registres: Registres | None = None,
                 horloge: Callable[[], float] = time.time, noter: Callable[..., None] | None = None,
                 qnap: Machine | None = None):
        self.data, self.portainer, self.watchtower = data, portainer, watchtower
        self.watchtower_manque = watchtower_manque or "Watchtower n'est pas relié"
        self.synology = Machine("synology", "Synology", portainer, PROJET, watchtower, self.watchtower_manque)
        self.qnap = qnap if qnap is not None and qnap.portainer is not None else None
        self.registres = registres or Registres()
        self.groupes = lambda: GROUPES_DEFAUT              # posé par main d'après services.yaml
        self._horloge = horloge
        self._noter = noter
        self.reveil: asyncio.Event | None = None
        self._verrou = asyncio.Lock()
        self._taches: set[asyncio.Task] = set()
        m = self._lire()
        self.lignes: dict[str, dict] = m.get("lignes", {})
        self.ordres: dict[str, dict] = m.get("ordres", {})
        self.firmwares: dict[str, dict] = m.get("firmwares", {})
        self.non_verifiees: list[dict] = m.get("non_verifiees", [])
        self.lu_le: str = m.get("lu_le", "")
        self.lu_t: float = float(m.get("lu_t") or 0)
        self.erreur: str = m.get("erreur", "")
        self.injoignables: dict[str, str] = m.get("injoignables", {}) if isinstance(m.get("injoignables", {}), dict) else {}
        self.en_verification = False

    @property
    def actif(self) -> bool:
        return self.portainer is not None

    @property
    def machines(self) -> list[Machine]:
        return [self.synology] + ([self.qnap] if self.qnap else [])

    def _machine(self, ligne_ou_ordre: dict) -> Machine | None:
        """La machine d'une ligne ou d'un ordre ; une ligne d'avant la 0.21 (sans machine) est au Synology."""
        if (ligne_ou_ordre or {}).get("machine", "synology") == "qnap":
            return self.qnap
        return self.synology

    @staticmethod
    def _ident(m: Machine, nom: str) -> str:
        return nom if m.cle == "synology" else f"{m.cle}:{nom}"

    # ------------------------------------------------------------ disque
    def _lire(self) -> dict:
        try:
            d = json.loads((self.data / FICHIER).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        if not isinstance(d, dict):
            return {}
        for k in ("lignes", "ordres", "firmwares"):
            if not isinstance(d.get(k, {}), dict):
                d[k] = {}
        return d

    def _garder(self) -> None:
        try:
            self.data.mkdir(parents=True, exist_ok=True)
            neuf = self.data / (FICHIER + ".nouveau")
            neuf.write_text(json.dumps({"lignes": self.lignes, "ordres": self.ordres, "firmwares": self.firmwares,
                                        "non_verifiees": self.non_verifiees,
                                        "lu_le": self.lu_le, "lu_t": self.lu_t, "erreur": self.erreur,
                                        "injoignables": self.injoignables},
                                       ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(neuf, self.data / FICHIER)
        except OSError as exc:
            log.warning("Liste des mises à jour non enregistrée : %s", exc)

    def noter(self, resultat: str, nom: str, **plus) -> None:
        if self._noter is not None:
            self._noter("mettre-a-jour", nom, resultat, liste="a-faire", **plus)

    # ------------------------------------------------------------ vérification
    def a_verifier(self) -> bool:
        return self.actif and self._horloge() - self.lu_t >= PERIODE

    async def verifier(self, fichier, tuiles_versions: list[dict] | None = None) -> None:
        """Relit la liste des conteneurs de la stack, puis l'empreinte publiée de chaque image. Portainer injoignable :
        l'ancienne liste reste, l'erreur est dite."""
        if not self.actif:
            return
        async with self._verrou:
            self.en_verification = True
            try:
                await self._verifier(fichier, tuiles_versions or [])
            finally:
                self.en_verification = False
                self.registres.oublier()

    async def _verifier(self, fichier, tuiles_versions: list[dict]) -> None:
        par_cle = {t["cle"]: t for t in tuiles_versions}
        sem = asyncio.Semaphore(EN_PARALLELE)
        lignes, non = {}, []
        lues: set[str] = set()                             # machines relues ce tour-ci
        for m in self.machines:
            try:
                liste = await m.portainer.lister(m.projet)
            except ErreurPortainer as exc:
                if m is self.synology:
                    self.erreur = exc.phrase
                else:
                    self.injoignables[m.cle] = f"{m.nom} injoignable : {exc.phrase}"
                continue
            lues.add(m.cle)
            if m is self.synology:
                self.erreur = ""
            else:
                self.injoignables.pop(m.cle, None)

            async def un(c: dict, m: Machine = m) -> tuple[dict | None, dict | None]:
                async with sem:
                    return await self._examiner(c, fichier, par_cle, m)

            for ligne, rate in await asyncio.gather(*(un(c) for c in liste)):
                if ligne:
                    lignes[ligne["id"]] = ligne
                if rate:
                    non.append(rate)
        for ident, ligne in self.lignes.items():           # machine injoignable : ses anciennes lignes restent
            if (ligne.get("machine") or "synology") not in lues and ident not in lignes:
                lignes[ident] = ligne
        for ident, o in self.ordres.items():             # une ligne dont la mise à jour tourne reste affichée
            if o.get("etat") == "en_cours" and ident in self.lignes and ident not in lignes:
                lignes[ident] = self.lignes[ident]
            for x in (o.get("membres") or []) if o.get("etat") == "en_cours" else []:
                k = self._ident_membre(o, x["conteneur"])
                if k in self.lignes and k not in lignes:
                    lignes[k] = self.lignes[k]
        if self.qnap is None:
            self.injoignables.pop("qnap", None)
            lignes = {k: v for k, v in lignes.items() if (v.get("machine") or "synology") != "qnap"}
        self.firmwares = await self._examiner_firmwares(fichier, non)
        self.lignes, self.non_verifiees = lignes, sorted(non, key=lambda x: x["nom"])
        self.lu_t, self.lu_le = self._horloge(), maintenant()
        self._garder()

    async def _examiner_firmwares(self, fichier, non: list[dict]) -> dict[str, dict]:
        """0.29.0 : les firmwares suivis qui ont changé sur GitHub depuis le commit installé. GitHub muet : l'ancienne
        ligne reste si elle parle toujours du même commit installé, et la raison est dite."""
        sortie = {}
        for f in getattr(fichier, "firmwares", ()):
            ident = f"firmware:{f['cle']}"
            try:
                neuf = await self.registres.dernier_firmware(f["depot"], f["branche"], f["dossier"])
            except ErreurRegistre as exc:
                non.append({"nom": f["nom"], "machine": "", "raison": str(exc)})
                if (self.firmwares.get(ident) or {}).get("installe") == f["commit"]:
                    sortie[ident] = self.firmwares[ident]
                continue
            if neuf["commit"].startswith(f["commit"]):
                continue
            version = await self.registres.version_firmware(f["depot"], neuf["commit"], f["dossier"])
            a, b = cle_version(f["version"]), cle_version(version)
            jour = "/".join(reversed(neuf["date"][:10].split("-")))
            if a and b and b > a:
                quoi = f"firmware {f['version'].lstrip('v')} → {version.lstrip('v')} (du {jour})"
            else:
                quoi = f"firmware modifié le {jour}" + (f", toujours numéroté {version.lstrip('v')}" if b and a == b else "")
            sortie[ident] = {"id": ident, "nom": f["nom"], "sorte": "firmware", "installe": f["commit"],
                             "version": f["version"], "version_neuve": version, "commit": neuf["commit"][:7],
                             "phrase": f"{quoi} : à flasher à la main"}
        return sortie

    def _tuile(self, nom: str, fichier, m: Machine | None = None) -> object | None:
        m = m or self.synology
        qnap_tuiles = self.qnap.tuiles if self.qnap else ""
        for s in fichier.services:
            du_qnap = bool(qnap_tuiles) and (s.machine or "").strip().lower() == qnap_tuiles.strip().lower()
            if (m.cle == "qnap") != du_qnap:
                continue                                   # 0.21 : une tuile n'est cherchée que sur sa machine
            if nom in {s.conteneur, s.depot, s.cle}:
                return s
        return None

    async def _examiner(self, c: dict, fichier, par_cle: dict, m: Machine | None = None) -> tuple[dict | None, dict | None]:
        m = m or self.synology
        noms = [str(n).lstrip("/") for n in (c.get("Names") or []) if str(n).strip()]
        nom = noms[0] if noms else ""
        if not NOM_VALIDE.match(nom):
            return None, None
        labels = c.get("Labels") or {}
        if labels.get(ETIQUETTE_PROJET) != m.projet:
            return None, None
        ref = str(c.get("Image") or "")
        if not ref or ref.startswith("sha256:"):             # étiquette déplacée : le nom vient de l'inspection
            try:
                d = await m.portainer.inspecter(nom)
            except ErreurPortainer:
                d = None
            ref = str(((d or {}).get("Config") or {}).get("Image") or "")
        if not ref or "@" in ref:
            return None, None                                  # épinglée par empreinte : rien à comparer
        img = await m.portainer.image(str(c.get("ImageID") or "")) or {}
        version_locale = str(((img.get("Config") or {}).get("Labels") or {}).get(ETIQUETTE_VERSION) or "")
        tuile = self._tuile(nom, fichier, m)
        tv = par_cle.get(getattr(tuile, "cle", ""), {}) if tuile else {}
        base = {"id": self._ident(m, nom), "conteneur": nom, "machine": m.cle, "machine_nom": m.nom,
                "nom": getattr(tuile, "nom", "") or nom, "image": ref,
                "running": str(c.get("State") or "") == "running",
                "watchtower_non": str(labels.get(ETIQUETTE_WATCHTOWER) or "").strip().lower() == "false",
                "protege": protection(nom, ref)}
        if est_figee(ref):
            regle = next((f for f in getattr(fichier, "figees", ()) if fnmatch.fnmatchcase(nom, f["conteneur"])), None)
            if not regle:
                return None, None                              # figée sans ligne figees: : rien à dire
            try:
                publiee = await self.registres.derniere_version(regle["depot"])
            except ErreurRegistre as exc:
                return None, {"nom": base["nom"], "machine": m.nom, "raison": str(exc)}
            locale = etiquette(ref)
            a, b = cle_version(locale), cle_version(publiee)
            if not a or not b or b <= a:
                return None, None
            var = regle.get("variable") or ""
            return {**base, "sorte": "figee", "version": locale, "version_neuve": publiee, "variable": var,
                    "phrase": f"version {publiee.lstrip('v')} publiée, tu as {locale.lstrip('v')}"
                              + (f" : changer {var} dans la stack" if var else " : changer la version dans la stack")}, None
        try:
            distante = await self.registres.empreinte(ref)
        except ErreurRegistre as exc:
            return None, {"nom": base["nom"], "machine": m.nom, "raison": str(exc)}
        locales = {str(x).split("@")[-1] for x in (img.get("RepoDigests") or []) if "@" in str(x)}
        if not locales:
            return None, {"nom": base["nom"], "machine": m.nom,
                          "raison": "empreinte de l'image locale inconnue (image construite sur place ?)"}
        if distante in locales:
            return None, None
        version = tv.get("version") or version_locale
        neuve = tv.get("publiee") if tv.get("publiee") and tv.get("publiee") != version else ""
        # 0.22.8 (vu le 13/12/2026 : « 0.3.3 → 0.3.0 » sur Racines) : la dernière publiée n'est relue sur GitHub qu'une
        # fois par heure ; plusieurs versions sorties dans l'heure la laissent plus vieille que celle en service.
        # Jamais de flèche vers une version plus ancienne : seulement « nouvelle image publiée ».
        a, b = cle_version(version), cle_version(neuve)
        if neuve and (a is None or b is None or b <= a):
            neuve = ""
        phrase = f"{version} → {neuve}" if version and neuve else "nouvelle image publiée"
        return {**base, "sorte": "maj", "version": version, "version_neuve": neuve, "phrase": phrase,
                "empreinte_neuve": distante}, None

    # ------------------------------------------------------------ ordres
    def en_cours(self) -> bool:
        return any(o.get("etat") == "en_cours" for o in self.ordres.values())

    def presse(self) -> bool:
        return self.en_cours()

    def _bouton(self, ligne: dict, lecture_seule: bool) -> str:
        """Pourquoi la ligne n'a pas de bouton (vide : il est là)."""
        if ligne.get("sorte") == "figee":
            return ""                                          # la phrase dit quoi faire
        m = self._machine(ligne)
        if m is None:
            return "le QNAP n'est plus relié (ANNEAU_QNAP_PORTAINER_ENV vide)"
        if m.watchtower is None:
            return m.watchtower_manque
        if lecture_seule:
            return "lecture seule : l'Anneau ne donne aucun ordre"
        if ligne.get("watchtower_non"):
            return f"étiquette {ETIQUETTE_WATCHTOWER}=false : Watchtower ne le met jamais à jour"
        _, raison = image_pour_watchtower(ligne.get("image", ""))
        return raison

    # ------------------------------------------------------------ groupes (0.27.0)
    @staticmethod
    def _ident_membre(ligne_ou_ordre: dict, conteneur: str) -> str:
        return conteneur if (ligne_ou_ordre.get("machine") or "synology") == "synology" else f"qnap:{conteneur}"

    def _affichees(self) -> dict[str, dict]:
        """Les lignes montrées : celles des conteneurs seuls, et une par groupe (et par machine) qui a du retard."""
        sortie, paquets = {}, {}
        for ident, ligne in self.lignes.items():
            g = groupe_de(self.groupes(), ligne.get("conteneur", ""))
            if g is None:
                sortie[ident] = ligne
                continue
            machine = ligne.get("machine") or "synology"
            paquets.setdefault((machine, g["cle"]), (g, {}))[1][ligne["conteneur"]] = ligne
        for (machine, cle), (g, par_nom) in paquets.items():
            membres = [par_nom[c] for c in g["conteneurs"] if c in par_nom]
            figee = next((x for x in membres if x.get("sorte") == "figee"), None)
            modele = figee or next((x for x in membres if x.get("version_neuve")), membres[0])
            protege = PROTEGES if any(interdit(c) for c in g["conteneurs"]) else \
                next((x["protege"] for x in membres if x.get("protege")), "")
            ident = f"groupe:{cle}" if machine == "synology" else f"{machine}:groupe:{cle}"
            sortie[ident] = {**modele, "id": ident, "nom": g["nom"], "machine": machine, "protege": protege,
                             "membres": list(g["conteneurs"]), "lignes_membres": membres}
        return sortie

    def connue(self, ident: str) -> bool:
        return ident in self.lignes or ident in self._affichees()

    # ------------------------------------------------------------ contrôles avant un ordre
    async def _controler(self, m: Machine, conteneur: str, nom: str, protege_confirme: bool) -> tuple[dict, str, str]:
        """Le conteneur relu chez Portainer passe-t-il toutes les barrières ? Rend (inspection, image, protection)."""
        try:
            d = await m.portainer.inspecter(conteneur)
        except ErreurPortainer as exc:
            raise Refus(502, exc.phrase) from exc
        if d is None:
            raise Refus(404, f"Portainer ne connaît plus de conteneur « {conteneur} ».")
        config = d.get("Config") or {}
        labels = config.get("Labels") or {}
        if str(d.get("Name") or "").lstrip("/") != conteneur:
            raise Refus(403, "Portainer rend un autre conteneur que celui de la liste.")
        if labels.get(ETIQUETTE_PROJET) != m.projet:
            raise Refus(403, f"Refusé : le conteneur n'a pas l'étiquette {ETIQUETTE_PROJET}={m.projet}.")
        if str(labels.get(ETIQUETTE_WATCHTOWER) or "").strip().lower() == "false":
            raise Refus(409, f"{nom} porte l'étiquette {ETIQUETTE_WATCHTOWER}=false.")
        image, raison = image_pour_watchtower(str(config.get("Image") or ""))
        if raison:
            raise Refus(409, f"« Mettre à jour » absent : {raison}.")
        protege = protection(conteneur, str(config.get("Image") or ""))
        if protege and not protege_confirme:
            raise Refus(409, f"Double confirmation demandée : {protege}.")
        return d, image, protege

    async def ordonner(self, ident: str, protege_confirme: bool, lecture_seule: bool) -> dict:
        ligne = self._affichees().get(ident)
        seul = ident.removeprefix("qnap:")
        g = groupe_de(self.groupes(), seul)
        nom = (ligne or {}).get("nom") or ident
        try:
            if not self.actif:
                raise Refus(404, "Portainer n'est pas réglé.")
            if g is not None:
                nom = seul
                raise Refus(409, f"{seul} se met à jour avec {g['nom']}.")
            if ligne is None or ligne.get("sorte") != "maj":
                raise Refus(404, "Cette appli n'est pas dans la liste des mises à jour : la relire.")
            if lecture_seule:
                raise Refus(403, "Lecture seule : l'Anneau ne donne aucun ordre.")
            m = self._machine(ligne)
            if m is None:
                raise Refus(409, "Le QNAP n'est plus relié (ANNEAU_QNAP_PORTAINER_ENV vide).")
            if m.watchtower is None:
                raise Refus(409, f"« Mettre à jour » absent : {m.watchtower_manque}.")
            if (self.ordres.get(ident) or {}).get("etat") == "en_cours":
                raise Refus(409, f"La mise à jour de {nom} est déjà en cours.")
            if ligne.get("protege") and not protege_confirme:
                raise Refus(409, f"Double confirmation demandée : {ligne['protege']}.")
            membres, protege = [], ""
            for conteneur in ligne.get("membres") or [ligne["conteneur"]]:     # tous contrôlés avant le premier appel
                d, image, p = await self._controler(m, conteneur, conteneur if ligne.get("membres") else nom,
                                                    protege_confirme)
                protege = protege or p
                membres.append({"conteneur": conteneur, "image_avant": str(d.get("Image") or ""),
                                "id_avant": str(d.get("Id") or ""), "image_param": image,
                                "arrete": not (d.get("State") or {}).get("Running")})   # 0.22.1 : sans le rallumer
        except Refus as r:
            plus = {"groupe": True} if (ligne or {}).get("membres") else {}
            self.noter(f"refusé : {r.phrase}", nom, conteneur=(ligne or {}).get("conteneur"), **plus)
            raise
        ordre = {"id": ident, "nom": nom, "etat": "en_cours", "debut": maintenant(), "debut_t": self._horloge(),
                 "phrase": "mise à jour en cours…", "detail": "", "wt": "attente", "protege": bool(protege),
                 "machine": m.cle, **membres[0]}
        if ligne.get("membres"):
            ordre.update(membres=membres, etape=0, faits=[],
                         phrase=f"mise à jour en cours : {membres[0]['conteneur']} (1/{len(membres)})…")
        self.ordres[ident] = ordre
        self._garder()
        if not ligne.get("membres"):                       # un groupe n'a qu'une ligne au Journal, à la fin
            self.noter("lancé", nom, conteneur=ordre["conteneur"], protege=bool(protege), machine=m.cle)
        self._lancer(ident)
        return dict(ordre)

    def _lancer(self, ident: str) -> None:
        o = self.ordres[ident]
        t = asyncio.create_task(self._par_watchtower(ident, o["image_param"], o.get("etape", 0)))
        self._taches.add(t)
        t.add_done_callback(self._taches.discard)
        if self.reveil is not None:
            self.reveil.set()

    async def _par_watchtower(self, ident: str, image: str, etape: int) -> None:
        def ordre_de_cette_etape() -> dict | None:       # la réponse d'un membre fini ne conclut jamais pour le suivant
            o = self.ordres.get(ident)
            return o if o and o.get("etat") == "en_cours" and o.get("etape", 0) == etape else None

        try:
            m = self._machine(self.ordres.get(ident) or {})
            if m is None or m.watchtower is None:
                raise ErreurWatchtower("Watchtower de cette machine n'est plus relié")
            r = await m.watchtower.mettre_a_jour(image)
        except ErreurWatchtower as exc:
            o = ordre_de_cette_etape()
            if o and exc.conclut:
                self._finir(ident, "echec", f"{exc.phrase} : pas de mise à jour.")
            elif o:
                o.update(wt="perdu", detail=f"{exc.phrase} ; l'état réel est relu.")
                self._garder()
            return
        except Exception as exc:                               # noqa: BLE001 — jamais de tâche muette
            log.exception("Mise à jour de %s", ident)
            o = ordre_de_cette_etape()
            if o:
                o.update(wt="perdu", detail=f"erreur ({exc.__class__.__name__}) ; l'état réel est relu.")
                self._garder()
            return
        finally:
            if self.reveil is not None:
                self.reveil.set()
        o = ordre_de_cette_etape()
        if o:
            o.update(wt="fini", wt_resume=r)
            self._garder()

    def _finir(self, ident: str, etat: str, phrase: str) -> None:
        o = self.ordres.get(ident)
        if not o or o.get("etat") != "en_cours":
            return
        membres = o.get("membres")
        if membres:
            courant, i = o["conteneur"], o["etape"]
            if etat == "fini":
                self.lignes.pop(self._ident_membre(o, courant), None)
                o["faits"].append([courant, phrase])
                if i + 1 < len(membres):                       # au suivant, avec son propre délai
                    o.pop("wt_resume", None)
                    o.update(membres[i + 1], etape=i + 1, wt="attente", detail="", debut_t=self._horloge(),
                             phrase=f"mise à jour en cours : {membres[i + 1]['conteneur']} ({i + 2}/{len(membres)})…")
                    self._garder()
                    self._lancer(ident)
                    return
                phrase = "mis à jour." if all(p == "mis à jour." for _, p in o["faits"]) else \
                    " ; ".join(f"{c} : {p.rstrip('.')}" for c, p in o["faits"]) + "."
            else:
                phrase = "".join(f"{c} : {p.rstrip('.')} ; " for c, p in o["faits"]) + f"{courant} : {phrase}"
                reste = [x["conteneur"] for x in membres[i + 1:]]
                if reste:
                    phrase += f" {', '.join(reste)} : pas lancé."
        o.update(etat=etat, phrase=phrase, fin=maintenant(), fin_t=self._horloge())
        if etat == "fini":
            self.lignes.pop(ident, None)                       # à jour : la ligne quitte la liste
        self._garder()
        plus = {"conteneur": o.get("conteneur"), "machine": o.get("machine") or "synology"}
        if membres:
            plus.update(conteneur=", ".join(x["conteneur"] for x in membres), groupe=True, protege=o.get("protege"))
        self.noter({"fini": "fini", "echec": "échec", "delai": "délai dépassé"}[etat] + " : " + phrase, o["nom"], **plus)

    async def suivre(self) -> None:
        """Fin d'une mise à jour, jugée à l'état réel chez Portainer : nouvelle image et conteneur en marche."""
        if not self.actif:
            return
        for ident, o in list(self.ordres.items()):
            if o.get("etat") != "en_cours":
                continue
            if self._horloge() - o.get("debut_t", 0) > DELAI_MAJ:
                self._finir(ident, "delai", "pas de réponse, voir Watchtower et Portainer.")
                continue
            m = self._machine(o)
            if m is None:
                self._finir(ident, "echec", "le QNAP n'est plus relié : état inconnu, voir Portainer.")
                continue
            try:
                d = await m.portainer.inspecter(o["conteneur"])
            except ErreurPortainer:
                continue
            if d is None:
                continue                                       # recréation en plein milieu : on attend
            neuve = str(d.get("Image") or "") not in ("", o.get("image_avant"))
            marche = bool((d.get("State") or {}).get("Running"))
            if o.get("arrete"):                                # 0.22.1 : appli arrêtée, la nouvelle image suffit
                self._suivre_arrete(ident, o, neuve, marche)
                continue
            if neuve and marche:
                self._finir(ident, "fini", "mis à jour.")
                continue
            if o.get("wt") != "fini":
                continue                                       # Watchtower travaille encore (ou attend son verrou)
            r = o.get("wt_resume") or {}
            if not marche:
                self._finir(ident, "echec", "le conteneur n'est pas en marche après le passage de Watchtower : voir Portainer.")
            elif r.get("failed"):
                self._finir(ident, "echec", "Watchtower signale un échec (voir son journal) : image inchangée.")
            elif r.get("skipped") and not r.get("scanned"):
                self._finir(ident, "echec", "Watchtower a sauté le conteneur : il n'a pas pu lire l'image (identifiants des images privées dans "
                                            "config.json, registre injoignable ?), voir le journal de Watchtower : rien n'a changé.")
            elif r and not r.get("scanned"):
                self._finir(ident, "echec", "Watchtower n'a trouvé aucun conteneur en marche de cette image : rien n'a changé.")
            elif not neuve:
                self._finir(ident, "fini", "déjà à jour (Watchtower n'a pas trouvé d'image plus récente).")

    def _suivre_arrete(self, ident: str, o: dict, neuve: bool, marche: bool) -> None:
        """0.22.1 : fin de la mise à jour d'un conteneur arrêté, jugée à la nouvelle image (jamais à « en marche »)."""
        if neuve:
            self._finir(ident, "fini", "mis à jour (toujours arrêté)." if not marche else "mis à jour.")
            return
        if o.get("wt") != "fini":
            return
        r = o.get("wt_resume") or {}
        if r.get("failed"):
            self._finir(ident, "echec", "Watchtower signale un échec (voir son journal) : image inchangée.")
        elif r and not r.get("scanned"):
            self._finir(ident, "echec", "Watchtower n'a pas vu le conteneur arrêté : WATCHTOWER_INCLUDE_STOPPED=true dans son "
                                        "service de la stack ? Rien n'a changé.")
        else:
            self._finir(ident, "fini", "déjà à jour (Watchtower n'a pas trouvé d'image plus récente).")

    def vider_resultats(self) -> None:
        t = self._horloge()
        for ident in [k for k, o in self.ordres.items() if o.get("fin_t") and t - o["fin_t"] > RESULTAT_VISIBLE]:
            del self.ordres[ident]

    # ------------------------------------------------------------ pour l'écran
    def vue(self, lecture_seule: bool) -> dict:
        if not self.actif:
            return {"actif": False, "lignes": [], "nombre": 0}
        self.vider_resultats()
        t = self._horloge()
        sortie = []
        affichees = self._affichees()
        idents = list(affichees) + [
            k for k, o in self.ordres.items()
            if k not in affichees and (o.get("fin_t") or o.get("etat") == "en_cours")
            and (o.get("membres") or groupe_de(self.groupes(), o.get("conteneur", "")) is None)]
        for ident in idents:
            ligne = affichees.get(ident) or {"id": ident, "nom": self.ordres[ident]["nom"], "sorte": "maj", "phrase": ""}
            o = self.ordres.get(ident)
            ordre = {k: o.get(k) for k in ("etat", "phrase", "detail", "debut", "fin")} if o else None
            if o and o.get("etat") != "en_cours" and t - o.get("fin_t", t) > RESULTAT_VISIBLE:
                ordre = None
            pourquoi = ""
            if ligne.get("sorte") == "maj" and ident in affichees:
                for x in ligne.get("lignes_membres") or [ligne]:
                    pourquoi = self._bouton(x, lecture_seule)
                    if pourquoi:
                        break
            membres = ligne.get("membres") or [x["conteneur"] for x in (o or {}).get("membres") or []]
            machine = ligne.get("machine") or (o or {}).get("machine") or "synology"
            sortie.append({"id": ident, "nom": ligne.get("nom"), "sorte": ligne.get("sorte"), "phrase": ligne.get("phrase", ""),
                           "machine": "QNAP" if machine == "qnap" else "Synology",
                           "version": ligne.get("version", ""), "version_neuve": ligne.get("version_neuve", ""),
                           # 0.18.1 : la protection ne se dit que là où il y a un bouton à confirmer
                           "protege": ligne.get("protege", "") if ligne.get("sorte") == "maj" else "", "ordre": ordre,
                           "bouton": ligne.get("sorte") == "maj" and ident in affichees and not pourquoi,
                           **({"membres": membres} if membres else {}),
                           "pourquoi": pourquoi})
        for ident, f in self.firmwares.items():               # 0.29.0 : jamais de bouton ni d'ordre
            sortie.append({**{k: f.get(k, "") for k in ("id", "nom", "sorte", "phrase", "version", "version_neuve")},
                           "machine": "", "protege": "", "ordre": None, "bouton": False, "pourquoi": ""})
        sortie.sort(key=lambda x: (x["sorte"] != "maj", (x["nom"] or "").lower()))
        a_faire = [x for x in sortie if x["id"] in affichees or x["id"] in self.firmwares]
        return {"actif": True, "lignes": sortie, "nombre": len(a_faire), "lu_le": self.lu_le, "erreur": self.erreur,
                "non_verifiees": self.non_verifiees, "en_verification": self.en_verification,
                "en_cours": self.en_cours(), "deux_machines": self.qnap is not None,
                "injoignables": [v for k, v in sorted(self.injoignables.items()) if self.qnap is not None]}
