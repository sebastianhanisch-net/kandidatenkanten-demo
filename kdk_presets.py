"""Permalink (Begrenzen), Presets, Zufalls-Button und die zwei Regler, die je nach Kartengröße sichtbar sind.

Bei 200 Orten wählt man einen Zufalls-Seed (`kdk_seed`), bei 500 und 1000 Orten eine der zehn vorgerechneten Karten
(`kdk_karte`). Immer nur einer der beiden Regler wird gezeichnet; der Wert des anderen liegt in einem eigenen Schlüssel
(KEPT-Muster), damit er beim Wiederauftauchen stimmt."""

import random
from dataclasses import dataclass

import streamlit as st

import kdk_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    wahl: tuple | None = None      # feste Auswahl statt eines Bereichs


SETTING_SPECS = {
    "kdk_n": SettingSpec("n", int, 1000, wahl=C.N_WERTE),
    "kdk_familie": SettingSpec("fam", str, "netz", wahl=C.FAMILIEN),
    "kdk_karte": SettingSpec("karte", int, 100008, wahl=C.KARTEN_SEEDS),
    "kdk_seed": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "kdk_k": SettingSpec("k", int, 8, wahl=C.K_WERTE),
    "kdk_budget": SettingSpec("budget", int, C.BUDGET_MAX, C.BUDGET_MIN, C.BUDGET_MAX),
}
PRESET_KEYS = {"n": "kdk_n", "familie": "kdk_familie", "karte": "kdk_karte", "seed": "kdk_seed", "k": "kdk_k", "budget": "kdk_budget"}
KEPT = {"kdk_karte": "_kdk_karte_gemerkt", "kdk_seed": "_kdk_seed_gemerkt"}


def sichtbar(state_key: str, n: int) -> bool:
    """Wird der Regler bei dieser Kartengröße gezeichnet?"""
    if state_key == "kdk_karte":
        return n in C.N_VORGERECHNET
    if state_key == "kdk_seed":
        return n not in C.N_VORGERECHNET
    return True


def wert(state_key: str):
    """Aktueller Wert eines Reglers, auch wenn er gerade nicht gezeichnet ist."""
    spec = SETTING_SPECS[state_key]
    if state_key in st.session_state:
        return st.session_state[state_key]
    return st.session_state.get(KEPT.get(state_key, ""), spec.default)


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key in KEPT:
            st.session_state.setdefault(KEPT[state_key], spec.default)
        elif state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def seed_widget(state_key: str):
    """Unmittelbar vor dem Regler aufrufen: stellt den gemerkten Wert wieder her."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def merke_widget(state_key: str):
    """Unmittelbar nach dem Regler aufrufen."""
    st.session_state[KEPT[state_key]] = st.session_state[state_key]


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def _setze(state_key: str, neu, n: int):
    """Wert setzen. Ein Regler, der im nächsten Lauf nicht gezeichnet wird, bekommt nur den gemerkten Wert."""
    if state_key in KEPT:
        st.session_state[KEPT[state_key]] = neu
        if not sichtbar(state_key, n):
            return
    st.session_state[state_key] = neu


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf Grenzen bzw. erlaubte Werte begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    gelesen = {}
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                v = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.wahl is not None and v not in spec.wahl:
                continue
            if spec.lo is not None:
                v = max(spec.lo, v)
            if spec.hi is not None:
                v = min(spec.hi, v)
            gelesen[state_key] = v
    n = gelesen.get("kdk_n", st.session_state.get("kdk_n", SETTING_SPECS["kdk_n"].default))
    for state_key, v in gelesen.items():
        _setze(state_key, v, n)
    st.session_state["permalink_loaded"] = True


def sync_query_params(n: int):
    """Die Adresszeile spiegelt die Konfiguration; der gerade unsichtbare Regler steht nicht drin."""
    try:
        for state_key, spec in SETTING_SPECS.items():
            if sichtbar(state_key, n):
                st.query_params[spec.url_param] = str(wert(state_key))
            elif spec.url_param in st.query_params:
                del st.query_params[spec.url_param]
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler; wozu das Preset nichts sagt, bekommt den Standardwert."""
    preset = C.PRESETS[name]
    n = preset.get("n", SETTING_SPECS["kdk_n"].default)
    for key, state_key in PRESET_KEYS.items():
        _setze(state_key, preset.get(key, SETTING_SPECS[state_key].default), n)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den sichtbaren Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    n = wert("kdk_n")
    for name, preset in C.PRESETS.items():
        if all(
            wert(state_key) == preset.get(preset_key_of[state_key], spec.default)
            for state_key, spec in SETTING_SPECS.items()
            if sichtbar(state_key, n)
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def neue_karte():
    """Eine andere Karte: bei 500 und 1000 Orten die nächste vorgerechnete, sonst ein zufälliger Zufalls-Seed."""
    n = wert("kdk_n")
    if n in C.N_VORGERECHNET:
        i = C.KARTEN_SEEDS.index(wert("kdk_karte"))
        _setze("kdk_karte", C.KARTEN_SEEDS[(i + 1) % len(C.KARTEN_SEEDS)], n)
    else:
        _setze("kdk_seed", random.randint(0, C.SEED_MAX), n)
