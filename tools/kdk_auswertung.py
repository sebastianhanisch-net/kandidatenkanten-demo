"""Alle Zahlen der Messreihe als Text (Grundlage für README, App-Texte und Bericht) und die Prüfung der Entscheidungsregeln
aus dem Kopf von kdk_make_tables.py.

Aufruf: kdk_auswertung.py [n ...]      (Ausgabe nach tools/auswertung_ausgabe.txt umleiten)
"""

import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kdk_constants as C  # noqa: E402
import kdk_daten as DA  # noqa: E402
import kdk_evaluation as E  # noqa: E402
import kdk_listen as L  # noqa: E402
import kdk_messung as M  # noqa: E402

PAARE = (("distanz", "quadrant"), ("distanz", "alpha"), ("quadrant", "alpha"))


def regel_stueck(p) -> bool:
    """Regel (5): Mittel mindestens 0,5 Punkte im Betrag und mindestens 9 von 10 Karten in diese Richtung."""
    richtung = p["positiv"] if p["mittel"] > 0 else p["negativ"]
    return abs(p["mittel"]) >= 0.5 and richtung >= 9


def main(groessen=(1000, 500, 200)):
    zahl = 0
    for n in groessen:
        print(f"\n################ n = {n}")
        print("== A) Lücke in % bei K = 8, 1000 Züge je Ort: Mittel (Median)")
        for f in C.FAMILIEN:
            alle = [DA.luecken(z) for z in DA.karten(n, f)]
            print(f"  {f:12s} m={len(alle)} " + "  ".join(
                f"{a} {sum(w[a] for w in alle) / len(alle):.2f} ({statistics.median(w[a] for w in alle):.2f})" for a in L.ARTEN))
        for laenge in (8, 5, 12):
            print(f"== B) gepaarte Differenz (erste minus zweite), K = {laenge}: Mittel (SE) Median | zweite besser / erste besser")
            for f in C.FAMILIEN:
                for a, b in PAARE:
                    p = DA.paar(n, f, a, b, laenge)
                    zahl += 1
                    print(f"  {f:12s} {a:8s}-{b:8s} {p['mittel']:6.2f} ({p['se']:.2f}) Median {p['median']:6.2f} | {p['positiv']} / {p['negativ']}"
                          + ("   <== Regel erfüllt" if laenge == 8 and regel_stueck(p) else ""))
        print("== C) Häufigkeit eines Effekts (Entfernung mindestens 0,5 hinter der besten anderen), K = 8")
        for f in C.FAMILIEN:
            k, m = DA.haeufigkeit_effekt(n, f)
            print(f"  {f:12s} {k} von {m}")
        print("== D) Abdeckung bei K = 8: Anteil % | Karten mit ganzer Tour | nötiges K Median | Karten über 30; kleinster Anteil")
        for f in C.FAMILIEN:
            for art in (*L.ARTEN, "alpha_ohne_preise"):
                d = DA.abdeckung(n, f, art)
                kleinster = min(100.0 * (n - z["fehlend"][art][7]) / n for z in DA.karten(n, f))
                zahl += 1
                print(f"  {f:12s} {art:17s} {d['anteil']:6.2f} | {d['ganz']} von {d['m']} | {d['noetig_median']} | {d['ueber_30']}; min {kleinster:.2f}")
        print("== E) gleiche Zeit, K = 8: Mittel (zweitgenannte minus) und Karten, auf denen die erste kürzer ist")
        for f in C.FAMILIEN:
            for a, b in (("quadrant", "alpha"), ("distanz", "alpha"), ("distanz", "quadrant")):
                d = DA.gleiche_zeit(n, f, a, b)
                zahl += 1
                print(f"  {f:12s} {a}-{b}: {sum(d) / len(d):6.2f}  {a} kürzer {sum(x < -1e-12 for x in d)}, {b} kürzer {sum(x > 1e-12 for x in d)} von {len(d)}")
            print(f"    Verdikt Quadranten gegen Alpha: {E.verdikt_gleiche_zeit(DA.gleiche_zeit(n, f))[1]}")
        t = DA.zeiten_median(n)
        saetze = list(DA.serie(n).values())
        print(f"== F) Zeiten (Median, s): Vorlauf Alpha {t['vorlauf']:.2f}, Alpha-Suche {t['suche']:.2f}; "
              + ", ".join(f"Züge von {a} bis T (Median je Ort) {statistics.median(z['zeit'][a]['zuege_bei_T'] for z in saetze) / n:.0f}" for a in ("distanz", "quadrant")))
        nicht_gitter = [z for z in saetze if z["familie"] != "gitter"]
        print(f"== H) Entfernungsliste K = 8: kleinster Anteil über alle {len(saetze)} Karten "
              f"{min(100.0 * (n - z['fehlend']['distanz'][7]) / n for z in saetze):.2f} %; ganze Tour auf "
              f"{sum(z['fehlend']['distanz'][7] == 0 for z in nicht_gitter)} von {len(nicht_gitter)} Karten ohne Gitter, auf "
              f"{sum(z['fehlend']['distanz'][7] == 0 for z in saetze if z['familie'] == 'gitter')} von 10 Gitterkarten")
        print("   Liste bauen (Median, s): " + ", ".join(
            f"{a} {statistics.median(z['zeit'][a]['kurve'][0][0] for z in saetze):.3f}" for a in ("distanz", "quadrant"))
              + "; gleiche Zeit ungerundet, Quadranten minus Alpha: "
              + ", ".join(f"{f} {sum(DA.gleiche_zeit(n, f)) / 10:.4f}" for f in C.FAMILIEN))
        print("== G) Bezug minus Schranke in % des Bezugs: Mittel je Familie | Streichen: übrige Nachbarn (Median der Karten-Mediane)")
        for f in C.FAMILIEN:
            print(f"  {f:12s} {DA.abstand_schranke(n, f):.2f} | {DA.streichen(n, f)}")
        print(f"  Tourkanten, die die Streichregel fälschlich träfe: {sum(z['gestrichen_in_tour'] for z in saetze)}")
        if n == 200:
            print(f"  bewiesene Optima: {sum(z['bewiesen'] for z in saetze)} von {len(saetze)}; Zeit je Beweis Median "
                  f"{statistics.median(z['zeit']['t_optimum'] for z in saetze):.1f} s, Maximum {max(z['zeit']['t_optimum'] for z in saetze):.1f} s")
    print("\n################ Preset-Karten (n = 1000, Regel: d dem Median am nächsten)")
    for f in C.FAMILIEN:
        seed = DA.preset_karte(f)
        z = DA.karte(1000, f, seed)
        w = DA.luecken(z)
        alle = [DA.effekt(DA.luecken(x)) for x in DA.karten(1000, f)]
        print(f"  {f:12s} Seed {seed}: " + " / ".join(f"{w[a]:.2f}" for a in L.ARTEN)
              + f" | fehlend (Entfernung, K=8) {z['fehlend']['distanz'][7]} | d {DA.effekt(w):.2f}, Median der Serie {statistics.median(alle):.2f}")
    try:
        andere = DA.faktor_serie()
    except FileNotFoundError:
        andere = {}
    if andere:
        faktoren = sorted({k[0] for k in andere})
        for faktor in faktoren:
            print(f"\n################ Zusatz: Alpha mit Schrittfaktor {faktor:g} (n = 1000, K = 8)")
            for f in C.FAMILIEN:
                paare = [(z, andere[(faktor, f, z["seed"])]) for z in DA.karten(1000, f) if (faktor, f, z["seed"]) in andere]
                if not paare:
                    continue
                haupt = [M.luecke(z["laeufe"]["alpha_8"][-1], z["bezug"]) for z, _ in paare]
                alt = [M.luecke(o["laenge"], z["bezug"]) for z, o in paare]
                anteil = [100.0 * (1000 - o["fehlend_alpha"][7]) / 1000 for _, o in paare]
                ganz = sum(o["fehlend_alpha"][7] == 0 for _, o in paare)
                zahl += 1
                print(f"  {f:12s} m={len(paare)} Alpha-Lücke {sum(alt) / len(alt):.2f} (Hauptreihe {sum(haupt) / len(haupt):.2f}); "
                      f"Anteil K=8 {sum(anteil) / len(anteil):.2f} %, ganze Tour {ganz}; Entfernung minus Alpha "
                      f"{sum(M.luecke(z['laeufe']['distanz_8'][-1], z['bezug']) - a for (z, _), a in zip(paare, alt)) / len(alt):.2f}")
    print(f"\nGESAMT: {zahl} Kennzahlen-Zeilen")


if __name__ == "__main__":
    main(tuple(int(x) for x in sys.argv[1:]) or (1000, 500, 200))
