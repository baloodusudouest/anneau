"""0.25.0 : lot 0 de la charte commune 0.17.0.
- Fiches « Connexion » : l'Anneau lit l'ancienne forme du contrat 3 et la nouvelle (socle 0.17.1 : source importée,
  réglages du lien par leur nom seulement).
- Sauvegardes : 7 derniers jours (seulement les applis qui ont changé, ou dont la dernière copie va sortir des 7 jours)
  plus une copie complète du mois, du trimestre et de l'année (10 au plus), faite au premier passage réussi de la période."""
import asyncio
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app import fiches, sauvegardes

TZ = timezone(timedelta(hours=1))

# ---------------------------------------------------------------- contrat 3, ancienne et nouvelle forme

ANCIENNE = {"id": "immich", "nom": "Immich", "genre": "exterieur", "cible": None, "etat": "repond", "lit": "Les photos.",
            "ecrit": "Rien.", "reglage": None, "detail": None, "verifie_le": None, "derniere_ecriture": None,
            "gestes": [], "guide": None}
SOURCE = {"id": "banque", "nom": "Banque d'inspiration", "genre": "source", "cible": None, "etat": "importe",
          "lit": "Le fichier importé.", "ecrit": "Rien.", "reglage": None, "detail": None, "verifie_le": None,
          "derniere_ecriture": None, "gestes": [], "guide": None, "contenu": "412 articles, 2019-2025",
          "importe_le": "2026-12-20T10:00:00+01:00", "reglages": []}
LIEN = {**ANCIENNE, "id": "immich2", "contenu": None, "importe_le": None,
        "reglages": [{"cle": "album_scans", "nom": "Album des scans", "valeur": "Vacances 1987"},
                     {"cle": "Pas Bon!", "nom": "x"}, {"cle": "tag", "nom": "  "}]}


def _lire(corps):
    async def lire(methode, url, cle):
        return 200, corps
    return lire


def test_ancienne_forme_du_contrat_3_toujours_lue():
    r = asyncio.run(fiches.services("carnet", "http://carnet:8085", "cle", _lire({"contrat": 3, "services": [ANCIENNE]})))
    (f,) = r["services"]
    assert r["etat"] == "ok" and f["etat"] == "repond" and f["contenu"] is None and f["importe_le"] is None
    assert f["reglages"] == []


def test_source_importee_et_reglages_du_lien_par_leur_nom():
    r = asyncio.run(fiches.services("gazette", "http://gazette:8089", "cle",
                                    _lire({"contrat": 3, "services": [SOURCE, LIEN]})))
    s, l = r["services"]
    assert s["etat"] == "importe" and s["contenu"] == "412 articles, 2019-2025" and s["importe_le"].startswith("2026-12-20")
    assert l["reglages"] == [{"cle": "album_scans", "nom": "Album des scans"}]     # jamais la valeur
    assert "Vacances" not in json.dumps(r)


def test_etats_croises_ramenes_a_la_bonne_forme():
    faux_source = {**SOURCE, "etat": "repond", "importe_le": None}
    faux_service = {**ANCIENNE, "etat": "importe", "contenu": "intrus"}
    r = asyncio.run(fiches.services("x", "http://x:1", "cle", _lire({"contrat": 3, "services": [faux_source, faux_service]})))
    a, b = r["services"]
    assert a["etat"] == "vide" and b["etat"] == "relie" and b["contenu"] is None


# ---------------------------------------------------------------- rotation des sauvegardes

class Fichier:
    def __init__(self, noms):
        self.services = [type("S", (), {"nom": n, "sonde": f"http://{n}:80/health", "sauvegarde": True})() for n in noms]


def _collecte(tmp: Path, jour: datetime, reglages: dict[str, dict]):
    """Une collecte automatique où chaque appli rend ses réglages du moment."""
    async def lire(url, jeton):
        nom = url.split("//")[1].split(":")[0]
        return 200, {"contrat": 1, "appli": nom, "version": "1.0.0", "le": jour.isoformat(), "reglages": reglages[nom]}
    propre = {"contrat": 1, "appli": "anneau", "version": "0.25.0", "le": jour.isoformat(), "reglages": {"h": "03:30"}}
    return asyncio.run(sauvegardes.collecter(tmp, Fichier(list(reglages)), propre, jeton="j", lire=lire,
                                             maintenant=jour, automatique=True))


