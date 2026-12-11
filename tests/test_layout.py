"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden sichtbaren Regler mit dem Preset). Der Test unten stellt
sicher, dass wirklich JEDER Regler der Seitenleiste in SETTING_SPECS steht: sonst bliebe das Preset trotz Änderung markiert."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import kdk_constants as C
import kdk_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _hervorgehoben(at) -> list:
    return [b.label for b in at.sidebar.button if b.label in C.PRESETS and b.proto.type == "primary"]


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)  # die ersten Buttons der Seitenleiste
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))  # das Stylesheet setzt an der Klasse des Containers an
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert _hervorgehoben(_app()) == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert _hervorgehoben(at) == [name]
    at.run()
    assert _hervorgehoben(at) == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    at = _app()
    gefunden = set()
    for name in (next(iter(C.PRESETS)), C.PRESET_LIVE):           # beide Zustände: vorgerechnet und live
        at.sidebar.button(key=f"preset_{name}").click().run()
        gefunden |= {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    assert gefunden == set(P.SETTING_SPECS)


@pytest.mark.parametrize("art,key,wert,start", [
    ("radio", "kdk_n", 500, C.PRESET_NETZ),
    ("selectbox", "kdk_familie", "gitter", C.PRESET_NETZ),
    ("selectbox", "kdk_karte", 100007, C.PRESET_NETZ),
    ("select_slider", "kdk_k", 5, C.PRESET_NETZ),
    ("slider", "kdk_budget", 3, C.PRESET_NETZ),
    ("number_input", "kdk_seed", 36, C.PRESET_LIVE),
])
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(art, key, wert, start):
    at = _app()
    at.sidebar.button(key=f"preset_{start}").click().run()
    getattr(at.sidebar, art)(key=key).set_value(wert).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert _hervorgehoben(at) == []
    at.sidebar.button(key=f"preset_{start}").click().run()       # erneutes Anklicken markiert wieder
    assert _hervorgehoben(at) == [start]
