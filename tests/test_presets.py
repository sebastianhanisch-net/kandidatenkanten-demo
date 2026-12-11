"""Presets: vollständig, gültig, und jedes zeigt, was sein Name sagt (gerechnet aus der Messreihe bzw. live)."""

import pytest

import kdk_ansicht as AN
import kdk_constants as C
import kdk_daten as DA
import kdk_evaluation as E
import kdk_messung as M
import kdk_presets as P

VORGERECHNET = [name for name, p in C.PRESETS.items() if p["n"] in C.N_VORGERECHNET]


def test_jedes_preset_hat_hilfetext_und_nur_bekannte_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert {"n", "familie", "k", "budget"} <= set(preset), name
        assert ("karte" in preset) == (preset["n"] in C.N_VORGERECHNET), name
        assert ("seed" in preset) == (preset["n"] not in C.N_VORGERECHNET), name
        assert C.PRESET_HELP[name]


def test_alle_preset_werte_sind_erlaubt():
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            if spec.wahl is not None:
                assert wert in spec.wahl, (name, key)
            else:
                assert spec.lo <= wert <= spec.hi, (name, key)


def test_das_erste_preset_ist_die_voreinstellung():
    erstes = next(iter(C.PRESETS.values()))
    for key, state_key in P.PRESET_KEYS.items():
        assert erstes.get(key, P.SETTING_SPECS[state_key].default) == P.SETTING_SPECS[state_key].default, key


def test_jeder_regler_gehoert_zu_einem_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("name", VORGERECHNET)
def test_vorgerechnete_karte_ist_die_mittlere_ihrer_serie(name):
    """Regel: die Karte, deren Abstand „Entfernung minus beste andere“ dem Median der zehn Karten am nächsten liegt."""
    preset = C.PRESETS[name]
    assert preset["karte"] == DA.preset_karte(preset["familie"])


def luecken(name):
    p = C.PRESETS[name]
    return DA.luecken(DA.karte(p["n"], p["familie"], p["karte"]), p["k"], p["budget"])


def test_strassennetz_preset_entfernung_bleibt_haengen():
    art, text = E.verdikt_suche(luecken(C.PRESET_NETZ))
    assert art == "warning" and "weiter weg" in text
    haeufig, m = DA.haeufigkeit_effekt(1000, "netz")
    assert haeufig > m / 2                                      # der Titel gilt für die Mehrheit der Karten


def test_haufen_preset_oft_nur_wenig():
    assert E.verdikt_suche(luecken(C.PRESET_HAUFEN))[0] == "success"
    haeufig, m = DA.haeufigkeit_effekt(1000, "cluster_eng")
    assert 0 < haeufig <= m / 2                                 # „oft nur wenig“: manchmal viel, meist nicht


@pytest.mark.parametrize("name,familie,hoechstens", [(C.PRESET_GLEICH, "gleich", 1), (C.PRESET_GITTER, "gitter", 0)])
def test_egal_presets(name, familie, hoechstens):
    """„Meist egal“: höchstens auf einer der zehn Karten ein Effekt; „egal“ (Gitter): auf keiner."""
    assert E.verdikt_suche(luecken(name))[0] == "success"
    assert DA.haeufigkeit_effekt(1000, familie)[0] <= hoechstens


def test_live_preset_kaum_unterschied():
    p = C.PRESETS[C.PRESET_LIVE]
    basis = M.live_basis(p["familie"], p["n"], p["seed"])
    a = AN.aus_live(basis, M.live_laeufe(basis, p["k"]))
    werte = a.luecken(p["budget"])
    assert E.verdikt_suche(werte)[0] == "success"
    assert max(werte.values()) - min(werte.values()) < 0.15      # Hilfetext: „nur rund 0,1 Punkte auseinander“
