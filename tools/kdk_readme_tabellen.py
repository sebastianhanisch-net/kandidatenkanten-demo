"""Die Tabellen der README aus der Messreihe einsetzen: alles zwischen <!-- T:name --> und <!-- /T --> wird neu erzeugt.

Aufruf: kdk_readme_tabellen.py            (schreibt README.md)
        kdk_readme_tabellen.py --check    (Exit 1, wenn die README abweicht)
"""

import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import kdk_texts as TX  # noqa: E402

TABELLEN = {
    "luecken_1000": lambda: TX.tabelle_luecken(1000, 8),
    "luecken_500": lambda: TX.tabelle_luecken(500, 8),
    "luecken_200": lambda: TX.tabelle_luecken(200, 8),
    "effekt_karten": TX.tabelle_haeufigkeit,
    "abdeckung_1000": lambda: TX.tabelle_abdeckung_alle(1000),
    "zeit_1000": lambda: TX.tabelle_zeit(1000),
    "streichen_1000": lambda: TX.tabelle_streichen(1000),
    "streichen_200": lambda: TX.tabelle_streichen(200),
    "annahmen": lambda: TX.ANNAHMEN.strip(),
}
MUSTER = re.compile(r"(<!-- T:(\w+) -->\n).*?(<!-- /T -->)", re.S)


def eingesetzt(text: str) -> str:
    return MUSTER.sub(lambda m: m.group(1) + TABELLEN[m.group(2)]() + "\n" + m.group(3), text)


if __name__ == "__main__":
    pfad = WURZEL / "README.md"
    alt = pfad.read_text(encoding="utf-8")
    neu = eingesetzt(alt)
    if "--check" in sys.argv:
        print("README-Tabellen aktuell" if neu == alt else "README-Tabellen veraltet")
        sys.exit(0 if neu == alt else 1)
    pfad.write_text(neu, encoding="utf-8", newline="\n")
    print(f"GESAMT: {len(MUSTER.findall(neu))} Tabellen eingesetzt")
