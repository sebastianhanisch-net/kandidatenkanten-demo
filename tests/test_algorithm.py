"""Das Handbeispiel (acht Orte in zwei Haufen), Zahl für Zahl. Die Erwartungswerte stehen als Rechnung im Test."""

import itertools
import math

import numpy as np
import pytest

import kdk_abdeckung as AB
import kdk_alpha as AL
import kdk_basis as B
import kdk_baum as T
import kdk_constants as C
import kdk_listen as L
import kdk_suche as S

N = 8
OPTKANTEN = {(0, 1), (1, 3), (3, 5), (5, 7), (6, 7), (4, 6), (2, 4), (0, 2)}
PI = np.array(C.HAND_PI)


def alle_touren():
    return [[0, *p] for p in itertools.permutations(range(1, N)) if p[0] < p[-1]]


def kanten(tour):
    return set(AB.tourkanten(list(tour)))


def test_abstaende_sind_aufgerundet(hand):
    orte, D = hand
    assert (D == np.array(B.abstaende(orte))).all()
    for (i, j), soll in {(0, 1): 12, (0, 2): 15, (1, 3): 14, (2, 3): 13, (2, 4): 47, (3, 5): 49, (2, 5): 50, (3, 4): 50}.items():
        d2 = (orte[i][0] - orte[j][0]) ** 2 + (orte[i][1] - orte[j][1]) ** 2
        assert D[i, j] == soll == math.ceil(math.sqrt(d2))


def test_kuerzeste_tour_ist_180_und_eindeutig(hand):
    _, D = hand
    laengen = [(S.laenge(D.tolist(), t), t) for t in alle_touren()]
    assert len(laengen) == 2520
    assert min(laengen)[0] == 180
    beste = [t for wert, t in laengen if wert == 180]
    assert len(beste) == 1 and kanten(beste[0]) == OPTKANTEN
    assert 12 + 14 + 49 + 15 + 13 + 15 + 47 + 15 == 180


def test_entfernungsliste_mit_drei_kennt_nur_den_eigenen_haufen(hand):
    _, D = hand
    ordnung = L.ordnung_distanz(D)
    liste = L.kurzliste(ordnung, 3)
    assert [sorted(z) for z in liste] == [[1, 2, 3], [0, 2, 3], [0, 1, 3], [0, 1, 2], [5, 6, 7], [4, 6, 7], [4, 5, 7], [4, 5, 6]]
    graph = set(L.kandidatengraph(liste))
    assert len(OPTKANTEN & graph) == 6                       # 6 von 8 Tourkanten = 75 %
    assert not [e for e in graph if (e[0] < 4) != (e[1] < 4)]  # keine Kante zwischen den Haufen
    assert sorted(AB.fehlende_kanten([0, 1, 3, 5, 7, 6, 4, 2], liste)) == [(2, 4), (3, 5)]
    fehlend = AB.fehlend_je_k([0, 1, 3, 5, 7, 6, 4, 2], "distanz", None, ordnung)
    assert fehlend[2] == 2 and fehlend[3] == 0               # K = 3 fehlen zwei, ab K = 4 keine
    assert AB.schwellen(fehlend, 8) == (4, 4)


def test_quadranten_brauchen_hier_auch_vier(hand):
    orte, D = hand
    ordnung = L.ordnung_distanz(D)
    assert sorted(L.quadrantliste(orte, ordnung, 4)[2]) == [0, 3, 4, 6]
    fehlend = AB.fehlend_je_k([0, 1, 3, 5, 7, 6, 4, 2], "quadrant", orte, ordnung)
    assert AB.ab_k([f == 0 for f in fehlend]) == 4


def test_einsbaum_ohne_knotenpreise(hand):
    _, D = hand
    baum = T.einsbaum(D)
    assert baum.schranke == 142
    assert {(min(e), max(e)) for e in baum.kanten} == {(2, 3), (4, 5), (6, 7), (1, 3), (4, 6), (2, 4), (0, 1), (0, 2)}
    assert baum.grad.tolist() == [2, 2, 3, 2, 3, 1, 2, 1]
    assert AL.schranke(D) == 142


def test_alpha_ohne_knotenpreise(hand):
    _, D = hand
    alpha = AL.alpha_matrix(D)
    assert alpha[3, 5] == 49 - 47                             # längste Kante auf dem Baumweg 3 -> 5 ist die Brücke 2-4
    for (i, j), soll in {(2, 4): 0, (3, 5): 2, (2, 5): 3, (3, 4): 3, (1, 2): 4, (0, 3): 4, (5, 7): 0}.items():
        assert alpha[i, j] == soll
    ordnung_a = L.ordnung_alpha(alpha, D)
    assert ordnung_a[3][:3].tolist() == [2, 1, 5]             # Ort 5 auf Platz 3 ...
    assert L.ordnung_distanz(D)[3].tolist().index(5) == 3     # ... nach Entfernung auf Platz 4
    fehlend = AB.fehlend_je_k([0, 1, 3, 5, 7, 6, 4, 2], "alpha", None, L.ordnung_distanz(D), ordnung_a)
    assert AB.ab_k([f == 0 for f in fehlend]) == 3


