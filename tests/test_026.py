"""0.26.0 : lot écrans. Journal commun (lignes écrites par les gestes, annulation d'un réglage, reprise de l'ancien fichier des
ordres), « Vérifier les mises à jour » (200, 409 si une vérification tourne, 404 sans Portainer), même origine pour toute
écriture, changelog, phrases et dates communes, contrastes. Rien ne touche le réseau : tout est inventé."""
import asyncio
import json
import re
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app import conteneurs, ecritures, journal as historique, main
from app.config import Config
from app.veille import Veille
from tests.test_majs import MDP, ORIGINE, _client, monde, verifier  # noqa: F401  (la fixture `monde` vient de test_majs)


@pytest.fixture()
def client(tmp_path, monde):  # noqa: F811
    with _client(tmp_path, monde) as c:
        c.post("/api/connexion", json={"mot_de_passe": MDP})
        yield c
    main.ETAT.clear()


def lignes_du_journal(c) -> list[dict]:
    r = c.get("/api/journal")
    assert r.status_code == 200, r.text
    return r.json()["lignes"]


def phrases(c) -> list[str]:
    return [x["phrase"] for x in lignes_du_journal(c)]


# ---------------------------------------------------------------- phrases et dates communes

def test_taille_et_dates_lisibles():
    assert ecritures.taille_lisible(812) == "812 o"
    assert ecritures.taille_lisible(9300) == "9,1 Ko"
    assert ecritures.taille_lisible(1572864) == "1,5 Mo"
    assert ecritures.date_courte("2026-11-20T05:02:11+01:00").endswith("nov. 2026")
    assert re.fullmatch(r"\d{1,2} \S+ 2026, \d\d:\d\d", ecritures.date_heure("2026-12-20T12:29:00+01:00"))
    assert ecritures.phrase_export("2026-12-20T12:29:00+01:00", 9300).startswith("Export chiffré · ")
    assert ecritures.phrase_export("2026-12-20T12:29:00+01:00", 9300).endswith(" · 9,1 Ko")


def test_les_phrases_du_serveur_n_ont_plus_de_jj_mm():
    assert conteneurs.jour_mois("2026-11-20T05:00:00Z") in ("20 nov. 2026", "21 nov. 2026")
    assert not re.search(r"\b\d\d/\d\d\b", conteneurs.jour_mois("2026-11-20T05:00:00Z"))


def test_phrase_ordre_lisible_et_ligne_illisible_sautee():
    p = ecritures.phrase_ordre({"quoi": "eteindre", "tuile": "Séries", "resultat": "lancé"})
    assert p and p["phrase"] and "Séries" in p["phrase"] and p["service"]
    assert ecritures.phrase_ordre({"quoi": "", "tuile": "x"}) is None
    assert ecritures.phrase_ordre({"tuile": "x"}) is None


# ---------------------------------------------------------------- reprise de l'ancien fichier des ordres

def test_reprise_des_ordres_sans_doublon_et_date_d_origine_gardee(tmp_path):
    """L'ancien fichier porte la date sous la clé `quand` (comme `Conteneurs.noter`) : la ligne reprise la garde."""
    fichier = tmp_path / "journal-ecritures.jsonl"
    ligne = {"quand": "2026-12-01T10:00:00+01:00", "quoi": "eteindre", "tuile": "Séries", "resultat": "lancé"}
    fichier.write_text("\n".join([json.dumps(ligne), json.dumps(ligne), "pas du json", ""]), encoding="utf-8")
    j = historique.Journal(tmp_path / "journal.db")
    n1 = ecritures.reprendre_ecritures(j, fichier)
    n2 = ecritures.reprendre_ecritures(j, fichier)                        # un second démarrage ne réécrit rien
    assert n1 == 2 and n2 == 0
    haut = j.lister(page=1)
    assert haut["total"] == 2
    assert all(x["le"].startswith("2026-12-01T10:00:00") for x in haut["lignes"]), haut["lignes"]    # pas « maintenant »
    assert ecritures.reprendre_ecritures(j, tmp_path / "absent.jsonl") == 0


def _ordre(quand="2026-12-01T10:00:00+01:00"):
    ligne = {"quand": quand, "quoi": "eteindre", "tuile": "Séries", "resultat": "lancé"}
    return ligne, json.dumps(ligne, ensure_ascii=False)


