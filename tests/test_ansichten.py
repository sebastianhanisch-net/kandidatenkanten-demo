"""End-to-end über Streamlits AppTest: Start, jede Ansicht, jeder Regler an seinen Grenzen, der versteckte Regler, Permalink."""

import os

from streamlit.testing.v1 import AppTest

import kdk_constants as C
import kdk_listen as L
import kdk_messung as M

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _ok(at):
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.run()
    return _ok(at)


def _live_app() -> AppTest:
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{C.PRESET_LIVE}").click().run()
    return _ok(at)


def _text(at) -> str:
    teile = [e.value for art in ("markdown", "caption", "info", "success", "warning") for e in getattr(at, art)]
    return "\n".join(str(t) for t in teile)


def test_start_zeigt_die_vorgerechnete_netzkarte_mit_drei_kennzahlen():
    at = _fresh_app()
    assert [m.label for m in at.metric[:3]] == [f"Liste: {C.LISTEN_TEXT[art]}" for art in L.ARTEN]
    assert any("weiter weg" in w.value for w in at.warning)
    assert at.sidebar.radio(key="kdk_n").value == 1000 and at.sidebar.selectbox(key="kdk_karte").value == 100008


def test_jede_ansicht_der_karte():
    at = _fresh_app()
    for art in L.ARTEN:
        at.radio(key="kdk_liste_karte").set_value(art).run()
        _ok(at)
    for laenge in (C.K_KARTE_MIN, C.K_KARTE_MAX):
        at.slider(key="kdk_k_liste").set_value(laenge).run()
        _ok(at)


def test_handbeispiel_mit_und_ohne_preise():
    at = _fresh_app()
    metriken = {m.label: m.value for m in at.metric}
    assert metriken["Kleinster 1-Baum (Schranke)"] == "142" and metriken["Alpha-Wert der Kante"] == "2"
    at.selectbox(key="kdk_hand_kante").set_value((5, 7)).run()          # Gleichstand: Alpha 0, aber nicht im gezeigten Baum
    assert {m.label: m.value for m in _ok(at).metric}["Alpha-Wert der Kante"] == "0"
    assert "Sie liegt in einem anderen, gleich kurzen 1-Baum" in _text(at)
    at.selectbox(key="kdk_hand_kante").set_value((3, 5)).run()
    at.toggle(key="kdk_hand_preise").set_value(True).run()
    metriken = {m.label: m.value for m in _ok(at).metric}
    assert metriken["Kleinster 1-Baum (Schranke)"] == "180" and metriken["Alpha-Wert der Kante"] == "0"
    for kante in ((0, 7), (0, 1), (6, 7)):
        at.selectbox(key="kdk_hand_kante").set_value(kante).run()
        _ok(at)


def test_reiter_regler():
    at = _fresh_app()
    for n in C.N_WERTE:
        at.radio(key="kdk_streich_n").set_value(n).run()
        at.radio(key="kdk_zahlen_n").set_value(n).run()
        _ok(at)
    for laenge in C.K_WERTE:
        at.radio(key="kdk_zahlen_k").set_value(laenge).run()
        _ok(at)


def test_alle_kartenarten_und_listenlaengen_vorgerechnet():
    at = _fresh_app()
    for familie in C.FAMILIEN:
        at.sidebar.selectbox(key="kdk_familie").set_value(familie).run()
        _ok(at)
    for laenge in C.K_WERTE:
        at.sidebar.select_slider(key="kdk_k").set_value(laenge).run()
        _ok(at)
    for budget in (C.BUDGET_MIN, C.BUDGET_MAX):
        at.sidebar.slider(key="kdk_budget").set_value(budget).run()
        _ok(at)


def test_live_karte_mit_200_orten_an_den_grenzen():
    at = _live_app()
    for budget in (C.BUDGET_MIN, C.BUDGET_MAX):
        at.sidebar.slider(key="kdk_budget").set_value(budget).run()
        _ok(at)
    for laenge in C.K_WERTE:
        at.sidebar.select_slider(key="kdk_k").set_value(laenge).run()
        _ok(at)
    for seed in (0, C.SEED_MAX):
        at.sidebar.number_input(key="kdk_seed").set_value(seed).run()
        _ok(at)