def _fichiers(tmp: Path) -> list[str]:
    return sorted(f.stem for f in (tmp / "sauvegardes").glob("*.json") if f.stem != "etat")


def test_premier_passage_du_mois_complet_puis_seulement_ce_qui_change(tmp_path):
    regl = {"carnet": {"seuil": 1}, "gazette": {"titre": "a"}}
    _collecte(tmp_path, datetime(2026, 12, 20, 3, 30, tzinfo=TZ), regl)
    premier = sauvegardes.fichier_du_jour(tmp_path, "2026-12-20")
    assert sorted(premier["applis"]) == ["anneau", "carnet", "gazette"]
    assert premier["complete"] == ["mois", "trimestre", "annee"]     # premier passage sous la 0.25.0 : les trois
    regl["carnet"] = {"seuil": 2}
    _collecte(tmp_path, datetime(2026, 12, 21, 3, 30, tzinfo=TZ), regl)
    second = sauvegardes.fichier_du_jour(tmp_path, "2026-12-21")
    assert sorted(second["applis"]) == ["carnet"] and "complete" not in second
    assert second["inchangees"] == ["anneau", "gazette"]
    # Restaurer : la plus récente qui contient l'appli
    assert sauvegardes.dates_de(tmp_path, "gazette") == ["2026-12-20"]
    assert sauvegardes.dates_de(tmp_path, "carnet") == ["2026-12-21", "2026-12-20"]


def test_janvier_une_seule_copie_pour_mois_trimestre_annee(tmp_path):
    regl = {"carnet": {"seuil": 1}}
    _collecte(tmp_path, datetime(2026, 12, 31, 3, 30, tzinfo=TZ), regl)
    _collecte(tmp_path, datetime(2027, 1, 1, 3, 30, tzinfo=TZ), regl)
    assert sauvegardes.fichier_du_jour(tmp_path, "2027-01-01")["complete"] == ["mois", "trimestre", "annee"]
    _collecte(tmp_path, datetime(2027, 1, 2, 3, 30, tzinfo=TZ), regl)
    assert "complete" not in sauvegardes.fichier_du_jour(tmp_path, "2027-01-02")


def test_collecte_ratee_ne_compte_pas_comme_premier_passage(tmp_path, monkeypatch):
    regl = {"carnet": {"seuil": 1}}
    jour = datetime(2027, 2, 1, 3, 30, tzinfo=TZ)

    def refuse(*a, **k):
        raise OSError("disque plein")
    vrai = sauvegardes._ecrire_atomique
    monkeypatch.setattr(sauvegardes, "_ecrire_atomique", lambda chemin, contenu: refuse() if chemin.name != "etat.json" else vrai(chemin, contenu))
    _collecte(tmp_path, jour, regl)
    monkeypatch.setattr(sauvegardes, "_ecrire_atomique", vrai)
    _collecte(tmp_path, jour + timedelta(days=1), regl)
    assert sauvegardes.fichier_du_jour(tmp_path, "2027-02-02")["complete"] == ["mois", "trimestre", "annee"]
    _collecte(tmp_path, datetime(2027, 3, 1, 3, 30, tzinfo=TZ), regl)
    assert sauvegardes.fichier_du_jour(tmp_path, "2027-03-01")["complete"] == ["mois"]