def test_deux_ordres_identiques_dans_la_meme_seconde_font_deux_lignes_apres_redemarrage(tmp_path):
    j = historique.Journal(tmp_path / "journal.db")
    ligne, texte = _ordre()
    ecritures.ecrire_ordre(j, ligne, texte)
    ecritures.ecrire_ordre(j, ligne, texte)                                # clé au premier rang libre : 0 puis 1
    fichier = tmp_path / "journal-ecritures.jsonl"
    fichier.write_text(texte + "\n" + texte + "\n", encoding="utf-8")       # ce que Conteneurs.noter a écrit
    assert ecritures.reprendre_ecritures(j, fichier) == 0                  # redémarrage : rien de plus
    assert j.lister(page=1)["total"] == 2


def test_arret_entre_la_ligne_et_sa_cle_ne_laisse_ni_perte_ni_doublon(tmp_path, monkeypatch):
    j = historique.Journal(tmp_path / "journal.db")
    ligne, texte = _ordre()
    def casse(*a, **k):
        raise RuntimeError("arrêt entre les deux écritures")
    monkeypatch.setattr(j, "_inserer", casse)
    with pytest.raises(RuntimeError):
        ecritures.ecrire_ordre(j, ligne, texte)                            # la clé écrite juste avant est annulée avec la ligne
    monkeypatch.undo()
    assert j.lister(page=1)["total"] == 0
    fichier = tmp_path / "journal-ecritures.jsonl"
    fichier.write_text(texte + "\n", encoding="utf-8")
    assert ecritures.reprendre_ecritures(j, fichier) == 1                  # le redémarrage rattrape la ligne, une fois
    assert ecritures.reprendre_ecritures(j, fichier) == 0
    assert j.lister(page=1)["total"] == 1


def test_la_reprise_ignore_les_ordres_posterieurs_au_demarrage(tmp_path):
    j = historique.Journal(tmp_path / "journal.db")
    ancien, t1 = _ordre("2026-12-01T10:00:00+01:00")
    recent, t2 = _ordre("2026-12-02T10:00:00+01:00")
    fichier = tmp_path / "journal-ecritures.jsonl"
    fichier.write_text(t1 + "\n" + t2 + "\n", encoding="utf-8")
    demarrage = datetime(2026, 12, 1, 12, 0, tzinfo=timezone(timedelta(hours=1)))
    assert ecritures.reprendre_ecritures(j, fichier, demarrage) == 1       # le second est un ordre « vivant » : déjà au Journal


# ---------------------------------------------------------------- Journal : lignes écrites par les gestes

def test_un_reglage_change_laisse_une_ligne_annulable(client):
    avant = client.get("/api/reglages").json()["reglages"]["heure_sauvegarde"]
    r = client.put("/api/reglages", json={"reglages": {"heure_sauvegarde": "04:45"}}, headers=ORIGINE)
    assert r.status_code == 200, r.text
    ligne = next(x for x in lignes_du_journal(client) if "heure de la collecte" in x["phrase"].lower())
    assert ligne["annulable"] is True
    a = client.post(f"/api/journal/{ligne['id']}/annuler", headers=ORIGINE)
    assert a.status_code == 200, a.text
    assert client.get("/api/reglages").json()["reglages"]["heure_sauvegarde"] == avant


def test_annuler_refuse_si_le_reglage_a_encore_change(client):
    client.put("/api/reglages", json={"reglages": {"heure_sauvegarde": "04:45"}}, headers=ORIGINE)
    ligne = next(x for x in lignes_du_journal(client) if "heure de la collecte" in x["phrase"].lower())
    client.put("/api/reglages", json={"reglages": {"heure_sauvegarde": "05:15"}}, headers=ORIGINE)
    a = client.post(f"/api/journal/{ligne['id']}/annuler", headers=ORIGINE)
    assert a.status_code == 409                                           # la valeur d'après n'est plus la valeur actuelle
    assert client.get("/api/reglages").json()["reglages"]["heure_sauvegarde"] == "05:15"