def test_500_orte_sind_vorgerechnet_mit_vollem_budget():
    at = _fresh_app()
    at.sidebar.radio(key="kdk_n").set_value(500).run()
    _ok(at)
    assert at.sidebar.selectbox(key="kdk_karte").value == 100008
    assert not [w for w in at.sidebar.number_input if w.key == "kdk_seed"]
    regler = at.sidebar.slider(key="kdk_budget")
    assert regler.max == C.BUDGET_MAX and regler.value == C.BUDGET_MAX
    text = _text(at)
    assert "Die Kernbotschaft oben gilt für 1000 Orte. In der Messreihe mit 500 Orten" in text
    assert "auf 13 von 50 Karten" in text and "3 von 10 Straßennetzen und 7 von 10 Karten mit engen Haufen" in text
    assert "Ihre eigene Karte" not in text and "nicht Ihre Karte" not in text
    for familie in C.FAMILIEN:
        at.sidebar.selectbox(key="kdk_familie").set_value(familie).run()
        _ok(at)
    for seed in (C.KARTEN_SEEDS[0], C.KARTEN_SEEDS[-1]):
        at.sidebar.selectbox(key="kdk_karte").set_value(seed).run()
        _ok(at)
    next(b for b in at.sidebar.button if "Andere Karte" in b.label).click().run()
    assert _ok(at).sidebar.selectbox(key="kdk_karte").value == C.KARTEN_SEEDS[0]
    for laenge in C.K_WERTE:
        at.sidebar.select_slider(key="kdk_k").set_value(laenge).run()
        _ok(at)
    for budget in (C.BUDGET_MIN, C.BUDGET_MAX):
        at.sidebar.slider(key="kdk_budget").set_value(budget).run()
        _ok(at)


def test_bei_500_und_1000_orten_wird_nichts_live_gerechnet(monkeypatch):
    """Die Zusage hinter der kurzen Wartezeit (ohne Zeitmessung geprüft)."""
    def verboten(*_args, **_kwargs):
        raise AssertionError("live gerechnet")

    monkeypatch.setattr(M, "live_basis", verboten)
    at = _fresh_app()
    for n in C.N_VORGERECHNET:
        for familie in C.FAMILIEN:
            at.sidebar.radio(key="kdk_n").set_value(n).run()
            at.sidebar.selectbox(key="kdk_familie").set_value(familie).run()
            _ok(at)


def test_permalink_mit_500_orten_waehlt_die_vorgerechnete_karte():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in {"n": "500", "fam": "cluster_eng", "karte": "100003", "seed": "77", "budget": "10"}.items():
        at.query_params[name] = wert
    at.run()
    _ok(at)
    assert at.sidebar.radio(key="kdk_n").value == 500
    assert at.sidebar.selectbox(key="kdk_karte").value == 100003
    assert at.sidebar.slider(key="kdk_budget").value == 10


def test_der_versteckte_regler_behaelt_seinen_wert():
    at = _fresh_app()
    at.sidebar.selectbox(key="kdk_karte").set_value(100007).run()
    at.sidebar.radio(key="kdk_n").set_value(200).run()
    _ok(at)
    at.sidebar.number_input(key="kdk_seed").set_value(123).run()
    at.sidebar.radio(key="kdk_n").set_value(1000).run()
    assert _ok(at).sidebar.selectbox(key="kdk_karte").value == 100007
    at.sidebar.radio(key="kdk_n").set_value(200).run()
    assert _ok(at).sidebar.number_input(key="kdk_seed").value == 123


def test_andere_karte_geht_bei_1000_durch_die_zehn_und_bei_200_zufaellig():
    at = _fresh_app()
    knopf = next(b for b in at.sidebar.button if "Andere Karte" in b.label)
    knopf.click().run()
    assert _ok(at).sidebar.selectbox(key="kdk_karte").value == 100009
    at.sidebar.selectbox(key="kdk_karte").set_value(100009).run()
    next(b for b in at.sidebar.button if "Andere Karte" in b.label).click().run()
    assert _ok(at).sidebar.selectbox(key="kdk_karte").value == 100000
    at.sidebar.radio(key="kdk_n").set_value(200).run()
    vorher = at.sidebar.number_input(key="kdk_seed").value
    next(b for b in at.sidebar.button if "Andere Karte" in b.label).click().run()
    assert _ok(at).sidebar.number_input(key="kdk_seed").value != vorher


def test_permalink_wird_gelesen_und_begrenzt():
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in {"n": "200", "fam": "gitter", "seed": "99999999", "k": "7", "budget": "-3"}.items():
        at.query_params[name] = wert
    at.run()
    _ok(at)
    assert at.sidebar.radio(key="kdk_n").value == 200
    assert at.sidebar.selectbox(key="kdk_familie").value == "gitter"
    assert at.sidebar.number_input(key="kdk_seed").value == C.SEED_MAX
    assert at.sidebar.select_slider(key="kdk_k").value == 8          # 7 ist nicht wählbar: Voreinstellung
    assert at.sidebar.slider(key="kdk_budget").value == C.BUDGET_MIN


def test_live_hinweis_und_zeitabschnitt_sagen_dass_es_nicht_die_eigene_karte_ist():
    text = _text(_live_app())
    assert "die Kernbotschaft oben gilt für 1000 Orte" in text
    assert "nicht Ihre Karte" in text
