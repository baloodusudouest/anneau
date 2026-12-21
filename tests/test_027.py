"""0.27.0 : des conteneurs qui vont ensemble (Immich : serveur puis apprentissage) se mettent à jour d'un seul geste.
Faux Portainer, faux Watchtower, faux registres : tout est inventé."""
from __future__ import annotations

import pytest

from app import conteneurs, main, services
from tests.faux_portainer import attendre
from tests.faux_registre import empreinte
from tests.test_majs import ORIGINE, _client, lignes, monde, tour, verifier          # noqa: F401 (fixtures)

SERVEUR, CALCUL = "immich_server", "immich_machine_learning"
IDENT = "groupe:immich"
MDP = "mot-de-passe-de-test"


def poser(p, reg, nom, en_retard=True):
    depot = f"exemple/{nom.replace('_', '-')}"
    ref = f"ghcr.io/{depot}:latest"
    neuve = reg.publier("ghcr.io", depot, "latest", f"{nom}-neuve" if en_retard else f"{nom}-ancienne")
    ancienne = p.image(ref, "2026-11-20T05:00:00Z", derniere=not en_retard, empreinte=empreinte(f"{nom}-ancienne"))
    if en_retard:
        p.image(ref, "2026-11-22T05:00:00Z", empreinte=neuve)
    p.ajouter(nom, ancienne, ref)
    return ancienne


def ouvrir(tmp_path, monde, serveur=True, calcul=True, **kw):              # noqa: F811
    p, reg = monde
    avant = (poser(p, reg, SERVEUR, serveur), poser(p, reg, CALCUL, calcul))
    c = _client(tmp_path, monde, **kw)
    wt = main.ETAT["transport_watchtower"].app
    return c, p, avant, wt


def entrer(c):
    c.post("/api/connexion", json={"mot_de_passe": MDP})
    verifier(c)


def lancer(c, ident=IDENT, corps=None):
    return c.post(f"/api/majs/{ident}/mettre-a-jour", headers=ORIGINE, json={"protege": True} if corps is None else corps)


def finir(c):
    """La ronde tourne jusqu'à la fin de l'ordre du groupe."""
    def un():
        tour(c)
        return main.ETAT["majs"].ordres[IDENT]["etat"] != "en_cours"
    assert attendre(un)
    return main.ETAT["majs"].ordres[IDENT]


def journal_commun(c):
    return [x["phrase"] for x in c.get("/api/journal").json()["lignes"] if "Immich" in x["phrase"] or "immich" in x["phrase"]]


@pytest.fixture()
def appels(monkeypatch):
    """Note les images demandées à Watchtower, dans l'ordre."""
    vus = []
    vrai = conteneurs.Watchtower.mettre_a_jour

    async def noter(self, image):
        vus.append(image)
        return await vrai(self, image)

    monkeypatch.setattr(conteneurs.Watchtower, "mettre_a_jour", noter)
    yield vus
    main.ETAT.clear()


@pytest.mark.parametrize("serveur,calcul", [(True, True), (True, False), (False, True)])
def test_une_seule_ligne_des_que_l_un_a_du_retard(tmp_path, monde, serveur, calcul):              # noqa: F811
    c, *_ = ouvrir(tmp_path, monde, serveur, calcul)
    with c:
        c.post("/api/connexion", json={"mot_de_passe": MDP})
        v = verifier(c)
        par = {x["id"]: x for x in v["lignes"]}
        assert SERVEUR not in par and CALCUL not in par
        g = par[IDENT]
        assert g["nom"] == "Immich" and g["membres"] == [SERVEUR, CALCUL] and g["bouton"]
        assert "deux confirmations" in g["protege"]
        assert [x["nom"] for x in v["lignes"]].count("Immich") == 1
        assert v["nombre"] == 8                                   # les 7 du monde de test, et Immich pour un
    main.ETAT.clear()