def test_la_cle_publique_est_notee_sans_valeur(client):
    cle = "age1" + "q" * 58
    assert client.put("/api/cle-publique", json={"cle_publique": cle}, headers={**ORIGINE, "X-Forwarded-Proto": "https"}).status_code == 200
    haut = lignes_du_journal(client)[0]
    assert "clé" in haut["phrase"].lower() and haut["annulable"] is False
    assert cle not in json.dumps(lignes_du_journal(client))


ARMURE = "-----BEGIN AGE ENCRYPTED FILE-----\nYWdlLWVuY3J5cHRpb24ub3JnL3YxCi0+IFgyNTUxOSBhYmMK\n-----END AGE ENCRYPTED FILE-----\n"


def test_un_export_chiffre_est_une_ligne_du_journal(client):
    r = client.post("/api/variables-chiffrees", content=ARMURE, headers={**ORIGINE, "X-Forwarded-Proto": "https",
                                                                          "Content-Type": "text/plain"})
    assert r.status_code == 200, r.text
    ligne = next(x for x in lignes_du_journal(client) if x["phrase"].startswith("Export chiffré · "))
    assert re.fullmatch(r"Export chiffré · \d{1,2} \S+ \d{4}, \d\d:\d\d · [\d,]+ (o|Ko)", ligne["phrase"]), ligne["phrase"]
    assert ".age" not in ligne["phrase"]
    exports = client.get("/api/variables-chiffrees").json()["exports"]
    assert exports and exports[0]["le"] and exports[0]["taille"] > 0


def test_le_journal_en_panne_ne_bloque_pas_le_geste(client):
    class Casse:
        def ecrire(self, *a, **k):
            raise RuntimeError("disque plein")
    main.ETAT["journal"] = Casse()
    r = client.put("/api/reglages", json={"reglages": {"heure_sauvegarde": "06:10"}}, headers=ORIGINE)
    assert r.status_code == 200 and r.json()["reglages"]["heure_sauvegarde"] == "06:10"


# ---------------------------------------------------------------- « Vérifier les mises à jour »

def test_verifier_les_mises_a_jour_dit_le_resultat_et_ecrit_au_journal(client):
    r = client.post("/api/majs/verifier", headers=ORIGINE)
    assert r.status_code == 200, r.text
    assert re.search(r"(Tout est à jour|\d+ applis? à mettre à jour)\.", r.json()["resultat"])
    assert any(p.startswith("Vérification des mises à jour : ") for p in phrases(client))
    assert client.get("/api/etat").json()["majs"]["actif"] is True


def test_une_seconde_verification_pendant_la_premiere_est_refusee(client):
    main.ETAT["majs_en_verification"] = True
    r = client.post("/api/majs/verifier", headers=ORIGINE)
    assert r.status_code == 409 and "déjà en cours" in r.json()["detail"]
    main.ETAT["majs_en_verification"] = False
    assert client.post("/api/majs/verifier", headers=ORIGINE).status_code == 200


