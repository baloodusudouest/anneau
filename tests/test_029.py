"""0.29.0 : firmware d'appareils flashés à la main (cadres PicPak), suivi sur GitHub."""
from __future__ import annotations

import pytest

from app import main, services
from tests import test_majs
from tests.test_majs import MDP, ORIGINE, _client, lignes, monde, verifier  # noqa: F401

VIEUX, NEUF = "a" * 40, "b" * 40
RUBRIQUE = """firmwares:
  - { nom: Cadres photo, depot: exemple-org/cadre, branche: main, dossier: firmware, version: 0.6.2, commit: "aaaaaaa" }
"""


@pytest.fixture()
def client(tmp_path, monde, monkeypatch):  # noqa: F811
    monkeypatch.setattr(test_majs, "FICHIER", test_majs.FICHIER + RUBRIQUE)
    monde[1].firmwares["exemple-org/cadre"] = (VIEUX, "2026-07-10T10:00:00Z", "0.6.2")
    with _client(tmp_path, monde) as c:
        c.post("/api/connexion", json={"mot_de_passe": MDP})
        yield c
    main.ETAT.clear()


def test_rubrique_verifiee():
    f = services.comprendre("""
familles: [{ nom: A }]
services: [{ nom: Un, famille: A, locale: "http://192.0.2.1:1" }]
firmwares:
  - { nom: Bon, depot: a/b, branche: main, dossier: firmware, version: 1.0.0, commit: "ABCDEF1" }
  - { nom: Bon, depot: a/b, branche: main, commit: "abcdef1" }
  - { nom: Remonte, depot: a/b, branche: main, dossier: "../x", commit: "abcdef1" }
  - { nom: Sans commit, depot: a/b, branche: main }
  - { nom: Dépôt, depot: "http://x", branche: main, commit: "abcdef1" }
  - rien
""")
    assert [x["nom"] for x in f.firmwares] == ["Bon"] and f.firmwares[0]["commit"] == "abcdef1"
    assert sum(e.startswith("firmwares :") for e in f.erreurs) == 5


def test_a_jour_rien_a_dire(client):
    verifier(client)
    assert "firmware:cadres-photo" not in lignes(client)


def test_nouvelle_version(client, monde):  # noqa: F811
    avant = verifier(client)["nombre"]
    monde[1].firmwares["exemple-org/cadre"] = (NEUF, "2027-01-12T10:00:00Z", "0.7.0")
    vue = verifier(client)
    x = lignes(client)["firmware:cadres-photo"]
    assert x["phrase"] == "firmware 0.6.2 → 0.7.0 (du 12/01/2027) : à flasher à la main"
    assert x["bouton"] is False and vue["nombre"] == avant + 1 and "mises à jour à faire" in vue["resultat"]


@pytest.mark.parametrize("version, attendu", [
    ("0.6.2", "firmware modifié le 12/01/2027, toujours numéroté 0.6.2 : à flasher à la main"),
    ("0.6.1", "firmware modifié le 12/01/2027 : à flasher à la main"),
    ("", "firmware modifié le 12/01/2027 : à flasher à la main"),
])
def test_modifie_sans_nouveau_numero(client, monde, version, attendu):  # noqa: F811
    monde[1].firmwares["exemple-org/cadre"] = (NEUF, "2027-01-12T10:00:00Z", version)
    verifier(client)
    assert lignes(client)["firmware:cadres-photo"]["phrase"] == attendu


def test_github_muet_garde_la_ligne_et_le_dit(client, monde):  # noqa: F811
    monde[1].firmwares["exemple-org/cadre"] = (NEUF, "2027-01-12T10:00:00Z", "0.7.0")
    verifier(client)
    monde[1].injoignables.add("api.github.com")
    vue = verifier(client)
    assert "firmware:cadres-photo" in lignes(client)
    assert any(n["nom"] == "Cadres photo" and "GitHub injoignable" in n["raison"] for n in vue["non_verifiees"])


def test_aucun_ordre_possible(client, monde):  # noqa: F811
    monde[1].firmwares["exemple-org/cadre"] = (NEUF, "2027-01-12T10:00:00Z", "0.7.0")
    verifier(client)
    r = client.post("/api/majs/firmware:cadres-photo/mettre-a-jour", json={"protege": True}, headers=ORIGINE)
    assert r.status_code == 404, r.text


def test_ligne_gardee_sur_le_disque(client, monde):  # noqa: F811
    monde[1].firmwares["exemple-org/cadre"] = (NEUF, "2027-01-12T10:00:00Z", "0.7.0")
    verifier(client)
    assert "firmware:cadres-photo" in main.ETAT["majs"]._lire()["firmwares"]
