"""0.28.0 : rattrapage du socle 0.18.0. L'Anneau lit l'état « attente » d'une fiche (gris, « En attente ») tel quel, avec sa
phrase ; sa copie de nuit prend l'heure que le socle lui réserve ; chaque état a son mot et son voyant ; un réglage rempli
s'annule par appui maintenu."""
import asyncio
import json
import shutil
import sqlite3
import subprocess
from pathlib import Path

import pytest

from app import fiches, journal as historique, main, maison
from tests.test_majs import ORIGINE, monde  # noqa: F401
from tests.test_026 import client, lignes_du_journal  # noqa: F401

ETATS_JS = Path(__file__).resolve().parents[1] / "frontend" / "src" / "lib" / "etats.js"

FICHE = {"id": "dime", "nom": "Dîme", "genre": "exterieur", "cible": None, "etat": "attente", "lit": "Les taux.",
         "ecrit": "Rien.", "reglage": None, "detail": "Attend les taux de l'année.", "verifie_le": None,
         "derniere_ecriture": None, "gestes": [], "guide": None}


def test_attente_passe_telle_quelle_avec_sa_phrase():
    async def lire(methode, url, cle):
        return 200, {"contrat": 3, "services": [FICHE]} if methode == "GET" else FICHE

    r = asyncio.run(fiches.services("bastide", "http://bastide:1", "cle", lire))
    assert r["etat"] == "ok"
    assert r["services"][0]["etat"] == "attente" and r["services"][0]["detail"] == FICHE["detail"]
    statut, f = asyncio.run(fiches.verifier("bastide", "http://bastide:1", "cle", "dime", lire))
    assert statut == 200 and f["etat"] == "attente"


def test_heure_de_copie_reservee_par_le_socle():
    assert main.HEURE_COPIE_JOURNAL == maison.heure_copie(main.APPLI) == maison.HEURES_COPIE["anneau"] == "02:30"


@pytest.mark.skipif(not shutil.which("node"), reason="Node absent")
def test_chaque_etat_du_socle_a_son_mot_et_son_voyant():
    code = f"import * as e from {json.dumps(ETATS_JS.as_uri())}; console.log(JSON.stringify([e.MOTS, e.VOYANTS]))"
    r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    mots, voyants = json.loads(r.stdout)
    for etat in maison.ETATS_SERVICE:
        assert mots.get(etat), etat
        assert voyants.get(etat), etat
    assert "destructive" not in voyants["attente"]


def test_un_journal_sans_la_colonne_maintenir_la_recoit_au_demarrage(tmp_path):
    chemin = tmp_path / "journal.db"
    historique.Journal(chemin).ecrire("x", "Ancienne ligne", "ecran")
    with sqlite3.connect(chemin) as c:
        c.execute("ALTER TABLE lignes DROP COLUMN maintenir")
    j = historique.Journal(chemin)
    with sqlite3.connect(chemin) as c:
        assert "maintenir" in {r[1] for r in c.execute("PRAGMA table_info(lignes)")}
    j.ecrire("x", "Nouvelle ligne", "ecran", annulable=True, maintenir=True)
    lignes = {x["phrase"]: x for x in j.lister()["lignes"]}
    assert lignes["Nouvelle ligne"]["maintenir"] is True and "maintenir" not in lignes["Ancienne ligne"]


def test_maintenir_et_geste_maintenir(tmp_path):
    j = historique.Journal(tmp_path / "journal.db")
    with j.geste("Un lot", "ecran"):
        j.ecrire("x", "Efface", "ecran", annulable=True, maintenir=True)
        j.ecrire("x", "Remet", "ecran", annulable=True)
    lignes = {x["phrase"]: x for x in j.lister()["lignes"]}
    assert lignes["Efface"]["maintenir"] is True and "maintenir" not in lignes["Remet"]
    assert lignes["Remet"]["geste_maintenir"] is True and lignes["Efface"]["geste_maintenir"] is True


def test_un_reglage_rempli_pour_la_premiere_fois_s_annule_par_appui_maintenu(client):  # noqa: F811
    def changer(valeurs):
        r = client.put("/api/reglages", json={"reglages": valeurs}, headers=ORIGINE)
        assert r.status_code == 200, r.text
        return lignes_du_journal(client)[0]

    assert changer({"coffre_adresse": "https://coffre.example"}).get("maintenir") is True      # vide → rempli
    assert "maintenir" not in changer({"coffre_adresse": "https://autre.example"})              # rempli → rempli
    assert "maintenir" not in changer({"coffre_adresse": ""})                                   # annuler remettrait l'adresse
