"""Randfälle: winzige Karten, K größer als die Karte, K unter 4, gleiche Abstände, Orte auf einer Viertelgrenze."""

import numpy as np
import pytest

import kdk_abdeckung as AB
import kdk_alpha as AL
import kdk_basis as B
import kdk_baum as T
import kdk_listen as L
import kdk_messung as M


@pytest.mark.parametrize("n", [4, 5])
@pytest.mark.parametrize("familie", B.FAMILIEN)
def test_winzige_karte_laeuft_durch(familie, n):
    k = M.karte(familie, n, 35)
    w = M.wissen(k)
    for art in L.ARTEN:
        for laenge in (1, n - 1, n + 7):
            liste = M.liste(k, w, art, laenge)
            assert len(liste) == n
            for i, zeile in enumerate(liste):
                assert len(zeile) == min(laenge, n - 1) == len(set(zeile)) and i not in zeile
        r = M.lauf(k, M.liste(k, w, art, 8), zuege_je_ort=50)
        assert sorted(r.tour) == list(range(n))
        assert len(r.marken) == 1


@pytest.mark.parametrize("familie", ["gleich", "gitter"])
def test_k_groesser_als_die_karte_enthaelt_jede_kante(familie):
    k = M.karte(familie, 12, 3)
    w = M.wissen(k)
    for art in L.ARTEN:
        graph = L.kandidatengraph(M.liste(k, w, art, 100))
        assert len(graph) == 12 * 11 // 2
        assert AB.fehlende_kanten(list(range(12)), M.liste(k, w, art, 100)) == []


@pytest.mark.parametrize("laenge", [1, 2, 3])
@pytest.mark.parametrize("familie", B.FAMILIEN)
def test_unter_vier_ist_die_quadrantenliste_die_entfernungsliste(familie, laenge):
    orte = B.punkte(familie, 60, 7)
    ordnung = L.ordnung_distanz(AL.abstandsmatrix(orte))
    assert L.quadrantliste(orte, ordnung, laenge) == L.kurzliste(ordnung, laenge)


def test_orte_auf_der_viertelgrenze_zaehlen_nach_rechts_und_oben():
    orte = np.array([(10, 10), (10, 15), (15, 10), (10, 5), (5, 10), (10, 10)])
    andere = np.array([1, 2, 3, 4, 5])
    # Viertel: 0 = rechts oben, 1 = links oben, 2 = rechts unten, 3 = links unten
    assert L.viertel(orte, 0, andere).tolist() == [0, 0, 2, 1, 0]


def test_gleiche_abstaende_werden_nach_der_nummer_geordnet():
    orte = [(x * 10, y * 10) for y in range(4) for x in range(4)]
    D = AL.abstandsmatrix(orte)
    ordnung = L.ordnung_distanz(D)
    assert ordnung[5][:4].tolist() == [1, 4, 6, 9]              # vier Nachbarn im selben Abstand
    alpha = AL.alpha_matrix(D)
    ordnung_a = L.ordnung_alpha(alpha, D)
    for i in range(16):
        schluessel = [(alpha[i, j], D[i, j], j) for j in ordnung_a[i]]
        assert schluessel == sorted(schluessel)


def test_alle_orte_auf_einer_geraden():
    orte = [(i * 10, 0) for i in range(9)]
    D = AL.abstandsmatrix(orte)
    pi = AL.knotenpreise(D, orte, schritte=200)
    assert AL.schranke(D, pi) <= 160                            # beste Rundreise: hin und zurück
    alpha = AL.alpha_matrix(D, pi)
    assert (alpha[~np.eye(9, dtype=bool)] >= 0).all()
    assert np.allclose(alpha, alpha.T)


def test_subgradient_hoert_auf_wenn_der_einsbaum_eine_tour_ist():
    """Vier Orte im Quadrat: Der 1-Baum ist sofort die Rundreise, alle Grade sind 2, die Preise bleiben 0."""
    orte = [(0, 0), (10, 0), (10, 10), (0, 10)]
    D = AL.abstandsmatrix(orte)
    assert T.einsbaum(D).grad.tolist() == [2, 2, 2, 2]
    pi = AL.knotenpreise(D, orte)
    assert pi.tolist() == [0, 0, 0, 0] and AL.schranke(D, pi) == 40
    assert (AL.alpha_matrix(D, pi)[0, 2]) > 0                   # die Diagonale ist kein Teil des 1-Baums


@pytest.mark.parametrize("familie", B.FAMILIEN)
def test_alpha_ist_nie_negativ_symmetrisch_und_null_auf_den_baumkanten(familie):
    orte = B.punkte(familie, 80, 11)
    D = AL.abstandsmatrix(orte)
    for pi in (None, AL.knotenpreise(D, orte, schritte=300)):
        alpha = AL.alpha_matrix(D, pi)
        ohne_diagonale = alpha[~np.eye(80, dtype=bool)]
        assert (ohne_diagonale >= 0).all() and (alpha == alpha.T).all()
        assert (ohne_diagonale == np.rint(ohne_diagonale)).all()
        for a, b in T.einsbaum(D, pi).kanten:
            assert alpha[a, b] == 0


def test_anteil_waechst_mit_k_bei_entfernung_und_alpha():
    """Für die Quadranten gilt das nicht zwingend (die Auswahl ändert sich mit K//4) und wird nirgends behauptet."""
    k = M.karte("cluster_eng", 120, 5)
    w = M.wissen(k)
    tour = k.start
    for art in ("distanz", "alpha"):
        f = AB.fehlend_je_k(tour, art, k.orte, k.ordnung_d, w.ordnung_a)
        assert all(a >= b for a, b in zip(f, f[1:]))


def test_rangformel_und_listenbau_zaehlen_dieselben_fehlenden_kanten():
    k = M.karte("netz", 90, 2)
    w = M.wissen(k)
    for art in L.ARTEN:
        schnell = AB.fehlend_je_k(k.start, art, k.orte, k.ordnung_d, w.ordnung_a)
        langsam = [len(AB.fehlende_kanten(k.start, M.liste(k, w, art, laenge))) for laenge in range(1, 31)]
        assert schnell == langsam


def test_schwellen_an_den_raendern():
    assert AB.ab_k([]) is None
    assert AB.ab_k([True, True]) == 1
    assert AB.ab_k([True, False, True]) == 3                    # ein späterer Rückfall zählt
    assert AB.ab_k([True, False]) is None
    assert AB.schwellen([100, 10, 1, 0], 1000) == (2, 4)        # genau 99 % zählt als erreicht
    assert AB.schwellen([100, 11, 11], 1000) == (None, None)


def test_unbekannte_liste_wird_abgelehnt():
    with pytest.raises(ValueError):
        AB.liste_fuer("zufall", 3, [], None)


def test_zweimal_rechnen_gibt_dasselbe():
    a = M.live_basis("netz", 60, 9)
    b = M.live_basis("netz", 60, 9)
    assert a.bezug == b.bezug and a.bezug_tour == b.bezug_tour
    assert {art: r.marken for art, r in a.laeufe.items()} == {art: r.marken for art, r in b.laeufe.items()}
