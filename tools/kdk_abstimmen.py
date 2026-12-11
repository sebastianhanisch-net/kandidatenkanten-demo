"""Schrittfaktor des Subgradienten für die Knotenpreise abstimmen (und prüfen, was ein längerer Aufstieg bringt).

REGEL, vor dem ersten Lauf geschrieben:
  * Nur Abstimm-Karten (Zufalls-Seeds 9000 bis 9002, alle fünf Familien), n = 200, 500, 1000. Nie die Mess-Karten (ab 100000).
  * Verglichen: Faktor 3, 5 (Voreinstellung des gemeinsamen Moduls), 8 (Vormessung), 12, je 3000 Schritte auf demselben dünnen Graphen.
  * Maß: der volle 1-Baum-Wert w(pi) mit gerundetem pi (größer = bessere untere Schranke). Je Karte der Rückstand auf den besten
    der vier Faktoren in Prozent, je n gemittelt über alle Karten.
  * Gewählt wird EIN Faktor für alle n: der mit dem kleinsten Mittel über die drei n. Liegt 5 höchstens 0,05 Prozentpunkte
    dahinter, wird 5 genommen (Voreinstellung der Linie).
  * Zusatz (Z5b des Plans), ändert die Wahl nicht: auf Seed 9000 bei n = 1000 mit dem gewählten Faktor 10000 statt 3000 Schritte.

NACHTRAG, geschrieben nach dem ersten Lauf und VOR dem ersten Mess-Lauf: Der beste Faktor lag am Rand des Rasters (12; Mittel
0,037 %, Faktor 8: 0,112 %, Faktor 5: 0,217 %, damit greift auch die Ausnahme für 5 nicht). Darum ein zweites Raster 12, 16, 24,
32, 48 auf denselben Abstimm-Karten, gleiches Maß, gewählt wird das kleinste Mittel über die drei n. Liegt es wieder am Rand (48),
bleibt es dabei und der Bericht nennt das als offenen Punkt.

Aufruf: kdk_abstimmen.py            erstes Raster   (Ausgabe nach tools/abstimmung_ausgabe.txt umleiten)
        kdk_abstimmen.py nachtrag   zweites Raster  (Ausgabe nach tools/abstimmung_nachtrag.txt umleiten)
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kdk_alpha as AL  # noqa: E402
import kdk_basis as B  # noqa: E402
import kdk_baum as T  # noqa: E402

FAKTOREN = (3.0, 5.0, 8.0, 12.0)
SEEDS = (9000, 9001, 9002)
GROESSEN = (200, 500, 1000)


def main(nachtrag: bool = False):
    FAKTOREN = (12.0, 16.0, 24.0, 32.0, 48.0) if nachtrag else globals()["FAKTOREN"]
    mittel = {}
    pruefungen = 0
    for n in GROESSEN:
        rueckstand = {f: [] for f in FAKTOREN}
        for familie in B.FAMILIEN:
            for seed in SEEDS:
                orte = B.punkte(familie, n, seed)
                D = AL.abstandsmatrix(orte)
                werte = {}
                for f in FAKTOREN:
                    t0 = time.perf_counter()
                    pi = AL.knotenpreise(D, orte, faktor=f)
                    werte[f] = AL.schranke(D, pi)
                    pruefungen += 1
                    print(f"n={n} {familie:11s} Seed {seed} Faktor {f:4.1f}: w = {werte[f]}  ({time.perf_counter() - t0:.1f} s)", flush=True)
                bester = max(werte.values())
                for f in FAKTOREN:
                    rueckstand[f].append(100.0 * (bester - werte[f]) / bester)
        for f in FAKTOREN:
            mittel[(n, f)] = sum(rueckstand[f]) / len(rueckstand[f])
        print(f"== n={n}: mittlerer Rückstand in %: " + ", ".join(f"Faktor {f:g}: {mittel[(n, f)]:.3f}" for f in FAKTOREN), flush=True)
    gesamt = {f: sum(mittel[(n, f)] for n in GROESSEN) / len(GROESSEN) for f in FAKTOREN}
    bester = min(gesamt, key=gesamt.get)
    gewaehlt = 5.0 if 5.0 in gesamt and gesamt[5.0] - gesamt[bester] <= 0.05 else bester
    print("Mittel über n: " + ", ".join(f"Faktor {f:g}: {gesamt[f]:.3f} %" for f in FAKTOREN))
    print(f"GEWÄHLT: Faktor {gewaehlt:g}")
    print("== längerer Aufstieg (Seed 9000, n = 1000, gewählter Faktor)")
    for familie in B.FAMILIEN:
        orte = B.punkte(familie, 1000, 9000)
        D = AL.abstandsmatrix(orte)
        graph = AL.duenner_graph(D, orte)
        kurz = AL.schranke(D, AL.knotenpreise(D, orte, 3000, gewaehlt))
        lang_pi = T.subgradient(D, 10000, par=gewaehlt, kanten=graph).pi
        lang = AL.schranke(D, lang_pi.round())
        pruefungen += 1
        print(f"{familie:11s}: 3000 Schritte w = {kurz}, 10000 Schritte w = {lang}, Zuwachs {100.0 * (lang - kurz) / kurz:+.3f} %", flush=True)
    print(f"GESAMT: {pruefungen} Läufe")


if __name__ == "__main__":
    main("nachtrag" in sys.argv[1:])
