"""Erzeugt die eingefrorene Messreihe (daten/) und prüft sie mit --check.

ENTSCHEIDUNGSREGELN, vor dem ersten Messlauf geschrieben:

(1) Mess-Karten: Zufalls-Seeds 100000 bis 100009, alle fünf Familien, n = 200, 500, 1000: je Zelle zehn Karten.
(2) Läufe: K = 5, 8, 12 je Liste (Entfernung, Quadranten, Alpha), Greedy-Start, Iterated Local Search, 1000 mal n bewertete Züge,
    derselbe Zufalls-Seed für alle drei Listen. Zwischenstände alle 50 mal n Züge.
(3) Bezug: bester aller neun Läufe (und der Läufe mit Zeitvorgabe), danach 3000 mal n Züge mit der Vereinigung (Entfernung 10,
    Quadranten 12, Alpha 8). Bei n = 200 zusätzlich exakt gelöst (eigener Löser auf HiGHS); nur dann heißt der Bezug Optimum.
(4) Lücke = (Länge minus Bezug) geteilt durch Bezug, in Prozent.
(5) Kernbotschaft („eigenes Stück“, wörtlich die Regel des Plans): bei n = 1000, K = 8 verschiebt in mindestens einer Familie ein
    Listenpaar die Lücke im Mittel um mindestens 0,5 Punkte, und mindestens 9 von 10 Karten zeigen in diese Richtung.
    Der Satz „auf Straßennetz und engen Haufen rund 1 % länger als mit Quadranten“ bleibt nur, wenn in BEIDEN Familien das Mittel
    Entfernung minus Quadranten zwischen 0,5 und 1,5 Punkten liegt und mindestens 8 von 10 Karten in diese Richtung zeigen.
    „Gleichverteilt egal“ nur bei Betrag des Mittels unter 0,2; „geclustert wenig“ nur bei Betrag unter 0,5.
(6) Gleiche Zeit: Zeit T = Knotenpreise + Alpha-Werte + Alpha-Suche (1000 mal n Züge). Entfernung und Quadranten laufen in
    derselben Sitzung weiter, bis T um ist (mindestens 1000 mal n Züge); verglichen wird die beste Länge zur Zeit T.
    „Bei gleicher Zeit liegt Quadranten vorn“ darf nur für die Zellen stehen, in denen das Mittel mindestens 0,1 Punkte beträgt
    UND mindestens 9 von 10 Karten in diese Richtung zeigen.
(7) Preset-Karten: je Familie die Karte, deren d = Lücke(Entfernung) minus Lücke(beste andere) bei K = 8 dem Median der zehn
    Karten am nächsten liegt (bei Gleichstand der kleinere Seed). Der Titel richtet sich nach dem Ergebnis.
(8) Zusatz, ändert nichts an (5): Alpha bei n = 1000, K = 8 noch einmal mit Schrittfaktor 5, der Voreinstellung des gemeinsamen
    Moduls (abgestimmt wurde auf den Abstimm-Karten Faktor 12, siehe tools/kdk_abstimmen.py).

Aufruf:
    kdk_make_tables.py messen <n> [Sekundengrenze]   rechnet fehlende Karten und hängt sie an daten/serie_<n>.jsonl an
    kdk_make_tables.py faktor <Faktor>               Zusatz (8) nach daten/alpha_faktor.jsonl
    kdk_make_tables.py --check [--alle] [n ...]      rechnet Stichproben (oder alles Deterministische) nach und vergleicht,
                                                     wahlweise nur für die genannten Größen

Zeiten sind rechnerabhängig und werden von --check nicht geprüft.
"""

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

import numpy as np  # noqa: E402

import kdk_abdeckung as AB  # noqa: E402
import kdk_alpha as AL  # noqa: E402
import kdk_basis as B  # noqa: E402
import kdk_listen as L  # noqa: E402
import kdk_messung as M  # noqa: E402

DATEN = WURZEL / "daten"
GROESSEN = (200, 500, 1000)
SEEDS = tuple(range(100000, 100010))
ZEIT_OPTIMUM = 300.0


def datei(n: int) -> Path:
    return DATEN / f"serie_{n}.jsonl"


def lade(pfad: Path) -> list:
    if not pfad.exists():
        return []
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def abdeckung_und_streichen(k, w, tour, bezug) -> dict:
    """Alles, was nur von Karte, Knotenpreisen und Bezugstour abhängt (deterministisch)."""
    ordnung_a0 = L.ordnung_alpha(AL.alpha_matrix(k.D), k.D)
    fehlend = {art: AB.fehlend_je_k(tour, art, k.orte, k.ordnung_d, w.ordnung_a) for art in L.ARTEN}
    fehlend["alpha_ohne_preise"] = AB.fehlend_je_k(tour, "alpha", k.orte, k.ordnung_d, ordnung_a0)
    bleibt = AB.nachbarn_nach_streichen(w.alpha, w.schranke, bezug)
    gestrichen_in_tour = sum(1 for a, b in AB.tourkanten(list(tour)) if w.schranke + w.alpha[a, b] > bezug + 1e-6)
    return {"fehlend": fehlend, "bleibt_median": float(np.median(bleibt)), "bleibt_max": int(bleibt.max()),
            "gestrichen_in_tour": int(gestrichen_in_tour)}