def test_jamais_plus_de_dix_et_chaque_appli_garde_une_copie_recente(tmp_path):
    regl = {"carnet": {"seuil": 1}, "gazette": {"titre": "a"}}
    debut = datetime(2026, 9, 25, 3, 30, tzinfo=TZ)
    for n in range(120):                                       # quatre mois, deux trimestres, un passage d'année
        jour = debut + timedelta(days=n)
        if n % 3 == 0:
            regl["carnet"] = {"seuil": n}                     # carnet change tous les trois jours, gazette jamais
        _collecte(tmp_path, jour, regl)
        noms = [x for x in _fichiers(tmp_path) if sauvegardes.date_valide(x)]
        assert len(noms) <= 10, noms
        # gazette, qui ne change jamais, a toujours une copie dans les 7 derniers jours
        recentes = sorted(noms)[-7:]
        assert any("gazette" in (sauvegardes.fichier_du_jour(tmp_path, x)["applis"]) for x in recentes)
    gardees = [sauvegardes.fichier_du_jour(tmp_path, x) for x in _fichiers(tmp_path) if sauvegardes.date_valide(x)]
    sortes = {k for g in gardees for k in g.get("complete", [])}
    assert sortes == {"mois", "trimestre", "annee"}
    # la valeur actuelle de carnet est restaurable
    derniere = sauvegardes.dates_de(tmp_path, "carnet")[0]
    assert sauvegardes.reglages_de(tmp_path, "carnet", derniere)["reglages"] == regl["carnet"]


def test_les_sauvegardes_a_la_demande_restent_completes_et_a_part(tmp_path):
    async def lire(url, jeton):
        return 200, {"contrat": 1, "appli": "carnet", "version": "1", "le": "", "reglages": {"seuil": 1}}
    t = datetime(2026, 12, 20, 15, 0, tzinfo=TZ)
    for i in range(7):
        asyncio.run(sauvegardes.collecter(tmp_path, Fichier(["carnet"]), {}, jeton="j", lire=lire,
                                          maintenant=t + timedelta(minutes=i)))
    manuelles = [x for x in _fichiers(tmp_path) if x.endswith("manuelle")]
    assert len(manuelles) == sauvegardes.GARDES_MANUELLES
    assert all("carnet" in sauvegardes.fichier_du_jour(tmp_path, x)["applis"] for x in manuelles)


def test_appli_eteinte_longtemps_garde_sa_derniere_copie(tmp_path):
    """Une appli en veille n'est plus demandée : sa dernière copie est reportée, elle ne disparaît jamais."""
    regl = {"carnet": {"seuil": 1}, "gazette": {"titre": "a"}}
    debut = datetime(2026, 12, 10, 3, 30, tzinfo=TZ)
    _collecte(tmp_path, debut, regl)

    async def lire(url, jeton):
        return 200, {"contrat": 1, "appli": "carnet", "version": "1", "le": "", "reglages": regl["carnet"]}
    for n in range(1, 100):                                    # gazette éteinte plus de trois mois
        asyncio.run(sauvegardes.collecter(tmp_path, Fichier(["carnet", "gazette"]), {}, jeton="j", lire=lire,
                                          maintenant=debut + timedelta(days=n), automatique=True,
                                          eteintes={"gazette"}))
    dates = sauvegardes.dates_de(tmp_path, "gazette")
    assert dates and sauvegardes.reglages_de(tmp_path, "gazette", dates[0])["reglages"] == {"titre": "a"}
    assert len([x for x in _fichiers(tmp_path) if sauvegardes.date_valide(x)]) <= 10


def test_report_depuis_une_sauvegarde_d_avant_la_025(tmp_path):
    d = tmp_path / "sauvegardes"
    d.mkdir()
    (d / "2026-12-19.json").write_text(json.dumps({"contrat": 1, "le": "", "ratees": {}, "applis": {
        "douze-points": {"contrat": 1, "appli": "douze-points", "version": "1.32.0", "reglages": {"x": 1}}}}))

    async def lire(url, jeton):
        return 200, {"contrat": 1, "appli": "carnet", "version": "1", "le": "", "reglages": {}}
    asyncio.run(sauvegardes.collecter(tmp_path, Fichier(["carnet", "Douze points"]), {}, jeton="j", lire=lire,
                                      maintenant=datetime(2026, 12, 20, 3, 30, tzinfo=TZ), automatique=True,
                                      eteintes={"Douze points"}))
    jour = sauvegardes.fichier_du_jour(tmp_path, "2026-12-20")
    assert jour["reportees"] == ["douze-points"] and jour["applis"]["douze-points"]["reglages"] == {"x": 1}
    assert jour["tuiles"]["Douze points"] == "douze-points"
