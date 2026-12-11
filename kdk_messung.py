"""Eine Karte durchrechnen: Knotenpreise, drei Listen, je ein Suchlauf mit gleich vielen bewerteten Zügen, Bezugstour.

Dieselben Funktionen rechnen die eingefrorene Messreihe (tools/kdk_make_tables.py) und die Live-Karten der App.

Zähleinheit „bewerteter Zug“: jede berechnete Längenänderung eines Zugs (2-opt oder Or-opt) zählt 1.
Suche: Start mit der gierigen Kantenwahl (Greedy), dann 2-opt + Or-opt bis zum Stillstand, dann Iterated Local Search
(kleine zufällige Umbauten, behalten nur bei Verbesserung). Alle drei Listen bekommen denselben Start und denselben Zufalls-Seed.

Zeiten werden mitgemessen, sind aber vom Rechner abhängig: Kein Test hängt an ihnen."""

import time
from dataclasses import dataclass

import numpy as np

import kdk_abdeckung as AB
import kdk_alpha as AL
import kdk_basis as B
import kdk_listen as L
import kdk_suche as S

K_STANDARD = 8
K_WERTE = (5, 8, 12)
ZUEGE_JE_ORT = 1000                                    # Budget der Messreihe: 1000 mal n bewertete Züge
MARKEN = tuple(range(50, ZUEGE_JE_ORT + 1, 50))        # Zwischenstände (in „Züge je Ort“)
BEZUG_ZUEGE_JE_ORT = 3000                              # zusätzliche Suche für die Bezugstour der Messreihe
BEZUG_LAENGEN = {"distanz": 10, "quadrant": 12, "alpha": 8}


def such_seed(seed: int) -> int:
    """Zufalls-Seed der Suche: für alle drei Listen derselbe."""
    return 1000 + seed


def bezug_seed(seed: int) -> int:
    return 777_000 + seed


@dataclass
class Karte:
    familie: str
    n: int
    seed: int
    orte: list                 # (x, y) ganze Zahlen
    D: np.ndarray              # Abstände (aufgerundet), int64
    Dl: list                   # dasselbe als Liste von Listen (für die Suche in reinem Python)
    ordnung_d: np.ndarray      # je Ort alle anderen nach Entfernung
    start: list                # Greedy-Tour


def karte(familie: str, n: int, seed: int) -> Karte:
    orte = B.punkte(familie, n, seed)
    D = AL.abstandsmatrix(orte)
    Dl = D.tolist()
    return Karte(familie, n, seed, orte, D, Dl, L.ordnung_distanz(D), S.greedy_tour(D))


@dataclass
class Wissen:
    """Was die Alpha-Liste braucht (und die beiden anderen nicht)."""

    pi: np.ndarray
    schranke: int              # w(pi), untere Schranke
    alpha: np.ndarray
    ordnung_a: np.ndarray
    t_pi: float                # Sekunden für die Knotenpreise
    t_alpha: float             # Sekunden für Alpha-Werte und Reihenfolge


def wissen(k: Karte, pi=None) -> Wissen:
    """Knotenpreise rechnen (oder die gegebenen nehmen) und daraus die Alpha-Reihenfolge."""
    t0 = time.perf_counter()
    if pi is None:
        pi = AL.knotenpreise(k.D, k.orte)
    t_pi = time.perf_counter() - t0
    pi = np.asarray(pi, dtype=np.int64)
    t0 = time.perf_counter()
    alpha = AL.alpha_matrix(k.D, pi)
    ordnung_a = L.ordnung_alpha(alpha, k.D)
    t_alpha = time.perf_counter() - t0
    return Wissen(pi, AL.schranke(k.D, pi), alpha, ordnung_a, t_pi, t_alpha)


def liste(k: Karte, w, art: str, laenge: int) -> list:
    """Kandidatenliste `art` mit `laenge` Einträgen je Ort (für „alpha“ braucht es `w`)."""
    return AB.liste_fuer(art, laenge, k.orte, k.ordnung_d, None if w is None else w.ordnung_a)


@dataclass
class Lauf:
    tour: list                 # beste Tour am Ende
    laenge: int
    marken: list               # beste Länge nach MARKEN (Züge je Ort) bis zum Budget
    zeitkurve: list            # [[Sekunden, Länge], ...]: beste Länge über der Zeit
    sekunden_budget: float     # Zeit bis zum Ende des Zug-Budgets
    bei_zeit: int              # beste Länge zur Zeit `zeit_bis` (None ohne Zeitvorgabe)
    zuege_bei_zeit: int        # bewertete Züge bis dahin