def test_aucun_des_deux_en_retard_aucune_ligne(tmp_path, monde):                                   # noqa: F811
    c, *_ = ouvrir(tmp_path, monde, False, False)
    with c:
        entrer(c)
        assert IDENT not in lignes(c) and lancer(c).status_code == 404
    main.ETAT.clear()


def test_double_confirmation_du_groupe(tmp_path, monde, appels):                                   # noqa: F811
    c, p, avant, _ = ouvrir(tmp_path, monde)
    with c:
        entrer(c)
        for corps in ({}, {"protege": False}, {"protege": "oui"}):
            r = lancer(c, corps=corps)
            assert r.status_code == 409 and "Double confirmation" in r.json()["detail"]
        assert appels == [] and IDENT not in main.ETAT["majs"].ordres


def test_le_serveur_puis_l_apprentissage_et_une_ligne_au_journal(tmp_path, monde, appels):         # noqa: F811
    c, p, avant, _ = ouvrir(tmp_path, monde)
    with c:
        entrer(c)
        r = lancer(c)
        assert r.status_code == 202, r.text
        assert lancer(c).status_code == 409                        # déjà en cours
        o = finir(c)
        assert o["etat"] == "fini" and o["phrase"] == "mis à jour."
        assert appels == ["ghcr.io/exemple/immich-server", "ghcr.io/exemple/immich-machine-learning"]
        assert p.conteneurs[SERVEUR]["Image"] != avant[0] and p.conteneurs[CALCUL]["Image"] != avant[1]
        x = lignes(c)[IDENT]
        assert x["ordre"]["etat"] == "fini" and not x["bouton"] and x["membres"] == [SERVEUR, CALCUL]
        assert c.get("/api/etat").json()["majs"]["nombre"] == 7
        ecrites = [l for l in c.get("/api/conteneurs/journal").json()["lignes"] if l["tuile"] == "Immich"
                   and not l["resultat"].startswith("refusé")]
        assert len(ecrites) == 1 and ecrites[0]["conteneur"] == f"{SERVEUR}, {CALCUL}"
        assert sorted(journal_commun(c)) == ["Mise à jour d'Immich : refusée", "Mise à jour d'Immich : terminée"]


def test_un_seul_en_retard_l_autre_est_deja_a_jour(tmp_path, monde, appels):                       # noqa: F811
    c, p, avant, _ = ouvrir(tmp_path, monde, serveur=False)
    with c:
        entrer(c)
        assert lancer(c).status_code == 202
        o = finir(c)
        assert o["etat"] == "fini" and len(appels) == 2
        assert o["phrase"] == f"{SERVEUR} : déjà à jour (Watchtower n'a pas trouvé d'image plus récente) ; {CALCUL} : mis à jour."
        assert p.conteneurs[SERVEUR]["Image"] == avant[0] and p.conteneurs[CALCUL]["Image"] != avant[1]


def test_echec_du_premier_le_second_n_est_pas_lance(tmp_path, monde, appels):                      # noqa: F811
    c, p, avant, _ = ouvrir(tmp_path, monde, saut={SERVEUR})
    with c:
        entrer(c)
        assert lancer(c).status_code == 202
        o = finir(c)
        assert o["etat"] == "echec" and appels == ["ghcr.io/exemple/immich-server"]
        assert o["phrase"].startswith(f"{SERVEUR} : Watchtower a sauté") and o["phrase"].endswith(f"{CALCUL} : pas lancé.")
        assert p.conteneurs[CALCUL]["Image"] == avant[1]
        x = lignes(c)[IDENT]
        assert x["ordre"]["etat"] == "echec" and x["bouton"] and f"{CALCUL} : pas lancé." in x["ordre"]["phrase"]
        assert journal_commun(c) == ["Mise à jour d'Immich : ratée"]