def rechne(familie: str, n: int, seed: int) -> dict:
    k = M.karte(familie, n, seed)
    w = M.wissen(k)
    laeufe, beste = {}, None

    def merke(r):
        nonlocal beste
        if beste is None or r.laenge < beste.laenge:
            beste = r

    # Reihenfolge: erst Alpha mit K = 8 (bestimmt die Zeitvorgabe), dann die beiden anderen bis zur selben Zeit.
    t0 = time.perf_counter()
    liste_a = M.liste(k, w, "alpha", 8)
    t_liste = {"alpha": time.perf_counter() - t0}
    alpha = M.lauf(k, liste_a)
    laeufe["alpha_8"] = alpha.marken
    merke(alpha)
    gesamt_alpha = w.t_pi + w.t_alpha + alpha.sekunden_budget
    zeit = {"t_pi": round(w.t_pi, 3), "t_alpha": round(w.t_alpha, 3), "T": round(gesamt_alpha, 3),
            "alpha": {"kurve": [[round(t + w.t_pi + w.t_alpha, 3), v] for t, v in alpha.zeitkurve], "bei_T": alpha.laenge,
                      "zuege_bei_T": 1000 * n, "sekunden_budget": round(alpha.sekunden_budget, 3)}}
    for art in ("distanz", "quadrant"):
        t0 = time.perf_counter()
        nachbarn = M.liste(k, None, art, 8)
        t_liste[art] = time.perf_counter() - t0
        r = M.lauf(k, nachbarn, zeit_bis=max(0.0, gesamt_alpha - t_liste[art]))
        laeufe[f"{art}_8"] = r.marken
        merke(r)
        zeit[art] = {"kurve": [[round(t + t_liste[art], 3), v] for t, v in r.zeitkurve], "bei_T": r.bei_zeit,
                     "zuege_bei_T": r.zuege_bei_zeit, "sekunden_budget": round(r.sekunden_budget, 3)}
    for laenge_k in (5, 12):
        for art in L.ARTEN:
            r = M.lauf(k, M.liste(k, w, art, laenge_k))
            laeufe[f"{art}_{laenge_k}"] = r.marken
            merke(r)
    bezug, tour = M.bezugstour(k, w, beste.tour, M.BEZUG_ZUEGE_JE_ORT)
    bewiesen = False
    if n <= 200:
        import kdk_loeser

        t0 = time.perf_counter()
        r = kdk_loeser.loese(k.D, start=(bezug, tour), zeitlimit=ZEIT_OPTIMUM)
        bewiesen = r.bewiesen
        if r.wert is not None and r.wert <= bezug:
            bezug, tour = r.wert, r.tour
        zeit["t_optimum"] = round(time.perf_counter() - t0, 1)
    satz = {"familie": familie, "n": n, "seed": seed, "bezug": int(bezug), "bewiesen": bool(bewiesen), "schranke": int(w.schranke),
            "greedy": int(sum(k.Dl[k.start[i - 1]][k.start[i]] for i in range(n))), "laeufe": laeufe, "zeit": zeit}
    satz.update(abdeckung_und_streichen(k, w, tour, bezug))
    satz["pi"] = [int(v) for v in w.pi]
    satz["tour"] = [int(v) for v in tour]
    return satz


