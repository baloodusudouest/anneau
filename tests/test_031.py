"""0.31.0 : version installée et publiée d'un firmware, et ses changements (GET /api/firmwares)."""
from __future__ import annotations

from tests.test_029 import NEUF, VIEUX, client  # noqa: F401
from tests.test_majs import monde  # noqa: F401

DEPOT = "exemple-org/cadre"


def lire(c):
    r = c.get("/api/firmwares")
    assert r.status_code == 200, r.text
    return r.json()["firmwares"][0]


def test_a_jour(client):  # noqa: F811
    f = lire(client)
    assert (f["version"], f["publiee"], f["a_jour"], f["nouveaux"]) == ("0.6.2", "0.6.2", True, 0)
    assert f["changements"][0]["titre"] == "Dernière modification" and f["changements"][0]["installe"] is True
    assert f["lien"] == f"https://github.com/{DEPOT}/commits/main/firmware"


def test_en_retard(client, monde):  # noqa: F811
    monde[1].firmwares[DEPOT] = (NEUF, "2027-01-12T10:00:00Z", "0.7.0")
    monde[1].anciens[DEPOT] = [("c" * 40, "2027-01-02T10:00:00Z", "<b>titre</b>"), (VIEUX, "2026-07-10T10:00:00Z", "Installée")]
    f = lire(client)
    assert (f["publiee"], f["a_jour"], f["nouveaux"], f["plus"]) == ("0.7.0", False, 2, False)
    assert [(c["nouveau"], c["installe"]) for c in f["changements"]] == [(True, False), (True, False), (False, True)]
    assert f["changements"][1]["lien"] == f"https://github.com/{DEPOT}/commit/" + "c" * 40


def test_commit_installe_trop_vieux(client, monde):  # noqa: F811
    monde[1].firmwares[DEPOT] = (NEUF, "2027-01-12T10:00:00Z", "0.7.0")
    f = lire(client)
    assert f["plus"] is True and f["nouveaux"] == 1 and f["a_jour"] is False


def test_github_lu_une_fois_par_heure(client, monde):  # noqa: F811
    lire(client)
    n = len(monde[1].appels)
    lire(client)
    assert len(monde[1].appels) == n


def test_github_muet(client, monde):  # noqa: F811
    monde[1].injoignables.add("api.github.com")
    f = lire(client)
    assert "GitHub injoignable" in f["erreur"] and f["a_jour"] is None and f["version"] == "0.6.2"


def test_session_exigee(client):  # noqa: F811
    client.cookies.clear()
    assert client.get("/api/firmwares").status_code == 401