def test_mit_knotenpreisen_ist_der_einsbaum_die_beste_tour(hand):
    _, D = hand
    baum = T.einsbaum(D, PI)
    assert baum.schranke == 180 and AL.schranke(D, PI) == 180
    assert {(min(e), max(e)) for e in baum.kanten} == OPTKANTEN
    ordnung_a = L.ordnung_alpha(AL.alpha_matrix(D, PI), D)
    zwei = L.kurzliste(ordnung_a, 2)
    assert set(L.kandidatengraph(zwei)) == OPTKANTEN           # K = 2: der Kandidatengraph ist genau die Tour
    fehlend = AB.fehlend_je_k([0, 1, 3, 5, 7, 6, 4, 2], "alpha", None, L.ordnung_distanz(D), ordnung_a)
    assert AB.ab_k([f == 0 for f in fehlend]) == 2


def test_beweisbar_streichen(hand):
    _, D = hand
    mit = AB.bleibende_kanten(AL.alpha_matrix(D, PI), 180, 180)
    ohne = AB.bleibende_kanten(AL.alpha_matrix(D), 142, 180)
    gestrichen_mit = [(i, j) for i in range(8) for j in range(i + 1, 8) if not mit[i, j]]
    gestrichen_ohne = [(i, j) for i in range(8) for j in range(i + 1, 8) if not ohne[i, j]]
    assert len(gestrichen_mit) == 28 - 8 and not set(gestrichen_mit) & OPTKANTEN
    assert gestrichen_ohne == [(0, 4), (0, 5), (0, 6), (0, 7)]


def _sackgassen(D, liste):
    """Touren länger als 180, bei denen die Suche mit dieser Liste keinen 2-opt-Zug findet."""
    suche = S.Suche(D.tolist(), liste)
    aus = []
    for t in alle_touren():
        suche.setze(t)
        if suche.laenge > 180 and not any(suche.zug_2opt(a) is not None for a in range(8)):
            aus.append(t)
    return aus


def test_genau_eine_tour_bleibt_mit_der_kurzen_entfernungsliste_haengen(hand):
    _, D = hand
    ordnung = L.ordnung_distanz(D)
    falle = _sackgassen(D, L.kurzliste(ordnung, 3))
    assert len(falle) == 1
    assert S.laenge(D.tolist(), falle[0]) == 184
    assert sorted(e for e in kanten(falle[0]) if (e[0] < 4) != (e[1] < 4)) == [(2, 5), (3, 4)]
    assert kanten(falle[0]) == kanten([0, 1, 3, 4, 6, 7, 5, 2])
    assert not _sackgassen(D, L.kurzliste(ordnung, 4))
    assert not _sackgassen(D, L.kurzliste(L.ordnung_alpha(AL.alpha_matrix(D), D), 3))


def test_mit_or_opt_kommt_die_suche_der_demo_aus_dieser_sackgasse_heraus(hand):
    """Wichtig für den Text: Die Sackgasse gilt für 2-opt ALLEIN. Mit Or-opt (die Suche der Demo) genügt ein Zug."""
    _, D = hand
    r = S.lokalsuche(D.tolist(), [0, 1, 3, 4, 6, 7, 5, 2], L.kurzliste(L.ordnung_distanz(D), 3))
    assert r.laenge == 180 and r.zuege == 1


@pytest.mark.parametrize("tau", [1.0, 7.0, 100.0])
def test_softmax_ueber_die_entfernung_ordnet_wie_die_entfernung(hand, tau):
    """Als Kandidatenliste ist ein Softmax über die negative Entfernung genau die Entfernungsliste."""
    _, D = hand
    ordnung = L.ordnung_distanz(D)
    for i in range(8):
        andere = [j for j in range(8) if j != i]
        summe = sum(math.exp(-D[i, j] / tau) for j in andere)
        waerme = {j: math.exp(-D[i, j] / tau) / summe for j in andere}
        assert sorted(andere, key=lambda j: (-waerme[j], j)) == ordnung[i].tolist()


@pytest.mark.parametrize("pi", [None, PI])
def test_erzwungener_einsbaum_zeigt_denselben_alpha_wert(hand, pi):
    _, D = hand
    alpha = AL.alpha_matrix(D, pi)
    p = np.zeros(8) if pi is None else pi
    baum = {(min(e), max(e)) for e in T.einsbaum(D, pi).kanten}
    grund = sum(D[a, b] + p[a] + p[b] for a, b in baum)
    for i in range(8):
        for j in range(i + 1, 8):
            neu, raus, wert = AL.erzwungener_einsbaum(D, pi, (i, j))
            assert (i, j) in neu and len(neu) == 8 == len(set(neu))
            assert wert == alpha[i, j]
            assert sum(D[a, b] + p[a] + p[b] for a, b in neu) - grund == alpha[i, j]
            if (i, j) in baum:                       # schon drin: nichts weicht, Alpha ist 0
                assert raus is None and alpha[i, j] == 0 and set(neu) == baum
            else:                                    # sonst weicht genau eine Kante des Baums
                assert raus in baum and set(neu) == (baum - {raus}) | {(i, j)}
