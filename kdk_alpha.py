"""Alpha-Nähe nach Helsgaun: wie viel länger wird der kleinste 1-Baum, wenn er eine bestimmte Kante enthalten muss?

1-Baum: ein Spannbaum auf allen Orten außer einem Sonderort (hier Ort 0) plus dessen zwei billigste Kanten. Mit Knotenpreisen pi
kostet die Kante (i, j) d_ij + pi_i + pi_j. alpha(i, j) = (kleinster 1-Baum, der (i, j) enthält) minus (kleinster 1-Baum).

Der 1-Baum und der Subgradient kommen aus `kdk_baum` (Kopie des gemeinsamen Moduls der Linie); hier stehen nur die Abstände als
numpy-Matrix, die Voreinstellung der Knotenpreise, die Alpha-Werte und der erzwungene 1-Baum (für das Handbeispiel).
"""

import numpy as np

import kdk_baum as T
from kdk_listen import ordnung_distanz, quadrantliste

# Knotenpreise: abgestimmt auf Zufalls-Seeds ab 9000 mit tools/kdk_abstimmen.py (Regel im Kopf der Datei, Ausgaben
# tools/abstimmung_ausgabe.txt und tools/abstimmung_nachtrag.txt). Die Zahlen der README gelten für genau diese Einstellung.
SCHRITTE = 3000
SCHRITTFAKTOR = 12.0
NACHBARN_DUENN = 10     # nächste Nachbarn im dünnen Graphen des Subgradienten
QUADRANTEN_DUENN = 20   # dazu eine Quadrantenliste dieser Länge (5 je Viertel)


def abstandsmatrix(orte) -> np.ndarray:
    """Wie `kdk_basis.abstand` (euklidisch, aufgerundet), nur auf einmal für alle Paare: int64-Matrix."""
    p = np.asarray(orte, dtype=np.int64)
    d2 = (p[:, None, 0] - p[None, :, 0]) ** 2 + (p[:, None, 1] - p[None, :, 1]) ** 2
    r = np.sqrt(d2.astype(float)).astype(np.int64)
    r -= r * r > d2                      # sqrt kann um eins zu groß sein ...
    r += (r + 1) * (r + 1) <= d2         # ... oder zu klein
    return r + (r * r < d2)              # aufrunden


def duenner_graph(D: np.ndarray, orte) -> list:
    """Kantenmenge für den Subgradienten: 10 Nächste, eine Quadrantenliste mit 20, ein Spannbaum (sichert den Zusammenhang)."""
    ordnung = ordnung_distanz(D)
    quadranten = quadrantliste(orte, ordnung, QUADRANTEN_DUENN)
    zusatz = [(i, j) for i, zeile in enumerate(quadranten) for j in zeile]
    return T.duenner_graph(D, NACHBARN_DUENN, zusatz=zusatz)


def knotenpreise(D: np.ndarray, orte, schritte: int = SCHRITTE, faktor: float = SCHRITTFAKTOR) -> np.ndarray:
    """Knotenpreise per Subgradient auf dem dünnen Graphen, auf ganze Zahlen gerundet (dann sind alle Alpha-Werte exakt)."""
    lauf = T.subgradient(D, schritte, par=faktor, kanten=duenner_graph(D, orte))
    return np.rint(lauf.pi).astype(np.int64)


def schranke(D: np.ndarray, pi=None) -> int:
    """Wert w(pi) des kleinsten 1-Baums auf ALLEN Kanten: eine untere Schranke für jede Rundreise (bei ganzem pi ganzzahlig)."""
    return int(round(T.einsbaum(D, pi).schranke))


def alpha_matrix(D: np.ndarray, pi=None) -> np.ndarray:
    """alpha(i, j) für alle Paare (float, ganzzahlige Werte bei ganzem pi; Diagonale unendlich), Sonderort 0.

    Kante ohne den Sonderort: neue Kante rein, die längste Kante auf dem Baumweg von i nach j raus.
    Kante am Sonderort: sie ersetzt die teurere seiner zwei gewählten Kanten."""
    D = np.asarray(D)
    n = len(D)
    pi = np.zeros(n) if pi is None else np.asarray(pi, dtype=float)
    C = D.astype(float) + pi[:, None] + pi[None, :]
    baum = T.einsbaum(D, pi)
    reihen = np.asarray(baum.reihenfolge)
    beta = np.full((n, n), -np.inf)              # beta[i, j] = längste Kante auf dem Baumweg von i nach j
    for m in range(1, len(reihen)):              # in der Reihenfolge von Prim: der Vorgänger ist schon da
        j = reihen[m]
        p = baum.eltern[j]
        schon = reihen[:m]
        werte = np.maximum(beta[p, schon], C[j, p])
        beta[j, schon] = werte
        beta[schon, j] = werte
    alpha = C - beta
    zeile = C[0].copy()
    zeile[0] = np.inf
    zweite = np.partition(zeile, 1)[1]
    am_sonderort = np.maximum(C[0] - zweite, 0.0)
    alpha[0, :] = am_sonderort
    alpha[:, 0] = am_sonderort
    np.fill_diagonal(alpha, np.inf)
    return alpha


def _baumweg(kanten, von: int, nach: int) -> list:
    """Kanten auf dem Weg von `von` nach `nach` in einem Baum."""
    nachbarn = {}
    for a, b in kanten:
        nachbarn.setdefault(a, []).append(b)
        nachbarn.setdefault(b, []).append(a)
    herkunft = {von: None}
    stapel = [von]
    while stapel:
        v = stapel.pop()
        for w in nachbarn.get(v, []):
            if w not in herkunft:
                herkunft[w] = v
                stapel.append(w)
    weg = []
    v = nach
    while herkunft[v] is not None:
        weg.append((herkunft[v], v))
        v = herkunft[v]
    return weg


def erzwungener_einsbaum(D, pi, kante):
    """Kleinster 1-Baum, der `kante` enthalten muss. Rückgabe: (Kantenliste, entfernte Kante oder None, alpha).

    Entfernt wird nichts, wenn die Kante schon im kleinsten 1-Baum liegt (alpha = 0)."""
    D = np.asarray(D)
    n = len(D)
    pi = np.zeros(n) if pi is None else np.asarray(pi, dtype=float)

    def kosten(e):
        return float(D[e[0], e[1]] + pi[e[0]] + pi[e[1]])

    baum = T.einsbaum(D, pi)
    kanten = [(min(a, b), max(a, b)) for a, b in baum.kanten]
    i, j = min(kante), max(kante)
    if (i, j) in kanten:
        return kanten, None, 0.0
    if i == 0:                                           # Kante am Sonderort: die teurere der beiden weicht
        am_sonderort = [e for e in kanten if e[0] == 0]
        raus = max(am_sonderort, key=lambda e: (kosten(e), e))
    else:                                                # sonst: die teuerste Kante auf dem Baumweg weicht
        innen = [e for e in kanten if e[0] != 0]
        weg = [(min(a, b), max(a, b)) for a, b in _baumweg(innen, i, j)]
        raus = max(weg, key=lambda e: (kosten(e), e))
    neu = [e for e in kanten if e != raus] + [(i, j)]
    return neu, raus, kosten((i, j)) - kosten(raus)
