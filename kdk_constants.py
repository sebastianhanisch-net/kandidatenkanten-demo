"""Konstanten: Regler-Grenzen, Farben, Presets und das Handbeispiel."""

import kdk_basis as B

FAMILIEN = B.FAMILIEN                       # gleich, cluster, cluster_eng, gitter, netz
FAMILIEN_TEXT = {
    "gleich": "gleichverteilt",
    "cluster": "geclustert",
    "cluster_eng": "enge Haufen",
    "gitter": "Gitter mit Rauschen",
    "netz": "Straßennetz",
}
# „auf ...“-Form für Sätze
FAMILIEN_AUF = {
    "gleich": "gleichverteilten Orten",
    "cluster": "geclusterten Orten",
    "cluster_eng": "engen Haufen",
    "gitter": "dem Gitter",
    "netz": "dem Straßennetz",
}

LISTEN_TEXT = {"distanz": "Entfernung", "quadrant": "Quadranten", "alpha": "Alpha-Nähe"}
LISTEN_SATZ = {"distanz": "die Entfernungsliste", "quadrant": "die Quadrantenliste", "alpha": "die Alpha-Liste"}
LISTEN_MIT = {"distanz": "der Entfernungsliste", "quadrant": "der Quadrantenliste", "alpha": "der Alpha-Liste"}
LISTEN_ERKLAERUNG = {
    "distanz": "die K nächsten Orte",
    "quadrant": "aus jedem Himmelsrichtungs-Viertel die bis zu K/4 nächsten (abgerundet), der Rest nach Entfernung",
    "alpha": "die K Orte mit dem kleinsten Alpha-Wert: Um so viel wird der kleinste 1-Baum länger, wenn er diese Kante enthalten muss",
}

# Karten: 200 Orte rechnet die App live, 500 und 1000 Orte kommen vorgerechnet aus der Messreihe (daten/)
N_WERTE = (200, 500, 1000)
N_VORGERECHNET = (500, 1000)
N_KERNBOTSCHAFT = 1000                        # für diese Größe gilt die Kernbotschaft
KARTEN_SEEDS = tuple(range(100000, 100010))   # die zehn Karten der Messreihe je Familie
SEED_MAX, DEFAULT_SEED = 999_999, 35

K_WERTE = (5, 8, 12)                          # Listenlänge der Suchläufe
K_KARTE_MIN, K_KARTE_MAX, K_KARTE_STANDARD = 3, 16, 8     # Regler im Abschnitt „Was steht in der Liste?“

# Suchbudget in Hundertern von „bewerteten Zügen je Ort“ (10 = 1000 mal n)
BUDGET_MIN, BUDGET_MAX = 1, 10

SCHWELLE_EFFEKT = 0.5                         # Prozentpunkte: ab hier meldet das Verdikt einen Effekt der Entfernungsliste
SCHWELLE_ZEIT = 0.1                           # Prozentpunkte im Mittel über die Serie (Experiment „gleiche Zeit“)

COLOR_ART = {"distanz": "#d1495b", "quadrant": "#2e7d6b", "alpha": "#4c6fb1"}
COLOR_KANTE = "rgba(130,130,130,0.45)"
COLOR_TOUR = "rgba(40,40,40,0.85)"
COLOR_TOUR_DUNKEL = "rgba(225,225,225,0.85)"
COLOR_FEHLT = "#e4572e"
COLOR_ORT = "rgba(90,90,90,0.85)"

# Handbeispiel: acht Orte in zwei Haufen (A = 0 bis 3, B = 4 bis 7)
HAND_ORTE = ((0, 0), (0, 12), (14, 1), (13, 13), (61, 1), (62, 13), (75, 0), (76, 12))
HAND_PI = (0, 12, 20, 20, -20, -20, -24, -24)

# Vorgerechnete Karten (n = 1000): Zufalls-Seed nach der Regel „die Serienkarte, deren Abstand Entfernung minus beste andere
# dem Median der zehn Karten am nächsten liegt“ (nachgeprüft in tests/test_presets.py).
PRESET_NETZ = "Straßennetz: Entfernung bleibt hängen"
PRESET_HAUFEN = "Enge Haufen: oft nur wenig"
PRESET_GLEICH = "Gleichverteilt: meist egal"
PRESET_GITTER = "Gitter: egal"
PRESET_LIVE = "Live, 200 Orte: kaum Unterschied"

PRESETS = {
    PRESET_NETZ: {"n": 1000, "familie": "netz", "karte": 100008, "k": 8, "budget": 10},
    PRESET_HAUFEN: {"n": 1000, "familie": "cluster_eng", "karte": 100000, "k": 8, "budget": 10},
    PRESET_GLEICH: {"n": 1000, "familie": "gleich", "karte": 100004, "k": 8, "budget": 10},
    PRESET_GITTER: {"n": 1000, "familie": "gitter", "karte": 100000, "k": 8, "budget": 10},
    PRESET_LIVE: {"n": 200, "familie": "cluster_eng", "seed": DEFAULT_SEED, "k": 8, "budget": 10},
}
PRESET_HELP = {
    PRESET_NETZ: "1000 Orte entlang weniger Strecken, vorgerechnet: Mit der Entfernungsliste endet die Suche weiter weg als mit den beiden anderen.",
    PRESET_HAUFEN: "1000 Orte in acht engen Haufen, vorgerechnet: Auf dieser Karte bleibt der Unterschied unter 0,5 Punkten, auf anderen ist er größer.",
    PRESET_GLEICH: "1000 gleichverteilte Orte, vorgerechnet: Die drei Listen liegen dicht beieinander.",
    PRESET_GITTER: "1000 Orte auf einem leicht verwackelten Gitter, vorgerechnet: Bei gleich viel Suche liegen die drei Listen dicht beieinander.",
    PRESET_LIVE: "200 Orte, wird jetzt gerechnet: Auf dieser Karte liegen die Touren der drei Listen nur rund 0,1 Punkte auseinander.",
}
