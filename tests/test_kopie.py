"""Die kopierten gemeinsamen Module der Linie gegen eingefrorene Werte (die JSON-Dateien liegen mitkopiert in tests/).

kdk_rng, kdk_basis, kdk_suche, kdk_baum, tools/kdk_trennung und tools/kdk_loeser sind Kopien; geändert sind nur die Importzeilen."""

import json
from pathlib import Path

import pytest

import kdk_basis
import kdk_baum
import kdk_suche
import kdk_trennung
import rr_kern_eingefroren as E

SOLL = json.loads(E.DATEI.read_text(encoding="utf-8"))


def test_karten_und_zufallszahlen():
    soll = json.loads((Path(__file__).resolve().parent / "rr_eingefroren.json").read_text(encoding="utf-8"))
    for familie in kdk_basis.FAMILIEN:
        orte = kdk_basis.punkte(familie, 12)
        d = kdk_basis.abstaende(orte)
        assert soll[familie] == {"orte": [list(p) for p in orte], "laenge_in_reihenfolge": kdk_basis.tourlaenge(d, list(range(12)))}


def test_suche():
    assert E.vergleiche(SOLL["suche"], json.loads(json.dumps(E.abschnitt_suche(kdk_basis, kdk_suche)))) == []


def test_baum():
    assert E.vergleiche(SOLL["baum"], json.loads(json.dumps(E.abschnitt_baum(kdk_basis, kdk_baum)))) == []


def test_trennung():
    assert E.vergleiche(SOLL["trennung"], json.loads(json.dumps(E.abschnitt_trennung(kdk_trennung)))) == []


def test_exakter_loeser():
    """Nur der Erzeuger der Messreihe braucht den Löser (highspy steht in requirements-dev.txt)."""
    pytest.importorskip("highspy")
    import kdk_loeser

    assert E.vergleiche(SOLL["loeser"], json.loads(json.dumps(E.abschnitt_loeser(kdk_basis, kdk_loeser)))) == []
