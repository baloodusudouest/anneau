"""0.30.0 : les batteries à recharger envoyées par Home Assistant (cadres PicPak)."""
from __future__ import annotations

from tests.test_api import ENVOI, monde, veille  # noqa: F401


def b(nom, p, faible=True, groupe="Cadres photo"):
    return {"nom": nom, "groupe": groupe, "pourcentage": p, "faible": faible}


def lignes(v):
    return [x for x in v.etat()["a_faire"] if x["sorte"] == "batterie"]


def test_une_ligne_par_groupe_la_plus_vide_d_abord(veille):  # noqa: F811
    r = veille.recevoir({"batteries": [b("Entrée", 9), b("Porte", 0), b("Salon", 80, False), b("Clavier", 5, groupe="Bureau")]})
    assert r["pannes"] == 0 and r["ouvertes"] == [] and veille.pannes == {}
    assert lignes(veille) == [
        {"cle": "batterie:bureau", "sorte": "batterie", "famille": "", "phrase": "Bureau à recharger : Clavier (5 %)"},
        {"cle": "batterie:cadres-photo", "sorte": "batterie", "famille": "", "phrase": "Cadres photo à recharger : Porte (0 %), Entrée (9 %)"}]


def test_rechargee_la_ligne_part(veille):  # noqa: F811
    veille.recevoir({"batteries": [b("Porte", 3)]})
    assert lignes(veille)
    veille.recevoir({"batteries": [b("Porte", 95, False)]})
    assert lignes(veille) == []


def test_ancien_package_et_valeurs_illisibles(veille):  # noqa: F811
    veille.recevoir(ENVOI)
    assert lignes(veille) == []
    for brut in (None, "x", {"nom": "x"}, ["x", None, b("A", None), b("B", "unavailable"), b("C", float("nan")), b("", 2), b("D", 4, "non")]):
        veille.recevoir({"batteries": brut})
        assert lignes(veille) == [], brut