def lauf(k: Karte, nachbarn: list, zuege_je_ort: int = ZUEGE_JE_ORT, zeit_bis=None) -> Lauf:
    """Iterated Local Search mit der Liste `nachbarn`. `zeit_bis`: zusätzlich weiterlaufen, bis so viele Sekunden um sind."""
    ziel = zuege_je_ort * k.n
    t0 = time.perf_counter()
    such = S.Ils(k.Dl, nachbarn=nachbarn, start=k.start, seed=such_seed(k.seed))
    greedy = S.laenge(k.Dl, k.start)
    jetzt = time.perf_counter() - t0
    zeitkurve = [[0.0, greedy], [jetzt, such.beste]]
    sekunden_budget = None
    bei_zeit, zuege_bei_zeit = (None, None)
    if zeit_bis is not None:
        bei_zeit, zuege_bei_zeit = (such.beste, such.bewertet) if jetzt <= zeit_bis else (greedy, 0)
    while True:
        genug_zuege = such.bewertet >= ziel or such.kicks >= ziel     # zweite Bedingung: nie endlos auf winzigen Karten
        if genug_zuege and sekunden_budget is None:
            sekunden_budget = jetzt
        if genug_zuege and (zeit_bis is None or jetzt >= zeit_bis):
            break
        vorher = such.beste
        such.kick()
        jetzt = time.perf_counter() - t0
        if such.beste < vorher:
            if jetzt - zeitkurve[-1][0] >= 0.1:
                zeitkurve.append([jetzt, such.beste])
        if zeit_bis is not None and jetzt <= zeit_bis:
            bei_zeit, zuege_bei_zeit = such.beste, such.bewertet
    zeitkurve.append([jetzt, such.beste])
    marken = []
    for m in MARKEN:
        if m > zuege_je_ort:
            break
        wert = S.wert_bei(such.verlauf, zuege=m * k.n)
        marken.append(greedy if wert is None else wert)
    return Lauf(list(such.beste_tour), such.beste, marken, [[round(t, 3), v] for t, v in zeitkurve], sekunden_budget,
                bei_zeit, zuege_bei_zeit)


def bezugsliste(k: Karte, w: Wissen) -> list:
    """Alle drei Listen vereinigt (länger als in den Läufen): damit sucht die Bezugstour weiter."""
    teile = [liste(k, w, art, laenge) for art, laenge in BEZUG_LAENGEN.items()]
    return L.vereinigung(k.Dl, *teile)


def bezugstour(k: Karte, w: Wissen, beste_tour: list, zuege_je_ort: int):
    """Vom besten Lauf aus mit der vereinigten Liste weitersuchen. Rückgabe: (Länge, Tour)."""
    r = S.ils(k.Dl, zuege=zuege_je_ort * k.n, nachbarn=bezugsliste(k, w), start=beste_tour, seed=bezug_seed(k.seed))
    return r.laenge, r.tour


def luecke(laenge: int, bezug: int) -> float:
    """Wie viel Prozent länger als die Bezugstour."""
    return 100.0 * (laenge - bezug) / bezug


# ---------------------------------------------------------------- Live-Karte der App
LIVE_BUDGET = {200: 1000}                            # Züge je Ort, live (die App rechnet nur 200 Orte live)
LIVE_BEZUG = {200: 2000}                             # Züge je Ort für die Bezugstour, live


@dataclass
class LiveBasis:
    """Alles zu einer Live-Karte, was nicht vom gewählten K abhängt."""

    karte: Karte
    wissen: Wissen
    laeufe: dict               # art -> Lauf mit K = 8
    bezug: int
    bezug_tour: list


def live_basis(familie: str, n: int, seed: int) -> LiveBasis:
    k = karte(familie, n, seed)
    w = wissen(k)
    budget = LIVE_BUDGET.get(n, 500)
    laeufe = {art: lauf(k, liste(k, w, art, K_STANDARD), budget) for art in L.ARTEN}
    beste = min(laeufe.values(), key=lambda r: r.laenge)
    laenge, tour = bezugstour(k, w, beste.tour, LIVE_BEZUG.get(n, 600))
    return LiveBasis(k, w, laeufe, laenge, tour)


def live_laeufe(basis: LiveBasis, laenge_k: int) -> dict:
    """Die drei Läufe mit Listenlänge `laenge_k` (bei 8 schon gerechnet)."""
    if laenge_k == K_STANDARD:
        return basis.laeufe
    k, w = basis.karte, basis.wissen
    return {art: lauf(k, liste(k, w, art, laenge_k), LIVE_BUDGET.get(k.n, 500)) for art in L.ARTEN}
