"""0.22.6 : les pictogrammes de l'Anneau (frontend/src/lib/icones.js), essayés avec Node : la clé de la famille Hôte
existe, un nom inconnu retombe sur le point. Sauté si Node n'est pas installé."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ICONES = Path(__file__).resolve().parents[1] / "frontend" / "src" / "lib" / "icones.js"
node = shutil.which("node")
pytestmark = pytest.mark.skipif(not node, reason="Node absent")


def js(code: str):
    script = f"import * as t from {json.dumps(ICONES.as_uri())};\nconst sortie = (() => {{ {code} }})();\nconsole.log(JSON.stringify(sortie));"
    r = subprocess.run([node, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_cle_de_la_famille_hote():
    r = js("return { cle: t.trait('cle'), point: t.ICONES.point, inconnu: t.trait('lit-inconnu') }")
    assert r["cle"] and r["cle"] != r["point"] and "<circle" in r["cle"] and "<path" in r["cle"]
    assert r["inconnu"] == r["point"]          # un services.yaml posé avant l'image : la famille garde un pictogramme