def test_verifier_sans_origine_est_refuse_et_sans_portainer_est_404(tmp_path, monde):  # noqa: F811
    with _client(tmp_path, monde) as c:
        c.post("/api/connexion", json={"mot_de_passe": MDP})
        assert c.post("/api/majs/verifier").status_code == 403
        assert c.post("/api/majs/verifier", headers={"Origin": "http://autre-site.exemple"}).status_code == 403
        assert c.post("/api/majs/verifier", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
        main.ETAT["majs"].portainer = None            # Portainer non relié
        r = c.post("/api/majs/verifier", headers=ORIGINE)
        assert r.status_code == 404 and "Portainer" in r.json()["detail"]
    main.ETAT.clear()


# ---------------------------------------------------------------- même origine pour toute écriture

@pytest.mark.parametrize("entetes", [{"Origin": "http://autre-site.exemple"}, {"Sec-Fetch-Site": "cross-site"}])
def test_une_ecriture_d_un_autre_site_est_refusee(client, entetes):
    r = client.put("/api/reglages", json={"reglages": {"heure_sauvegarde": "07:00"}}, headers=entetes)
    assert r.status_code == 403
    assert client.get("/api/reglages").json()["reglages"]["heure_sauvegarde"] != "07:00"


def test_une_ecriture_de_la_page_est_permise_meme_origine(client):
    assert client.put("/api/reglages", json={"reglages": {"heure_sauvegarde": "07:00"}},
                      headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200


def test_pas_de_valeur_secrete_dans_le_journal(client):
    client.put("/api/reglages", json={"reglages": {"heure_sauvegarde": "03:33"}}, headers=ORIGINE)
    brut = json.dumps(lignes_du_journal(client))
    for mot in ("password", "mot_de_passe", MDP, "age-secret-key"):
        assert mot.lower() not in brut.lower()


# ---------------------------------------------------------------- changelog

def test_le_changelog_est_lu_depuis_le_depot(client):
    r = client.get("/api/changelog")
    assert r.status_code == 200
    v = r.json()
    assert v["version"] == main.__version__ == "0.26.0"
    assert v["versions"][0]["version"] == "0.26.0" and "lot écrans" in v["versions"][0]["titre"]
    assert "<" not in v["versions"][0]["titre"]


def test_le_changelog_demande_la_session(tmp_path, monde):  # noqa: F811
    with _client(tmp_path, monde) as c:                                    # pas de connexion
        assert c.get("/api/changelog").status_code == 401
    main.ETAT.clear()


# ---------------------------------------------------------------- contrastes (≥ 4,5:1)

def _oklch(texte: str) -> str:
    """oklch(L C h) → #rrggbb (sRGB), pour mesurer le rouge de la charte."""
    import math
    L, C, h = (float(x) for x in re.findall(r"[\d.]+", texte)[:3])
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_, m_, s_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_, -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)
    gam = lambda c: 12.92 * c if c <= 0.0031308 else 1.055 * max(c, 0) ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{round(min(1, max(0, gam(c))) * 255):02x}" for c in lin)


def _luminance(hexa: str) -> float:
    r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5))
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _rapport(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_contrastes():
    """Les couleurs de texte de l'écran, mesurées sur les fonds de la charte (carte et page). Les valeurs viennent de app.css."""
    css = (Path(__file__).resolve().parents[1] / "frontend" / "src" / "app.css").read_text(encoding="utf-8")

    def jeton(nom):
        m = re.search(rf"--{nom}:\s*(#[0-9a-fA-F]{{6}}|oklch\([^)]*\))", css)
        assert m, nom
        v = m.group(1)
        return v if v.startswith("#") else _oklch(v)

    fonds = [jeton("background"), jeton("card")]
    for nom in ("app-texte", "foreground", "muted-foreground", "destructive"):
        for fond in fonds:
            assert _rapport(jeton(nom), fond) >= 4.5, (nom, fond, round(_rapport(jeton(nom), fond), 2))
    assert jeton("app-texte").lower() == "#e2c98a"                         # le pâle réservé à l'Anneau (format.md § 13)


# ---------------------------------------------------------------- refus d'ordre : jamais de texte venu de l'adresse (A1, A7)

def _refus_au_journal(c) -> list[dict]:
    return [x for x in lignes_du_journal(c) if "refusé" in x["phrase"].lower()]


def test_une_adresse_piegee_n_ecrit_aucun_texte_injecte(client):
    piege = "/api/conteneurs/TEXTE-INJECTE-1/geste-inconnu"
    r = client.post(piege, headers={"Origin": "http://autre-site.exemple"})
    assert r.status_code == 403
    refus = _refus_au_journal(client)
    assert len(refus) == 1 and refus[0]["origine"] == "externe"
    assert refus[0]["phrase"] == "Ordre refusé : il ne vient pas d'une page de l'Anneau."
    assert "INJECTE" not in json.dumps(lignes_du_journal(client))
    brut = (main.ETAT["cfg"].data / "journal-ecritures.jsonl")
    assert not brut.exists() or "INJECTE" not in brut.read_text(encoding="utf-8")
    # au plus une ligne de refus par minute : un second refus ne s'ajoute pas
    client.post("/api/majs/TEXTE-INJECTE-2/mettre-a-jour", headers={"Origin": "http://autre-site.exemple"})
    client.post("/api/reveil/TEXTE-INJECTE-3", headers={"Origin": "http://autre-site.exemple"})
    assert len(_refus_au_journal(client)) == 1
    assert "INJECTE" not in json.dumps(lignes_du_journal(client))


def test_un_refus_sur_une_tuile_connue_nomme_la_tuile(client):
    tuile = next(t.cle for t in main.ETAT["veille"].fichier.services)
    assert client.post(f"/api/conteneurs/{tuile}/eteindre", headers={"Origin": "http://autre-site.exemple"}).status_code == 403
    refus = _refus_au_journal(client)
    assert len(refus) == 1 and refus[0]["origine"] != "externe" or "Ordre refusé" in refus[0]["phrase"]


def test_une_route_d_ordre_sans_verification_est_quand_meme_controlee(client):
    """Une route ajoutée plus tard sous un préfixe d'ordres, qui oublierait `_verifier_origine`, est gardée par la garde générale."""
    async def fictive():
        return {"fait": True}
    main.app.add_api_route("/api/conteneurs/fictive-sans-garde", fictive, methods=["POST"])
    try:
        for entetes in ({}, {"Origin": "http://autre-site.exemple"}):
            r = client.post("/api/conteneurs/fictive-sans-garde", headers=entetes)
            assert r.status_code == 403, entetes                          # sans Origin exact : refusé (préfixe d'ordres)
        assert client.post("/api/conteneurs/fictive-sans-garde", headers=ORIGINE).status_code == 200
    finally:
        main.app.router.routes[:] = [r for r in main.app.router.routes if getattr(r, "path", "") != "/api/conteneurs/fictive-sans-garde"]


# ---------------------------------------------------------------- réglages non modifiables ici (A3)

@pytest.mark.parametrize("corps", [{"cle_publique": "age1" + "q" * 58}, {"veille": "dime"}, {"heure_sauvegarde": "03:00", "veille": ""}])
def test_les_reglages_a_leur_propre_ecran_sont_refuses_ici(client, corps):
    r = client.put("/api/reglages", json={"reglages": corps}, headers=ORIGINE)
    assert r.status_code == 400 and "se change dans son écran" in r.json()["detail"]
    assert client.get("/api/reglages").json()["reglages"]["cle_publique"] == ""


# ---------------------------------------------------------------- vérification : écart d'une minute, version publiée gardée (A5)

def test_une_verification_dans_la_minute_est_refusee_avec_son_age(client):
    assert client.post("/api/majs/verifier", headers=ORIGINE).status_code == 200
    r = client.post("/api/majs/verifier", headers=ORIGINE)
    assert r.status_code == 409 and re.fullmatch(r"Vérifié il y a \d+ s : .*", r.json()["detail"]), r.text
    main.ETAT["majs"].lu_t -= 61                                           # une minute plus tard
    assert client.post("/api/majs/verifier", headers=ORIGINE).status_code == 200


def test_la_derniere_version_publiee_est_gardee_une_heure():
    from app import registres
    from tests.faux_registre import FauxRegistres
    reg = FauxRegistres()
    reg.publications["exemple-org/galerie"] = "v2.4.1"
    r = registres.Registres(transport=reg.transport())
    assert asyncio.run(r.derniere_version("exemple-org/galerie")) == "v2.4.1"
    reg.publications["exemple-org/galerie"] = "v9.9.9"                      # publiée entre-temps : pas relue avant une heure
    assert asyncio.run(r.derniere_version("exemple-org/galerie")) == "v2.4.1"
    assert sum(1 for m, u in reg.appels if "releases/latest" in u) == 1
    r._versions["exemple-org/galerie"] = (r._versions["exemple-org/galerie"][0] - registres.DUREE_VERSIONS_S - 1, "v2.4.1")
    assert asyncio.run(r.derniere_version("exemple-org/galerie")) == "v9.9.9"


# ---------------------------------------------------------------- lignes du Journal : export, déconnexion, retraits, « Vu » (A8, A9)

def test_la_ligne_d_export_ne_garde_ni_nom_de_fichier_ni_valeur_apres(client):
    r = client.post("/api/variables-chiffrees", content=ARMURE, headers={**ORIGINE, "X-Forwarded-Proto": "https", "Content-Type": "text/plain"})
    assert r.status_code == 200
    ligne = next(x for x in lignes_du_journal(client) if x["phrase"].startswith("Export chiffré · "))
    assert "apres" not in ligne or not ligne.get("apres")
    assert ".age" not in json.dumps(ligne)


def test_les_anciens_exports_retires_sont_un_geste_de_l_ecran(client, monkeypatch):
    monkeypatch.setattr(main.sauvegardes, "ranger_variables",
                        lambda data, texte: {"nom": "2026-12-21-120000.age", "taille": 400, "le": "2026-12-21T12:00:00+01:00", "retires": ["a.age", "b.age"]})
    assert client.post("/api/variables-chiffrees", content=ARMURE, headers={**ORIGINE, "X-Forwarded-Proto": "https", "Content-Type": "text/plain"}).status_code == 200
    ligne = next(x for x in lignes_du_journal(client) if x["phrase"].startswith("Anciens exports chiffrés retirés"))
    assert ligne["origine"] == "ecran" and "a.age" not in json.dumps(ligne)


def test_la_deconnexion_est_notee(client):
    assert client.post("/api/deconnexion", headers=ORIGINE).status_code == 200
    haut = main.ETAT["journal"].lister(page=1)["lignes"][0]
    assert "Déconnexion" in haut["phrase"] and haut["origine"] == "ecran"


def test_chaque_retrait_de_sauvegarde_est_note_sans_nom_de_fichier(client, monkeypatch):
    monkeypatch.setattr(main.sauvegardes, "retention", lambda data: ["2026-11-01", "2026-11-02"])
    assert client.post("/api/sauvegardes", headers=ORIGINE).status_code == 200
    ligne = next(x for x in lignes_du_journal(client) if "sauvegardes retirées" in x["phrase"])
    assert "2" in ligne["phrase"] and "2026-11-0" not in json.dumps(ligne)


def test_marquer_une_tuile_comme_vue_est_note(client, monkeypatch):
    monkeypatch.setattr(main.ETAT["veille"], "marquer_vu", lambda cle: True)
    tuile = next(t for t in main.ETAT["veille"].fichier.services)
    assert client.post("/api/sante/vu", json={"cle": tuile.cle}, headers=ORIGINE).status_code == 200
    assert any(x["phrase"] == f"Tuile à surveiller marquée comme vue : {tuile.nom}" for x in lignes_du_journal(client))


# ---------------------------------------------------------------- copie de nuit du Journal (A13)

def test_le_journal_est_copie_chaque_nuit(tmp_path, monkeypatch):
    appels = []
    async def faux(appli, chemins, dossier, heure_paris=None, **k):
        appels.append((appli, [Path(c).name for c in chemins], Path(dossier).name, heure_paris))
    monkeypatch.setattr(main.maison, "planifier_copie", faux)
    cfg = Config(password=MDP, data=tmp_path, static=tmp_path, veille=True)
    asyncio.run(main._copie_de_nuit(cfg))
    assert appels == [(main.APPLI, ["journal.db"], "copie-des-bases", main.HEURE_COPIE_JOURNAL)]


def test_la_copie_du_journal_est_lisible(tmp_path):
    from app import maison
    j = historique.Journal(tmp_path / "journal.db")
    j.ecrire("essai", "Une ligne d'essai", "ecran")
    maison.copier_bases([tmp_path / "journal.db"], tmp_path / "copie-des-bases")
    copie = historique.Journal(tmp_path / "copie-des-bases" / "journal-derniere.db")
    assert copie.lister(page=1)["total"] == 1


# ---------------------------------------------------------------- boutons natifs : plafond dans Anneau.svelte (A10)

def test_anneau_svelte_ne_garde_que_cinq_boutons_dessines():
    src = Path(__file__).resolve().parents[1] / "frontend" / "src"
    texte = (src / "pages" / "Anneau.svelte").read_text(encoding="utf-8")
    texte = re.sub(r"<!--.*?-->", "", texte, flags=re.S)
    natifs = re.findall(r"<button\b[^>]*", texte)
    assert len(natifs) <= 5, len(natifs)
    permis = (Path(__file__).resolve().parents[1] / "tools" / "boutons_nus_permis.txt").read_text(encoding="utf-8")
    for retire in ("lib/carte/Noeud.svelte", "lib/carte/Graphe.svelte", "lib/carte/Liste.svelte", "lib/carte/Circulation.svelte"):
        assert retire not in permis
