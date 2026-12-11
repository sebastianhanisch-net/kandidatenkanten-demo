"""Die Verdikte als reine Funktionen: jede Schwelle von beiden Seiten, Gleichstände und der Fall „kein Effekt“."""

import pytest

import kdk_evaluation as E


def luecken(d, q, a):
    return {"distanz": d, "quadrant": q, "alpha": a}


def test_deutsche_zahlen():
    assert E.zahl(1.234) == "1,23" and E.zahl(-0.001) == "0,00" and E.zahl(99.0, 1) == "99,0" and E.zahl(7, 0) == "7"
    assert E.ganz(1000) == "1.000" and E.ganz(200) == "200"


@pytest.mark.parametrize("werte,art,teil", [
    (luecken(1.83, 0.02, 0.00), "warning", "**1,83 Punkte weiter weg** als die Alpha-Liste"),
    (luecken(1.00, 0.30, 0.40), "warning", "**0,70 Punkte weiter weg** als die Quadrantenliste"),
    (luecken(1.00, 0.20, 0.20), "warning", "als die beiden anderen Listen"),
    (luecken(0.50, 0.00, 0.30), "warning", "**0,50 Punkte"),
    (luecken(0.49, 0.00, 0.30), "success", "weniger als 0,5 Punkte"),
    (luecken(0.00, 0.00, 0.00), "success", "weniger als 0,5 Punkte"),
    (luecken(0.00, 0.49, 0.80), "success", "weniger als 0,5 Punkte"),
    (luecken(0.00, 0.50, 0.80), "info", "**0,50 Punkte besser** als beide anderen"),
    (luecken(0.10, 1.40, 0.90), "info", "**0,80 Punkte besser**"),
    (luecken(0.60, 0.00, 2.00), "warning", "als die Quadrantenliste"),    # eine andere ist schlechter als Entfernung
])
def test_verdikt_suche(werte, art, teil):
    bekommen, text = E.verdikt_suche(werte)
    assert bekommen == art and teil in text


def test_verdikt_suche_rundet_wie_die_anzeige():
    """Angezeigt werden zwei Stellen; 0,499 wird zu 0,50 und gilt dann auch als Effekt."""
    assert E.verdikt_suche(luecken(0.499, 0.0, 0.0))[0] == "warning"
    assert E.verdikt_suche(luecken(0.494, 0.0, 0.0))[0] == "success"


@pytest.mark.parametrize("fehlt,art,teil", [
    (0, "success", "**Alle 1.000 Kanten**"),
    (1, "warning", "99,9 % der Tourkanten stehen in der Liste, **1 fehlt**"),
    (17, "warning", "98,3 % der Tourkanten stehen in der Liste, **17 fehlen**"),
])
def test_verdikt_liste(fehlt, art, teil):
    bekommen, text = E.verdikt_liste("distanz", 8, 1000, fehlt)
    assert bekommen == art and teil in text
    assert ("nicht** drin" in text) == (fehlt > 0)


@pytest.mark.parametrize("a99,voll,art,teil", [
    (6, 11, "info", "Ab K = 6 sind 99 % der Kanten drin, die ganze Tour **erst ab K = 11**."),
    (4, 4, "success", "Ab K = 4 sind 99 % und zugleich die ganze Tour drin."),
    (7, None, "warning", "die ganze Tour auch mit K = 30 nicht."),
    (None, None, "warning", "keine 99 %"),
])
def test_verdikt_laenge(a99, voll, art, teil):
    bekommen, text = E.verdikt_laenge("alpha", a99, voll)
    assert bekommen == art and teil in text and text.startswith("Alpha-Nähe:")


def test_verdikt_gleiche_zeit_kein_unterschied():
    art, text = E.verdikt_gleiche_zeit([0.09, -0.09, 0.0, 0.05])
    assert art == "info" and "kein nennenswerter Unterschied" in text
    assert E.verdikt_gleiche_zeit([0.0] * 10)[0] == "info"


@pytest.mark.parametrize("vorzeichen,wer", [(-1, "die Quadrantenliste"), (1, "die Alpha-Liste")])
def test_verdikt_gleiche_zeit_verlaesslich_ab_neun_von_zehn(vorzeichen, wer):
    neun = [vorzeichen * 0.5] * 9 + [-vorzeichen * 0.1]
    art, text = E.verdikt_gleiche_zeit(neun)
    assert art == "success" and f"**{wer} vorn**" in text and "(9 von 10 Karten)" in text
    acht = [vorzeichen * 0.5] * 8 + [-vorzeichen * 0.1] * 2
    art, text = E.verdikt_gleiche_zeit(acht)
    assert art == "warning" and f"für {wer}" in text and "nur auf 8 von 10" in text and "nicht verlässlich" in text


def test_verdikt_gleiche_zeit_genau_an_der_schwelle_ist_nicht_gruen():
    art, text = E.verdikt_gleiche_zeit([-0.1] * 10)
    assert art == "info" and "**die Quadrantenliste vorn**" in text and "genau an der Schwelle" in text
    art, text = E.verdikt_gleiche_zeit([-0.11] * 10)
    assert art == "success" and "Schwelle" not in text


def test_verdikt_gleiche_zeit_zaehlt_gleichstand_nicht_als_richtung():
    art, text = E.verdikt_gleiche_zeit([-1.0] * 8 + [0.0, 0.0])
    assert art == "warning" and "8 von 10" in text


def test_verdikt_hand():
    assert E.verdikt_hand(2, 3, 4) == ("success", "Mit Knotenpreisen reicht **K = 2**, ohne K = 3, nach Entfernung K = 4.")


def test_satz_serie_nennt_zaehleinheit_und_haeufigkeit():
    text = E.satz_serie(1000, "netz", luecken(1.9, 0.7, 0.6), 8, 10, 8, 10)
    assert "einzelne Karte" in text and "1.000 Orten" in text and "1.000 Züge je Ort" in text and "**8 von 10**" in text
