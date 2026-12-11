"""Abdeckung: Welche Kanten einer Tour stehen im Kandidatengraphen? Und welche Kanten darf man beweisbar streichen?

Zwei verschiedene Zahlen: der ANTEIL der Tourkanten im Kandidatengraphen, und ob die GANZE Tour darin liegt."""

import numpy as np

from kdk_listen import kurzliste, quadrantliste

K_MAX_PRUEFEN = 30


def tourkanten(tour) -> list:
    """Die n Kanten einer geschlossenen Tour als (kleinerer Ort, größerer Ort)."""
    return [(a, b) if a < b else (b, a) for a, b in zip(tour, tour[1:] + tour[:1])]


def fehlende_kanten(tour, liste) -> list:
    """Tourkanten, die in keiner der beiden Listen ihrer Enden stehen."""
    mengen = [set(zeile) for zeile in liste]
    return [(a, b) for a, b in tourkanten(list(tour)) if b not in mengen[a] and a not in mengen[b]]


def fehlend_je_k(tour, art: str, orte, ordnung_d, ordnung_a=None, k_max: int = K_MAX_PRUEFEN) -> list:
    """Zahl der fehlenden Tourkanten für K = 1 .. k_max (Index 0 = K 1).

    Entfernung und Alpha: die Liste mit K ist der Anfang der Liste mit K+1, darum genügt der Rang. Quadranten: für jedes K
    neu bauen (die Auswahl ändert sich mit K//4)."""
    n = len(tour)
    k_max = min(k_max, n - 1)
    if art == "quadrant":
        return [len(fehlende_kanten(tour, quadrantliste(orte, ordnung_d, k))) for k in range(1, k_max + 1)]
    ordnung = ordnung_d if art == "distanz" else ordnung_a
    rang = np.zeros((n, n), dtype=np.int64)
    rang[np.arange(n)[:, None], ordnung] = np.arange(1, n)[None, :]
    noetig = np.array([min(rang[a, b], rang[b, a]) for a, b in tourkanten(list(tour))])
    return [int((noetig > k).sum()) for k in range(1, k_max + 1)]


def ab_k(bedingung: list):
    """Kleinstes K (ab 1), von dem an die Bedingung für alle größeren geprüften K gilt; None, wenn am Ende nicht erfüllt."""
    ab = None
    for k, gilt in enumerate(bedingung, start=1):
        if not gilt:
            ab = None
        elif ab is None:
            ab = k
    return ab


def schwellen(fehlend: list, n: int):
    """(K, ab dem mindestens 99 % der Tourkanten drin sind; K, ab dem die ganze Tour drin ist). None = bis zum Ende nicht."""
    a99 = ab_k([100 * (n - f) >= 99 * n for f in fehlend])
    ganz = ab_k([f == 0 for f in fehlend])
    return a99, ganz


def bleibende_kanten(alpha: np.ndarray, schranke: float, obere: float) -> np.ndarray:
    """Wahrheitsmatrix der Kanten, die man NICHT streichen darf: w(pi) + alpha(i,j) <= Länge einer bekannten Tour.

    Jede Rundreise mit der Kante (i, j) ist mindestens w(pi) + alpha(i, j) lang. Ist das mehr als `obere`, liegt die Kante in
    keiner Tour, die höchstens so lang ist."""
    bleibt = schranke + alpha <= obere + 1e-6
    np.fill_diagonal(bleibt, False)
    return bleibt


def nachbarn_nach_streichen(alpha: np.ndarray, schranke: float, obere: float) -> np.ndarray:
    """Je Ort die Zahl der Nachbarn, die nach dem Streichen bleiben."""
    return bleibende_kanten(alpha, schranke, obere).sum(axis=1)


def liste_fuer(art: str, k: int, orte, ordnung_d, ordnung_a=None) -> list:
    """Die Kandidatenliste der gewünschten Art mit K Einträgen je Ort."""
    if art == "distanz":
        return kurzliste(ordnung_d, k)
    if art == "quadrant":
        return quadrantliste(orte, ordnung_d, k)
    if art == "alpha":
        return kurzliste(ordnung_a, k)
    raise ValueError(f"unbekannte Liste: {art}")
