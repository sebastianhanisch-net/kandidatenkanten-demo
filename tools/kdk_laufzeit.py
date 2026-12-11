"""Rechenzeit je Klick auf diesem Rechner messen (kein Test hängt daran). Die Cloud ist etwa zwei- bis dreimal langsamer.

Zwei Messungen: (1) die Rechnung bzw. das Laden einer Karte, (2) ein ganzer Skriptlauf der App im Streamlit-AppTest nach dem
Wechsel auf eine noch nicht geladene Karte (ohne das Zeichnen im Browser).

Aufruf: kdk_laufzeit.py     (Ausgabe nach tools/laufzeit_ausgabe.txt umleiten)
"""

import sys
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from streamlit.testing.v1 import AppTest  # noqa: E402

import kdk_ansicht as AN  # noqa: E402
import kdk_constants as C  # noqa: E402
import kdk_messung as M  # noqa: E402


def stoppe(f):
    t0 = time.perf_counter()
    ergebnis = f()
    return ergebnis, time.perf_counter() - t0


def rechnung() -> int:
    zahl = 0
    print("(1) Rechnung bzw. Laden einer Karte")
    for familie in C.FAMILIEN:
        basis, t_basis = stoppe(lambda: M.live_basis(familie, 200, 35))
        _, t_ansicht = stoppe(lambda: AN.aus_live(basis, M.live_laeufe(basis, 8)))
        _, t_k = stoppe(lambda: AN.aus_live(basis, M.live_laeufe(basis, 12)))
        zahl += 1
        print(f"n=200  {familie:11s}: neue Karte rechnen {t_basis + t_ansicht:4.1f} s (davon Knotenpreise {basis.wissen.t_pi:.1f} s), "
              f"anderes K {t_k:4.1f} s", flush=True)
    for n in C.N_VORGERECHNET:
        for familie in C.FAMILIEN:
            _, t = stoppe(lambda: AN.vorgerechnet(n, familie, 100000, 8))
            zahl += 1
            print(f"n={n:<4d} {familie:11s}: vorgerechnete Karte laden {t:4.1f} s", flush=True)
    return zahl


def ganze_klicks() -> int:
    print("(2) Ganzer Skriptlauf der App nach dem Wechsel auf eine neue Karte (AppTest)")
    at = AppTest.from_file(str(WURZEL / "app.py"), default_timeout=300)
    _, t = stoppe(at.run)
    print(f"erster Aufruf (n=1000, Straßennetz): {t:4.1f} s", flush=True)
    zahl = 1
    for n in (500, 1000, 200):
        _, t = stoppe(at.sidebar.radio(key="kdk_n").set_value(n).run)
        zeiten = [t]
        for familie in [f for f in C.FAMILIEN if f != "netz"]:
            _, t = stoppe(at.sidebar.selectbox(key="kdk_familie").set_value(familie).run)
            zeiten.append(t)
        assert not at.exception, [str(e) for e in at.exception]
        at.sidebar.selectbox(key="kdk_familie").set_value("netz").run()
        zahl += len(zeiten)
        print(f"n={n:<4d}: {len(zeiten)} Wechsel auf eine neue Karte, {min(zeiten):4.1f} bis {max(zeiten):4.1f} s", flush=True)
    return zahl


if __name__ == "__main__":
    gesamt = rechnung() + ganze_klicks()
    print(f"GESAMT: {gesamt} Messungen")
