"""Die eingefrorene Messreihe laden und zusammenfassen (erzeugt von tools/kdk_make_tables.py).

Je n (200, 500, 1000) eine Datei mit 50 Karten: fünf Familien, Zufalls-Seeds 100000 bis 100009. Alle Zusammenfassungen,
die App und README nennen, werden hier aus den einzelnen Karten gerechnet."""

import json
import statistics
from functools import lru_cache
from pathlib import Path

import kdk_constants as C
import kdk_listen as L
import kdk_messung as M

DATEN = Path(__file__).resolve().parent / "daten"


def _zeilen(pfad: Path) -> list:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


@lru_cache(maxsize=None)
def serie(n: int) -> dict:
    """{(Familie, Zufalls-Seed): Datensatz} für Karten mit n Orten."""
    return {(z["familie"], z["seed"]): z for z in _zeilen(DATEN / f"serie_{n}.jsonl")}


@lru_cache(maxsize=None)
def faktor_serie() -> dict:
    """{(Faktor, Familie, Zufalls-Seed): Datensatz}: Alpha mit anderem Schrittfaktor (n = 1000)."""
    return {(z["faktor"], z["familie"], z["seed"]): z for z in _zeilen(DATEN / "alpha_faktor.jsonl")}


def karte(n: int, familie: str, seed: int) -> dict:
    return serie(n)[(familie, seed)]


def karten(n: int, familie: str) -> list:
    """Die zehn Karten einer Zelle, nach Zufalls-Seed sortiert."""
    return [z for (f, _), z in sorted(serie(n).items()) if f == familie]


def marke_index(budget: int) -> int:
    """Index in den Zwischenständen zum Budget `budget` (in Hunderten von Zügen je Ort)."""
    return M.MARKEN.index(100 * budget)


def luecken(satz: dict, laenge_k: int = 8, budget: int = 10) -> dict:
    """Lücke je Liste (Prozent über dem Bezug) auf einer Karte der Messreihe."""
    i = marke_index(budget)
    return {art: M.luecke(satz["laeufe"][f"{art}_{laenge_k}"][i], satz["bezug"]) for art in L.ARTEN}


def effekt(werte: dict) -> float:
    """d = Lücke der Entfernungsliste minus Lücke der besten anderen (positiv: Entfernung schlechter)."""
    return werte["distanz"] - min(werte["quadrant"], werte["alpha"])


def paar(n: int, familie: str, a: str, b: str, laenge_k: int = 8, budget: int = 10) -> dict:
    """Gepaarter Vergleich Liste a minus Liste b über die zehn Karten (positiv: b ist besser)."""
    d = []
    for z in karten(n, familie):
        w = luecken(z, laenge_k, budget)
        d.append(w[a] - w[b])
    mittel = sum(d) / len(d)
    return {"mittel": mittel, "median": statistics.median(d), "se": statistics.stdev(d) / len(d) ** 0.5, "m": len(d),
            "positiv": sum(x > 1e-12 for x in d), "negativ": sum(x < -1e-12 for x in d), "werte": d}


def mittlere_luecken(n: int, familie: str, laenge_k: int = 8, budget: int = 10) -> dict:
    alle = [luecken(z, laenge_k, budget) for z in karten(n, familie)]
    return {art: sum(w[art] for w in alle) / len(alle) for art in L.ARTEN}


def haeufigkeit_effekt(n: int, familie: str, laenge_k: int = 8, budget: int = 10) -> tuple:
    """(Karten, auf denen die Entfernungsliste mindestens 0,5 Punkte hinter der besten anderen liegt; Zahl der Karten)."""
    alle = [effekt(luecken(z, laenge_k, budget)) for z in karten(n, familie)]
    return sum(round(d, 2) >= C.SCHWELLE_EFFEKT for d in alle), len(alle)


def abdeckung(n: int, familie: str, art: str, laenge_k: int = 8) -> dict:
    """Über zehn Karten: mittlerer Anteil der Tourkanten bei K, Karten mit ganzer Tour, nötiges K (Median; 31 = über 30)."""
    karten_ = karten(n, familie)
    anteile = [100.0 * (n - z["fehlend"][art][laenge_k - 1]) / n for z in karten_]
    ganz = sum(z["fehlend"][art][laenge_k - 1] == 0 for z in karten_)
    noetig = []
    for z in karten_:
        f = z["fehlend"][art]
        ab = next((k for k in range(1, len(f) + 1) if all(x == 0 for x in f[k - 1:])), None)
        noetig.append(len(f) + 1 if ab is None else ab)
    return {"anteil": sum(anteile) / len(anteile), "ganz": ganz, "m": len(karten_), "noetig_median": statistics.median(noetig),
            "ueber_30": sum(x > 30 for x in noetig)}


def gleiche_zeit(n: int, familie: str, a: str = "quadrant", b: str = "alpha") -> list:
    """Je Karte: Lücke(a) minus Lücke(b) zur selben Zeit (negativ: a ist besser)."""
    return [M.luecke(z["zeit"][a]["bei_T"], z["bezug"]) - M.luecke(z["zeit"][b]["bei_T"], z["bezug"]) for z in karten(n, familie)]


def zeiten_median(n: int) -> dict:
    """Median-Sekunden über alle 50 Karten (rechnerabhängig, nur zur Einordnung)."""
    alle = list(serie(n).values())
    return {"vorlauf": statistics.median(z["zeit"]["t_pi"] + z["zeit"]["t_alpha"] for z in alle),
            "suche": statistics.median(z["zeit"]["alpha"]["sekunden_budget"] for z in alle)}


def streichen(n: int, familie: str) -> float:
    """Median über die zehn Karten des Medians der bleibenden Nachbarn je Ort."""
    return statistics.median(z["bleibt_median"] for z in karten(n, familie))


def abstand_schranke(n: int, familie: str) -> float:
    """Mittlerer Abstand zwischen Bezugstour und 1-Baum-Schranke in Prozent der Bezugstour."""
    k = karten(n, familie)
    return sum(100.0 * (z["bezug"] - z["schranke"]) / z["bezug"] for z in k) / len(k)


def preset_karte(familie: str, n: int = 1000) -> int:
    """Regel der Preset-Karten: Effekt dem Median der zehn Karten am nächsten (Gleichstand: kleinerer Seed)."""
    werte = [(z["seed"], effekt(luecken(z))) for z in karten(n, familie)]
    mitte = statistics.median(d for _, d in werte)
    return min(werte, key=lambda s: (round(abs(s[1] - mitte), 9), s[0]))[0]
