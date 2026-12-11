"""Die drei Kandidatenlisten: nach Entfernung, nach Himmelsrichtungs-Vierteln (Quadranten), nach Alpha-Nähe.

Eine Liste ist je Ort eine Reihenfolge von K anderen Orten. Der Kandidatengraph enthält eine Kante, wenn sie in mindestens
einer der beiden Listen steht. Alle Gleichstände sind fest geregelt (Abstand, dann kleinere Nummer)."""

import numpy as np

ARTEN = ("distanz", "quadrant", "alpha")


def ordnung_distanz(D) -> np.ndarray:
    """Je Ort ALLE anderen Orte, nach Abstand sortiert (Gleichstand: kleinere Nummer). Feld n x (n-1)."""
    a = np.array(D, dtype=np.int64)
    n = len(a)
    np.fill_diagonal(a, np.iinfo(np.int64).max)
    return np.argsort(a, axis=1, kind="stable")[:, : n - 1]


def ordnung_alpha(alpha: np.ndarray, D) -> np.ndarray:
    """Je Ort alle anderen Orte, nach Alpha-Wert, bei Gleichstand nach Abstand, dann nach Nummer. Feld n x (n-1)."""
    D = np.asarray(D, dtype=np.int64)
    n = len(D)
    a = np.where(np.isfinite(alpha), alpha, 0).astype(np.int64)
    schluessel = a * (int(D.max()) + 1) + D          # erst alpha, dann Abstand; exakt in ganzen Zahlen
    np.fill_diagonal(schluessel, np.iinfo(np.int64).max)
    return np.argsort(schluessel, axis=1, kind="stable")[:, : n - 1]


def kurzliste(ordnung: np.ndarray, k: int) -> list:
    """Die ersten k Einträge jeder Zeile (Entfernungs- und Alpha-Liste)."""
    return ordnung[:, : max(0, min(k, ordnung.shape[1]))].tolist()


def viertel(orte: np.ndarray, i: int, andere: np.ndarray) -> np.ndarray:
    """Himmelsrichtungs-Viertel (0 bis 3) der Orte `andere` von Ort i aus. Auf der Grenze zählt „nach rechts“ bzw. „nach oben“."""
    return (orte[andere, 0] < orte[i, 0]).astype(int) + 2 * (orte[andere, 1] < orte[i, 1]).astype(int)


def quadrantliste(orte, ordnung: np.ndarray, k: int) -> list:
    """Je Ort: aus jedem Viertel die bis zu k//4 nächsten, den Rest nach Entfernung aufgefüllt; Liste nach Entfernung sortiert."""
    p = np.asarray(orte, dtype=np.int64)
    n = len(p)
    k = max(0, min(k, n - 1))
    je_viertel = k // 4
    ergebnis = []
    for i in range(n):
        reihe = ordnung[i]
        gewaehlt = np.zeros(len(reihe), dtype=bool)
        if je_viertel:
            v = viertel(p, i, reihe)
            for w in range(4):
                gewaehlt[np.flatnonzero(v == w)[:je_viertel]] = True
        fehlt = k - int(gewaehlt.sum())
        if fehlt > 0:
            gewaehlt[np.flatnonzero(~gewaehlt)[:fehlt]] = True
        ergebnis.append(reihe[gewaehlt].tolist())
    return ergebnis


def kandidatengraph(liste) -> list:
    """Alle Kanten (i < j), die in mindestens einer der beiden Listen stehen."""
    return sorted({(i, j) if i < j else (j, i) for i, zeile in enumerate(liste) for j in zeile})


def vereinigung(D, *listen) -> list:
    """Je Ort alle Kandidaten aus allen Listen, ohne Doppelte, nach Abstand sortiert."""
    n = len(listen[0])
    aus = []
    for i in range(n):
        menge = set()
        for liste in listen:
            menge.update(liste[i])
        aus.append(sorted(menge, key=lambda j: (D[i][j], j)))
    return aus