def messen(n: int, grenze: float):
    DATEN.mkdir(exist_ok=True)
    fertig = {(z["familie"], z["seed"]) for z in lade(datei(n))}
    ziel = [(familie, seed) for seed in SEEDS for familie in B.FAMILIEN]
    t0 = time.perf_counter()
    for familie, seed in ziel:
        if (familie, seed) in fertig:
            continue
        if time.perf_counter() - t0 > grenze:
            break
        t1 = time.perf_counter()
        satz = rechne(familie, n, seed)
        with open(datei(n), "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(satz, separators=(",", ":")) + "\n")
        luecken = " ".join(f"{a} {M.luecke(satz['laeufe'][f'{a}_8'][-1], satz['bezug']):.2f}" for a in L.ARTEN)
        print(f"n={n} {familie} {seed}: {time.perf_counter() - t1:.1f} s | {luecken} | bewiesen {satz['bewiesen']}", flush=True)
    print(f"GESAMT: {len(lade(datei(n)))} von {len(ziel)} Karten", flush=True)


def faktor_messen(faktor: float):
    """Zusatz (8): dieselben Karten und derselbe Bezug, nur die Knotenpreise mit einem anderen Schrittfaktor."""
    ziel = DATEN / "alpha_faktor.jsonl"
    fertig = {(z["familie"], z["seed"], z["faktor"]) for z in lade(ziel)}
    serie = lade(datei(1000))
    for satz in serie:
        schluessel = (satz["familie"], satz["seed"], faktor)
        if schluessel in fertig:
            continue
        k = M.karte(satz["familie"], 1000, satz["seed"])
        pi = AL.knotenpreise(k.D, k.orte, faktor=faktor)
        w = M.wissen(k, pi)
        r = M.lauf(k, M.liste(k, w, "alpha", 8))
        bezug = min(satz["bezug"], r.laenge)
        eintrag = {"familie": satz["familie"], "seed": satz["seed"], "faktor": faktor, "schranke": int(w.schranke),
                   "laenge": int(r.laenge), "bezug": int(bezug),
                   "fehlend_alpha": AB.fehlend_je_k(satz["tour"], "alpha", k.orte, k.ordnung_d, w.ordnung_a),
                   "bleibt_median": float(np.median(AB.nachbarn_nach_streichen(w.alpha, w.schranke, satz["bezug"]))),
                   "pi": [int(v) for v in pi]}
        with open(ziel, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(eintrag, separators=(",", ":")) + "\n")
        print(f"Faktor {faktor:g} {satz['familie']} {satz['seed']}: Lücke Alpha {M.luecke(r.laenge, bezug):.2f} %, w {w.schranke} gegen {satz['schranke']}", flush=True)
    print(f"GESAMT: {len([z for z in lade(ziel) if z['faktor'] == faktor])} Karten mit Faktor {faktor:g}")


def pruefe_satz(satz: dict, laeufe: tuple) -> list:
    """Alles Deterministische einer Karte aus Seed und gespeicherten Knotenpreisen nachrechnen. Rückgabe: Abweichungen."""
    k = M.karte(satz["familie"], satz["n"], satz["seed"])
    w = M.wissen(k, satz["pi"])
    funde = []
    name = f"n={satz['n']} {satz['familie']} {satz['seed']}"
    tour = satz["tour"]
    if sorted(tour) != list(range(satz["n"])):
        funde.append(f"{name}: Bezugstour ist keine Tour")
    if sum(k.Dl[tour[i - 1]][tour[i]] for i in range(len(tour))) != satz["bezug"]:
        funde.append(f"{name}: Länge der Bezugstour")
    if w.schranke != satz["schranke"]:
        funde.append(f"{name}: Schranke {w.schranke} gegen {satz['schranke']}")
    if sum(k.Dl[k.start[i - 1]][k.start[i]] for i in range(satz["n"])) != satz["greedy"]:
        funde.append(f"{name}: Greedy-Länge")
    neu = abdeckung_und_streichen(k, w, tour, satz["bezug"])
    for feld, wert in neu.items():
        if satz[feld] != wert:
            funde.append(f"{name}: {feld}")
    for schluessel in laeufe:
        art, laenge_k = schluessel.rsplit("_", 1)
        r = M.lauf(k, M.liste(k, w, art, int(laenge_k)))
        if r.marken != satz["laeufe"][schluessel]:
            funde.append(f"{name}: Lauf {schluessel}")
    if any(min(v) < satz["bezug"] for v in satz["laeufe"].values()):
        funde.append(f"{name}: ein Lauf ist kürzer als der Bezug")
    return funde


def pruefen(alle: bool, groessen: tuple = GROESSEN):
    funde, zahl = [], 0
    for n in groessen:
        serie = lade(datei(n))
        if len(serie) != len(SEEDS) * len(B.FAMILIEN):
            funde.append(f"n={n}: {len(serie)} statt 50 Karten")
        for satz in serie:
            if alle:
                funde += pruefe_satz(satz, tuple(satz["laeufe"]))
                zahl += 1
            elif satz["seed"] == SEEDS[0] and satz["familie"] in ("netz", "cluster_eng"):
                funde += pruefe_satz(satz, ("distanz_8", "quadrant_8", "alpha_8"))
                zahl += 1
    for f in funde:
        print(f)
    print(f"GESAMT: {zahl} Karten nachgerechnet, {len(funde)} Abweichungen")
    sys.exit(1 if funde else 0)


if __name__ == "__main__":
    if "--check" in sys.argv:
        pruefen("--alle" in sys.argv, tuple(int(a) for a in sys.argv[1:] if a.isdigit()) or GROESSEN)
    elif sys.argv[1] == "messen":
        messen(int(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 1e9)
    elif sys.argv[1] == "faktor":
        faktor_messen(float(sys.argv[2]))
    else:
        print(__doc__)
