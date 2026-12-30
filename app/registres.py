"""0.18 : l'empreinte publiée d'une image, lue dans son registre (ghcr.io, Docker Hub, lscr.io…), et la dernière version
publiée d'un dépôt GitHub (versions figées dans la stack).

Lecture seule : une demande HEAD du manifeste (« /v2/<dépôt>/manifests/<étiquette> »), avec le jeton anonyme que le
registre donne lui-même (en-tête WWW-Authenticate: Bearer realm=…,service=…,scope=…). Rien n'est téléchargé : chez
Docker Hub, une demande HEAD ne compte pas dans la limite des téléchargements anonymes.
0.18.2 : une image privée (Dîme, sur ghcr.io) se lit avec un identifiant du registre (ANNEAU_GHCR_JETON, jeton GitHub
« read:packages ») : il n'est envoyé qu'au service de jetons de CE registre, jamais montré ni écrit.

Une image est à jour quand l'empreinte du registre figure parmi les RepoDigests de l'image locale (Docker garde
l'empreinte de l'index multi-architecture quand l'image a été tirée par son étiquette : c'est elle que le registre rend).
"""
from __future__ import annotations

import base64
import re
import time
from urllib.parse import urlparse

import httpx

DOCKER_HUB = "registry-1.docker.io"
ALIAS_HUB = {"docker.io", "index.docker.io", "registry.hub.docker.com", DOCKER_HUB}
ACCEPTE = ", ".join([
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
])
DELAI = 15.0
GITHUB = "https://api.github.com"
HISTORIQUE = 30                    # 0.31.0 : modifications d'un firmware montrées au plus
DUREE_VERSIONS_S = 3600            # 0.26.0 : une version publiée est gardée une heure (l'API GitHub sans jeton : 60 demandes par heure)
DEPOT_GITHUB = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}/[A-Za-z0-9._-]{1,100}$")
# une étiquette « figée » : un numéro de version complet (v2.3.1, 1.19.0, 1.2.3-alpine). 0.18.1 : une étiquette
# incomplète (« 3 », « 16-alpine », « 11.8-noble ») suit les versions (l'éditeur la déplace à chaque publication) :
# elle n'est pas figée, l'empreinte du registre la compare comme une étiquette latest.
FIGEE = re.compile(r"^v?\d+\.\d+\.\d+([-+_.][0-9A-Za-z.+_-]+)?$")
VERSION = re.compile(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?")


class ErreurRegistre(Exception):
    pass


def decouper(ref: str) -> tuple[str, str, str]:
    """« ghcr.io/a/b:1 » → (ghcr.io, a/b, 1) ; « postgres » → (registry-1.docker.io, library/postgres, latest).
    Une image épinglée par empreinte (« …@sha256: ») n'a pas d'étiquette à comparer : ErreurRegistre."""
    r = (ref or "").strip()
    if not r or "@" in r or r.startswith("sha256:"):
        raise ErreurRegistre("image épinglée par empreinte ou inconnue")
    morceaux = r.split("/")
    if len(morceaux) > 1 and ("." in morceaux[0] or ":" in morceaux[0] or morceaux[0] == "localhost"):
        hote, reste = morceaux[0].lower(), "/".join(morceaux[1:])
    else:
        hote, reste = DOCKER_HUB, r
    if hote in ALIAS_HUB:
        hote = DOCKER_HUB
    depot, _, etiquette = reste.partition(":")
    if hote == DOCKER_HUB and "/" not in depot:
        depot = "library/" + depot
    if not re.fullmatch(r"[a-z0-9]+(?:[._/-][a-z0-9]+)*", depot):
        raise ErreurRegistre(f"nom d'image inattendu (« {depot} »)")
    return hote, depot, etiquette or "latest"


def etiquette(ref: str) -> str:
    try:
        return decouper(ref)[2]
    except ErreurRegistre:
        return ""


def est_figee(ref: str) -> bool:
    """L'étiquette est un numéro de version complet : Watchtower ne fera jamais passer à la version suivante."""
    return bool(FIGEE.match(etiquette(ref)))


def cle_version(v: str | None) -> tuple[int, int, int] | None:
    m = VERSION.search(v or "")
    if not m:
        return None
    return tuple(int(x or 0) for x in m.groups())      # type: ignore[return-value]


def _defi(entete: str) -> dict[str, str]:
    """« Bearer realm="https://…/token",service="…",scope="…" » → ses champs."""
    if not entete.lower().startswith("bearer "):
        return {}
    return {k.lower(): v for k, v in re.findall(r'(\w+)="([^"]*)"', entete[7:])}


class Registres:
    """`transport` : faux registres dans les tests. Les jetons anonymes sont gardés le temps d'une vérification."""

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None, delai: float = DELAI,
                 identifiants: dict[str, tuple[str, str]] | None = None):
        self._transport = transport
        self.delai = delai
        self._jetons: dict[tuple[str, str, str], str] = {}
        self._versions: dict[str, tuple[float, str]] = {}
        self._historiques: dict[tuple[str, str, str], tuple[float, dict]] = {}   # 0.31.0
        # 0.18.2 : { "ghcr.io": (utilisateur, jeton) } — seulement pour les registres qui en ont besoin
        self._identifiants = {h.lower(): v for h, v in (identifiants or {}).items() if v and v[1]}

    def __repr__(self) -> str:                           # jamais un secret dans une trace
        return f"Registres(identifiants={sorted(self._identifiants)})"

    def oublier(self) -> None:
        self._jetons.clear()

    async def _jeton(self, c: httpx.AsyncClient, defi: dict[str, str], hote: str = "") -> str:
        cle_ = (defi.get("realm", ""), defi.get("service", ""), defi.get("scope", ""))
        if cle_ in self._jetons:
            return self._jetons[cle_]
        if not cle_[0].startswith(("https://", "http://")):
            raise ErreurRegistre("le registre demande une connexion inattendue")
        params = {k: v for k, v in (("service", cle_[1]), ("scope", cle_[2])) if v}
        # L'identifiant n'est donné qu'au service de jetons du registre auquel il appartient (même hôte)
        ident = self._identifiants.get((urlparse(cle_[0]).hostname or "").lower())
        if ident and (urlparse(cle_[0]).hostname or "").lower() == hote.lower():
            brut = base64.b64encode(f"{ident[0]}:{ident[1]}".encode()).decode()
            r = await c.get(cle_[0], params=params, headers={"Authorization": f"Basic {brut}"})
            if r.status_code in (401, 403):
                raise ErreurRegistre(f"{hote} refuse le jeton (ANNEAU_GHCR_JETON expiré ou sans « read:packages » ?)")
        else:
            r = await c.get(cle_[0], params=params)
        if r.status_code != 200:
            conseil = " : poser ANNEAU_GHCR_JETON (jeton GitHub read:packages)" if hote == "ghcr.io" else " : image privée ?"
            raise ErreurRegistre(f"le registre refuse un accès anonyme ({r.status_code}){conseil}")
        try:
            d = r.json()
        except ValueError as exc:
            raise ErreurRegistre("jeton du registre illisible") from exc
        jeton = str(d.get("token") or d.get("access_token") or "")
        if not jeton:
            raise ErreurRegistre("le registre n'a pas donné de jeton")
        self._jetons[cle_] = jeton
        return jeton

    async def empreinte(self, ref: str) -> str:
        """L'empreinte (sha256:…) que le registre donne aujourd'hui pour cette étiquette."""
        hote, depot, etiq = decouper(ref)
        url = f"https://{hote}/v2/{depot}/manifests/{etiq}"
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=self.delai, follow_redirects=True,
                                         headers={"User-Agent": "anneau", "Accept": ACCEPTE}) as c:
                r = await c.head(url)
                for _ in range(2):                       # un registre qui redirige (lscr.io → ghcr.io) en redemande un
                    if r.status_code != 401:
                        break
                    jeton = await self._jeton(c, _defi(r.headers.get("www-authenticate", "")), r.url.host or hote)
                    r = await c.head(str(r.url), headers={"Authorization": f"Bearer {jeton}"})
                if r.status_code == 200 and not r.headers.get("docker-content-digest"):
                    auth = r.request.headers.get("authorization")
                    r = await c.get(str(r.url), headers={"Authorization": auth} if auth else None)
        except httpx.TimeoutException as exc:
            raise ErreurRegistre(f"{hote} ne répond pas à temps") from exc
        except httpx.HTTPError as exc:
            raise ErreurRegistre(f"{hote} injoignable ({exc.__class__.__name__})") from exc
        if r.status_code == 404:
            raise ErreurRegistre(f"étiquette « {etiq} » introuvable dans {hote}")
        if r.status_code == 429:
            raise ErreurRegistre(f"{hote} limite les demandes (429) : réessayer plus tard")
        if r.status_code != 200:
            raise ErreurRegistre(f"{hote} a répondu {r.status_code}")
        d = r.headers.get("docker-content-digest", "")
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", d):
            raise ErreurRegistre(f"{hote} ne donne pas l'empreinte de l'image")
        return d

    async def derniere_version(self, depot: str) -> str:
        """Étiquette de la dernière publication d'un dépôt GitHub (« immich-app/immich » → « v2.4.0 »), sans jeton."""
        if not DEPOT_GITHUB.match(depot or ""):
            raise ErreurRegistre(f"dépôt GitHub « {depot} » invalide")
        gardee = self._versions.get(depot)               # 0.26.0 : l'API GitHub sans jeton limite à 60 demandes par heure
        if gardee and time.time() - gardee[0] < DUREE_VERSIONS_S:
            return gardee[1]
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=self.delai,
                                         headers={"User-Agent": "anneau", "Accept": "application/vnd.github+json"}) as c:
                r = await c.get(f"{GITHUB}/repos/{depot}/releases/latest")
        except httpx.HTTPError as exc:
            raise ErreurRegistre(f"GitHub injoignable ({exc.__class__.__name__})") from exc
        if r.status_code == 404:
            raise ErreurRegistre(f"aucune publication dans {depot}")
        if r.status_code in (403, 429):
            raise ErreurRegistre("GitHub limite les demandes : réessayer plus tard")
        if r.status_code != 200:
            raise ErreurRegistre(f"GitHub a répondu {r.status_code}")
        try:
            v = str(r.json().get("tag_name") or "")
        except (ValueError, AttributeError) as exc:
            raise ErreurRegistre("réponse de GitHub illisible") from exc
        if not v:
            raise ErreurRegistre(f"publication sans étiquette dans {depot}")
        self._versions[depot] = (time.time(), v)
        return v

    async def dernier_firmware(self, depot: str, branche: str, dossier: str) -> dict:
        """0.29.0 : la dernière modification d'un dossier sur une branche : {commit, date}. Pour un firmware dont l'auteur
        ne publie ni version ni étiquette (open-picpak)."""
        if not DEPOT_GITHUB.match(depot or ""):
            raise ErreurRegistre(f"dépôt GitHub « {depot} » invalide")
        r = await self._github(f"/repos/{depot}/commits", {"sha": branche, "per_page": "1",
                                                          **({"path": dossier} if dossier else {})})
        try:
            c = r.json()[0]
            commit, date = str(c["sha"]).lower(), str(c["commit"]["committer"]["date"])
        except (ValueError, LookupError, TypeError) as exc:
            raise ErreurRegistre(f"aucune modification lisible dans {depot} ({branche}, {dossier or 'racine'})") from exc
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ErreurRegistre("réponse de GitHub illisible")
        return {"commit": commit, "date": date}

    async def historique_firmware(self, depot: str, branche: str, dossier: str) -> dict:
        """0.31.0 : les dernières modifications d'un dossier (30 au plus) et le numéro publié, gardés une heure :
        {version, changements: [{commit, date, titre}], lu_t}. Le titre est la première ligne du message (texte d'autrui :
        l'écran le montre comme du texte)."""
        cle_ = (depot, branche, dossier)
        garde = self._historiques.get(cle_)
        if garde and time.time() - garde[0] < DUREE_VERSIONS_S:
            return garde[1]
        if not DEPOT_GITHUB.match(depot or ""):
            raise ErreurRegistre(f"dépôt GitHub « {depot} » invalide")
        r = await self._github(f"/repos/{depot}/commits", {"sha": branche, "per_page": str(HISTORIQUE),
                                                          **({"path": dossier} if dossier else {})})
        try:
            changements = [{"commit": str(c["sha"]).lower(), "date": str(c["commit"]["committer"]["date"]),
                            "titre": (str(c["commit"]["message"]).strip().splitlines() or [""])[0][:200]} for c in r.json()]
        except (ValueError, LookupError, TypeError) as exc:
            raise ErreurRegistre("réponse de GitHub illisible") from exc
        changements = [c for c in changements if re.fullmatch(r"[0-9a-f]{40}", c["commit"])]
        if not changements:
            raise ErreurRegistre(f"aucune modification lisible dans {depot} ({branche}, {dossier or 'racine'})")
        rendu = {"version": await self.version_firmware(depot, changements[0]["commit"], dossier),
                 "changements": changements, "lu_t": time.time()}
        self._historiques[cle_] = (time.time(), rendu)
        return rendu

    async def version_firmware(self, depot: str, commit: str, dossier: str) -> str:
        """Le numéro écrit dans <dossier>/version.txt à ce commit ; vide s'il n'y en a pas (ce n'est pas une erreur)."""
        chemin = f"{dossier}/version.txt" if dossier else "version.txt"
        try:
            r = await self._github(f"/repos/{depot}/contents/{chemin}", {"ref": commit}, "application/vnd.github.raw+json")
        except ErreurRegistre:
            return ""
        v = r.text.strip()
        return v if re.fullmatch(r"v?\d+(\.\d+){1,3}[0-9A-Za-z.+-]{0,20}", v) else ""

    async def _github(self, chemin: str, params: dict, accepte: str = "application/vnd.github+json") -> httpx.Response:
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=self.delai, follow_redirects=True,
                                         headers={"User-Agent": "anneau", "Accept": accepte}) as c:
                r = await c.get(GITHUB + chemin, params=params)
        except httpx.HTTPError as exc:
            raise ErreurRegistre(f"GitHub injoignable ({exc.__class__.__name__})") from exc
        if r.status_code in (403, 429):
            raise ErreurRegistre("GitHub limite les demandes : réessayer plus tard")
        if r.status_code != 200:
            raise ErreurRegistre(f"GitHub a répondu {r.status_code}")
        return r
