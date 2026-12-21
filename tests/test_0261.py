"""0.26.1 : un conteneur protégé dans « N applis à mettre à jour ». La règle n'a pas changé (choix du propriétaire du
22/11/2026 : bouton avec double confirmation, jamais depuis la fiche d'une tuile) ; la phrase la dit sans se contredire,
et le serveur ne donne aucun ordre sans la confirmation."""
from __future__ import annotations

from app import conteneurs, main, majs
from tests.faux_portainer import attendre
from tests.faux_registre import empreinte
from tests.test_majs import ORIGINE, client, lignes, monde, tour, verifier          # noqa: F401 (fixtures)

NOM = "immich_demo_apprentissage"                      # inventé : tombe sous le motif « immich* »


def test_conteneur_protege_aucun_ordre_sans_confirmation(client, monde):          # noqa: F811
    p, reg = monde
    ref = "ghcr.io/exemple/apprentissage:latest"
    neuve = reg.publier("ghcr.io", "exemple/apprentissage", "latest", "apprentissage-neuve")
    ancienne = p.image(ref, "2026-11-20T05:00:00Z", derniere=False, empreinte=empreinte("apprentissage-ancienne"))
    p.image(ref, "2026-11-22T05:00:00Z", empreinte=neuve)
    p.ajouter(NOM, ancienne, ref)
    assert conteneurs.interdit(NOM)                                      # la fiche d'une tuile ne le touche jamais
    assert conteneurs.verifier_nom(NOM)[0] == ""
    verifier(client)
    x = lignes(client)[NOM]
    assert x["bouton"] and x["protege"] == majs.PROTEGES
    assert "jamais" not in x["protege"] and "deux confirmations" in x["protege"]
    for corps in ({}, {"protege": False}, {"protege": "oui"}, {"protege": 1}):
        r = client.post(f"/api/majs/{NOM}/mettre-a-jour", headers=ORIGINE, json=corps)
        assert r.status_code == 409 and "Double confirmation" in r.json()["detail"], corps
    tour(client)
    assert p.conteneurs[NOM]["Image"] == ancienne and NOM not in main.ETAT["majs"].ordres      # rien n'est parti
    r = client.post(f"/api/majs/{NOM}/mettre-a-jour", headers=ORIGINE, json={"protege": True})
    assert r.status_code == 202, r.text
    assert attendre(lambda: p.conteneurs[NOM]["Image"] != ancienne)
