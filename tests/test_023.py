"""0.23 : « À traiter » des applis maison réunis sur un écran de l'Anneau (contrat 4, socle 0.12.0). Aucun réseau."""
import asyncio

import pytest

from app import atraiter, main, services
from tests.test_api import MDP, client, connecter, monde, veille  # noqa: F401 — fixtures
from tests.test_fiches import CLE, FICHIER


@pytest.fixture()
def appel(client, tmp_path, monkeypatch):  # noqa: F811
    (tmp_path / "services.yaml").write_text(FICHIER, encoding="utf-8")
    main.ETAT["veille"].fichier = services.lire(tmp_path / "services.yaml")
    main.ETAT["veille"].sante.update({"carnet": {"version_socle": "0.12.0"}, "douze-points": {"version_socle": "0.12.0"}})
    main.ETAT.pop("collecte_a_traiter", None)
    monkeypatch.setenv("ANNEAU_CLE", CLE)
    vus = []

    async def faux(methode, url, cle):
        vus.append((methode, url, cle))
        if "douze" in url:
            return 404, {"detail": "Not Found"}               # pas d'écran « À traiter » : n'apparaît pas
        return 200, {"contrat": 1, "lien": "#/traiter", "le": "x",
                     "tuiles": [{"id": "doublons", "nom": "Doublons", "nombre": 3},
                                {"id": "zero", "nom": "Rien", "nombre": 0},
                                {"id": "Mauvais id", "nom": "x", "nombre": 1},
                                {"id": "adr", "nom": "Voir http://192.0.2.9:8000", "nombre": 1}]}

    main.ETAT["lire_fiches"] = faux
    connecter(client)
    return vus


def test_ecran_reunit_les_tuiles(client, appel):  # noqa: F811
    r = client.get("/api/a-traiter").json()
    assert [a["cle"] for a in r["applis"]] == ["carnet"]
    t = r["applis"][0]["tuiles"]
    assert [x["id"] for x in t] == ["doublons", "adr"] and t[0]["lien"] == "#/traiter?tuile=doublons"
    assert "192.0.2.9" not in t[1]["nom"] and r["total"] == 4 and r["defauts"] == [] and "anneau" in r
    assert ("GET", "http://carnet:8085/api/maison/a-traiter", CLE) in appel
    assert not any("anneau:8094" in u for _, u, _ in appel)          # l'Anneau ne se lit pas lui-même
    assert CLE not in client.get("/api/a-traiter").text
    assert client.get("/api/etat").json()["a_traiter_applis"] == 4


def test_relu_au_plus_une_fois_par_minute(client, appel):  # noqa: F811
    client.get("/api/a-traiter")
    n = len(appel)
    client.get("/api/a-traiter")
    assert len(appel) == n
    client.get("/api/a-traiter?frais=1")
    assert len(appel) > n


def test_refus_et_injoignable_dits(client, appel):  # noqa: F811
    async def faux(methode, url, cle):
        if "carnet" in url:
            return 401, None
        raise OSError("réseau")
    main.ETAT["lire_fiches"] = faux
    r = client.get("/api/a-traiter?frais=1").json()
    etats = {d["cle"]: d["etat"] for d in r["defauts"]}
    assert etats == {"carnet": "refus", "douze-points": "injoignable"} and r["applis"] == []


def test_sans_cle_porte_fermee(client, appel, monkeypatch):  # noqa: F811
    monkeypatch.setenv("ANNEAU_CLE", "")
    r = client.get("/api/a-traiter?frais=1").json()
    assert r["ferme"] is True and r["applis"] == [] and not appel


def test_session_obligatoire(client, appel):  # noqa: F811
    client.post("/api/deconnexion")
    assert client.get("/api/a-traiter").status_code == 401


def test_appli_eteinte_pas_lue():
    vus = []

    async def faux(methode, url, cle):
        vus.append(url)
        return 200, {"tuiles": [{"id": "a", "nom": "A", "nombre": 1}]}
    c = atraiter.Collecte()
    asyncio.run(c.lire({"carnet": ("carnet", "http://carnet"), "gazette": ("Gazette", "http://gazette")}, "cle",
                       eteints={"gazette"}, lire=faux))
    assert vus == ["http://carnet/api/maison/a-traiter"] and c.vue("cle")["total"] == 1


def test_lien_de_l_appli_refait_jamais_repris():
    t = atraiter._tuiles({"lien": "javascript:alert(1)", "tuiles": [{"id": "a", "nom": "A", "nombre": 2}]})
    assert t[0]["lien"] == "#/a-traiter?tuile=a"


def test_appli_d_avant_le_socle_0_12_pas_lue(client, appel):  # noqa: F811
    """0.23.1 : une appli sans le contrat 4 (socle < 0.12.0, ou /health sans version_socle) n'est pas lue : sa garde
    répondait 401 et l'Anneau disait « ANNEAU_CLE n'est pas la même »."""
    main.ETAT["veille"].sante["douze-points"] = {"version_socle": "0.11.1"}
    main.ETAT["veille"].sante.pop("carnet")
    client.get("/api/a-traiter?frais=1")
    assert appel == []
    assert atraiter.a_le_contrat("0.12.0") and atraiter.a_le_contrat("0.13.2") and not atraiter.a_le_contrat("0.9.0")
    assert not atraiter.a_le_contrat(None) and not atraiter.a_le_contrat("x")
