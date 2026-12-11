"""Zweites Verfahren für die als bewiesen gespeicherten Optima bei 200 Orten: CP-SAT (OR-Tools) statt des eigenen Lösers.

Gesucht wird nur auf den Kanten, die die Streichregel übrig lässt (w(pi) + alpha <= Bezug). Jede Tour, die höchstens so lang ist wie
der Bezug, benutzt nur diese Kanten; findet CP-SAT dort als bewiesenes Minimum genau den Bezug, ist der Bezug das Optimum.
Die Streichregel selbst prüft tests/test_oracle_kandidatenkanten.py durch Aufzählung.

Braucht ortools (nicht in requirements: einmalige Gegenprobe, kein Teil von App oder Tests).

Aufruf: kdk_gegenprobe.py [Sekunden je Karte]     (Ausgabe nach tools/gegenprobe_ausgabe.txt umleiten)
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ortools.sat.python import cp_model  # noqa: E402

import kdk_abdeckung as AB  # noqa: E402
import kdk_daten as DA  # noqa: E402
import kdk_messung as M  # noqa: E402


def pruefe(satz: dict, sekunden: float):
    k = M.karte(satz["familie"], satz["n"], satz["seed"])
    w = M.wissen(k, satz["pi"])
    bleibt = AB.bleibende_kanten(w.alpha, w.schranke, satz["bezug"])
    n = satz["n"]
    modell = cp_model.CpModel()
    x, bogen = {}, []
    for i in range(n):
        for j in range(n):
            if i != j and bleibt[i, j]:
                x[i, j] = modell.NewBoolVar(f"x{i}_{j}")
                bogen.append((i, j, x[i, j]))
    modell.AddCircuit(bogen)
    modell.Minimize(sum(k.Dl[i][j] * v for (i, j), v in x.items()))
    tour = satz["tour"]
    benutzt = {(tour[t - 1], tour[t]) for t in range(n)}
    for kante, v in x.items():
        modell.AddHint(v, kante in benutzt)
    loeser = cp_model.CpSolver()
    loeser.parameters.num_workers = 1
    loeser.parameters.linearization_level = 2
    loeser.parameters.max_time_in_seconds = sekunden
    status = loeser.Solve(modell)
    wert = int(round(loeser.ObjectiveValue())) if status in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None
    schranke = loeser.BestObjectiveBound()
    return status == cp_model.OPTIMAL, wert, schranke, len(x) // 2


def main(sekunden: float):
    bestaetigt, offen, fehler, zahl = 0, 0, 0, 0
    for (familie, seed), satz in sorted(DA.serie(200).items()):
        if not satz["bewiesen"]:
            continue
        zahl += 1
        t0 = time.perf_counter()
        optimal, wert, schranke, kanten = pruefe(satz, sekunden)
        if (wert is not None and wert < satz["bezug"]) or (optimal and wert != satz["bezug"]) or schranke > satz["bezug"] + 0.5:
            fehler += 1
            urteil = "WIDERSPRUCH"
        elif optimal:
            bestaetigt += 1
            urteil = "bestätigt"
        else:
            offen += 1
            urteil = f"offen (CP-SAT-Schranke {schranke:.0f})"
        print(f"{familie:11s} {seed}: Bezug {satz['bezug']}, CP-SAT {wert}, {kanten} Kanten, {time.perf_counter() - t0:.1f} s: {urteil}", flush=True)
    print(f"bestätigt {bestaetigt}, in der Zeit nicht bewiesen {offen}, Widersprüche {fehler}")
    print(f"GESAMT: {zahl} Prüfungen, {fehler} Fehler")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 20.0)