def test_echec_du_second_dit_que_le_premier_est_fait(tmp_path, monde, appels):                     # noqa: F811
    c, p, avant, _ = ouvrir(tmp_path, monde, saut={CALCUL})
    with c:
        entrer(c)
        assert lancer(c).status_code == 202
        o = finir(c)
        assert o["etat"] == "echec" and len(appels) == 2
        assert o["phrase"].startswith(f"{SERVEUR} : mis à jour ; {CALCUL} : Watchtower a sauté")
        assert p.conteneurs[SERVEUR]["Image"] != avant[0]
        assert SERVEUR not in main.ETAT["majs"].lignes and lignes(c)[IDENT]["bouton"]


def test_un_membre_refuse_rien_ne_part(tmp_path, monde, appels):                                   # noqa: F811
    c, p, avant, _ = ouvrir(tmp_path, monde)
    with c:
        entrer(c)
        p.conteneurs[CALCUL]["Config"]["Labels"]["com.docker.compose.project"] = "autre"
        assert lancer(c).status_code == 403
        del p.conteneurs[CALCUL]
        r = lancer(c)
        assert r.status_code == 404 and CALCUL in r.json()["detail"]
        assert appels == [] and p.conteneurs[SERVEUR]["Image"] == avant[0]


@pytest.mark.parametrize("membre", [SERVEUR, CALCUL])
def test_jamais_un_conteneur_seul(tmp_path, monde, appels, membre):                                # noqa: F811
    c, p, avant, _ = ouvrir(tmp_path, monde, serveur=False)       # serveur à jour : refusé quand même
    with c:
        entrer(c)
        r = lancer(c, membre)
        assert r.status_code == 409 and r.json()["detail"] == f"{membre} se met à jour avec Immich."
        assert appels == []


def test_fiche_d_une_tuile_refusee_pour_un_membre(tmp_path, monde):                                # noqa: F811
    """Un groupe écrit dans services.yaml vaut aussi pour la fiche : pas de « Mettre à jour » d'un membre seul."""
    p, _ = monde
    with _client(tmp_path, monde) as c:
        c.post("/api/connexion", json={"mot_de_passe": MDP})
        texte = (tmp_path / "services.yaml").read_text(encoding="utf-8").replace(
            "depot: carnet }", "depot: carnet, conteneur: carnet }") + "groupes:\n  - { nom: Paire, conteneurs: [dime, carnet] }\n"
        (tmp_path / "services.yaml").write_text(texte, encoding="utf-8")
        main.ETAT["veille"].fichier = services.lire(tmp_path / "services.yaml")
        tour(c)
        v = verifier(c)
        assert "groupe:paire" in {x["id"] for x in v["lignes"]} and "dime" not in {x["id"] for x in v["lignes"]}
        tuile = next(s for f in c.get("/api/etat").json()["familles"] for s in f["services"] if s["nom"] == "Carnet")
        assert not tuile["conteneur"]["maj"] and "se met à jour avec Paire" in tuile["conteneur"]["maj_pourquoi"]
        r = c.post(f"/api/conteneurs/{tuile['cle']}/mettre-a-jour", headers=ORIGINE)
        assert r.status_code == 409 and "se met à jour avec Paire" in r.json()["detail"]
    main.ETAT.clear()


def test_groupes_de_services_yaml():
    base = 'familles: [{ nom: A }]\nservices:\n  - { nom: Un, famille: A, locale: "http://192.0.2.1:1" }\n'
    assert services.comprendre(base).groupes == conteneurs.GROUPES_DEFAUT
    assert services.comprendre(base + "groupes: []\n").groupes == ()
    f = services.comprendre(base + """groupes:
  - { nom: Galerie, conteneurs: [galerie-serveur, galerie-calcul] }
  - { nom: Seul, conteneurs: [un] }
  - { nom: Double, conteneurs: [galerie-calcul, autre] }
  - { nom: Faux, conteneurs: ["a b", c] }
""")
    assert f.groupes == ({"nom": "Galerie", "cle": "galerie", "conteneurs": ("galerie-serveur", "galerie-calcul")},)
    assert sum(e.startswith("groupes :") for e in f.erreurs) == 3
