"""Orakel gegen die Definition, nicht gegen denselben Rechenweg.

* Alpha-Wert: alle 1-Bäume mit erzwungener Kante aufgezählt (statt der Pfadformel im Kern).
* Quadrantenliste: Viertel für Viertel neu gebaut.
* Schranke w(pi) und Streichregel: gegen alle Touren (Aufzählung bzw. dynamische Programmierung).
* Abdeckung: Kandidatengraph aus der Definition (Kante in mindestens einer Liste).
"""

import itertools

import numpy as np
import pytest

import kdk_abdeckung as AB
import kdk_alpha as AL
import kdk_basis as B
import kdk_daten as DA
import kdk_listen as L
import kdk_suche as S
from kdk_rng import SplitMix64


def zufallsorte(seed, n, bereich=60):
    rng = SplitMix64(seed)
    orte = []
    while len(orte) < n:
        p = (rng.below(bereich), rng.below(bereich))
        if p not in orte:
            orte.append(p)
    return orte


def preise(seed, n):
    rng = SplitMix64(seed + 77)
    return np.array([rng.below(21) - 10 for _ in range(n)])


def ist_baum(kanten, n):
    eltern = list(range(n))

    def w(x):
        while eltern[x] != x:
            x = eltern[x]
        return x

    for a, b in kanten:
        wa, wb = w(a), w(b)
        if wa == wb:
            return False
        eltern[wa] = wb
    return True


def alle_einsbaeume(n):
    """Jeder 1-Baum mit Sonderort 0: ein Spannbaum auf 1..n-1 und zwei Kanten am Ort 0."""
    innen = [(i, j) for i in range(1, n) for j in range(i + 1, n)]
    baeume = [b for b in itertools.combinations(innen, n - 2) if ist_baum(b, n)]
    paare = list(itertools.combinations([(0, j) for j in range(1, n)], 2))
    return baeume, paare


@pytest.mark.parametrize("seed", range(6))
def test_alpha_ist_die_mehrlaenge_des_erzwungenen_einsbaums(seed):
    n = 7
    D = AL.abstandsmatrix(zufallsorte(seed, n))
    pi = preise(seed, n) if seed % 2 else np.zeros(n, dtype=int)
    baeume, paare = alle_einsbaeume(n)
    assert len(baeume) == (n - 1) ** (n - 3)                  # Cayley: jeder Spannbaum wirklich aufgezählt

    def kosten(e):
        return int(D[e] + pi[e[0]] + pi[e[1]])

    bw = [(sum(map(kosten, b)), b) for b in baeume]
    pw = [(sum(map(kosten, p)), p) for p in paare]
    kleinster_baum, kleinstes_paar = min(bw)[0], min(pw)[0]
    alpha = AL.alpha_matrix(D, pi)
    for i in range(n):
        for j in range(i + 1, n):
            if i == 0:
                soll = min(w for w, p in pw if (i, j) in p) - kleinstes_paar
            else:
                soll = min(w for w, b in bw if (i, j) in b) - kleinster_baum
            assert alpha[i, j] == soll == alpha[j, i], (i, j)
    assert AL.schranke(D, pi) == kleinster_baum + kleinstes_paar - 2 * int(pi.sum())


def alle_touren(n):
    return [(0, *p) for p in itertools.permutations(range(1, n)) if p[0] < p[-1]]


@pytest.mark.parametrize("seed", range(8))
def test_jede_tour_mit_kante_e_ist_mindestens_w_plus_alpha_lang(seed):
    n = 8
    D = AL.abstandsmatrix(zufallsorte(seed, n))
    pi = preise(seed, n)
    w = AL.schranke(D, pi)
    alpha = AL.alpha_matrix(D, pi)
    kuerzeste = {}
    for t in alle_touren(n):
        laenge = sum(int(D[t[i - 1], t[i]]) for i in range(n))
        for e in AB.tourkanten(list(t)):
            kuerzeste[e] = min(laenge, kuerzeste.get(e, laenge))
    optimum = min(kuerzeste.values())
    assert w <= optimum
    for (i, j), wert in kuerzeste.items():
        assert w + alpha[i, j] <= wert, (i, j)
    bleibt = AB.bleibende_kanten(alpha, w, optimum)
    for (i, j), wert in kuerzeste.items():
        if not bleibt[i, j]:
            assert wert > optimum                              # gestrichen heißt: in keiner Tour der Länge <= Optimum


def optimum_dp(D):
    """Held-Karp-Programmierung (dynamische Programmierung, 1962): kürzeste Rundreise für kleine n."""
    n = len(D)
    voll = 1 << (n - 1)
    wert = [[10 ** 12] * (n - 1) for _ in range(voll)]
    for j in range(n - 1):
        wert[1 << j][j] = int(D[0][j + 1])
    for menge in range(1, voll):
        for j in range(n - 1):
            if not menge >> j & 1:
                continue
            for k in range(n - 1):
                if menge >> k & 1:
                    continue
                neu = wert[menge][j] + int(D[j + 1][k + 1])
                if neu < wert[menge | 1 << k][k]:
                    wert[menge | 1 << k][k] = neu
    return min(wert[voll - 1][j] + int(D[j + 1][0]) for j in range(n - 1))


@pytest.mark.parametrize("familie", B.FAMILIEN)
def test_schranke_und_suche_liegen_auf_der_richtigen_seite_des_optimums(familie):
    orte = B.punkte(familie, 11, 35)
    D = AL.abstandsmatrix(orte)
    opt = optimum_dp(D)
    pi = AL.knotenpreise(D, orte, schritte=200)
    assert AL.schranke(D, pi) <= opt
    assert AL.schranke(D) <= opt
    for art in L.ARTEN:
        liste = AB.liste_fuer(art, 5, orte, L.ordnung_distanz(D), L.ordnung_alpha(AL.alpha_matrix(D, pi), D))
        r = S.ils(D.tolist(), kicks=50, nachbarn=liste, seed=1)
        assert r.laenge >= opt
        assert sorted(r.tour) == list(range(11))
        assert r.laenge == B.tourlaenge(D.tolist(), r.tour)


def quadrantliste_nach_definition(orte, D, k):
    """Je Ort: vier Viertel einzeln (rechts/links, oben/unten; auf der Grenze rechts bzw. oben), je k//4, Rest nach Abstand."""
    n = len(orte)
    k = min(k, n - 1)
    aus = []
    for i, (x, y) in enumerate(orte):
        nach_abstand = sorted((j for j in range(n) if j != i), key=lambda j: (D[i][j], j))
        wahl = []
        for rechts in (True, False):
            for oben in (True, False):
                im_viertel = [j for j in nach_abstand if (orte[j][0] >= x) == rechts and (orte[j][1] >= y) == oben]
                wahl += im_viertel[: k // 4]
        wahl += [j for j in nach_abstand if j not in wahl][: k - len(wahl)]
        aus.append(sorted(wahl, key=lambda j: (D[i][j], j)))
    return aus


@pytest.mark.parametrize("familie", B.FAMILIEN)
@pytest.mark.parametrize("k", [1, 3, 4, 8, 13, 39, 60])
def test_quadrantliste_viertel_fuer_viertel(familie, k):
    orte = B.punkte(familie, 40, 35)
    D = AL.abstandsmatrix(orte)
    assert L.quadrantliste(orte, L.ordnung_distanz(D), k) == quadrantliste_nach_definition(orte, D.tolist(), k)


@pytest.mark.parametrize("familie", B.FAMILIEN)
def test_listen_und_abdeckung_aus_der_definition(familie):
    orte = B.punkte(familie, 40, 35)
    D = AL.abstandsmatrix(orte)
    Dl = D.tolist()
    pi = AL.knotenpreise(D, orte, schritte=200)
    alpha = AL.alpha_matrix(D, pi)
    ordnung_d, ordnung_a = L.ordnung_distanz(D), L.ordnung_alpha(alpha, D)
    for i in range(40):
        andere = [j for j in range(40) if j != i]
        assert ordnung_d[i].tolist() == sorted(andere, key=lambda j: (Dl[i][j], j))
        assert ordnung_a[i].tolist() == sorted(andere, key=lambda j: (alpha[i, j], Dl[i][j], j))
    tour = S.ils(Dl, kicks=50, seed=3).tour
    paare = {frozenset((tour[i - 1], tour[i])) for i in range(40)}
    for art in L.ARTEN:
        fehlend = AB.fehlend_je_k(tour, art, orte, ordnung_d, ordnung_a, k_max=12)
        for k in range(1, 13):
            liste = AB.liste_fuer(art, k, orte, ordnung_d, ordnung_a)
            graph = {frozenset((i, j)) for i in range(40) for j in liste[i]}
            assert fehlend[k - 1] == len(paare - graph), (art, k)
            assert len(AB.fehlende_kanten(tour, liste)) == len(paare - graph)


@pytest.mark.parametrize("familie", B.FAMILIEN)
def test_gespeicherte_abdeckung_stimmt_mit_der_definition(familie):
    """Die Zahlen der Messreihe (200 Orte, Entfernung und Quadranten, K = 8) mit eigenen Listen aus reinem Python nachgezählt."""
    satz = DA.karte(200, familie, 100005)
    orte = B.punkte(familie, 200, 100005)
    D = B.abstaende(orte)
    tour = satz["tour"]
    paare = {frozenset((tour[i - 1], tour[i])) for i in range(200)}
    naechste = [sorted((j for j in range(200) if j != i), key=lambda j: (D[i][j], j))[:8] for i in range(200)]
    for art, liste in (("distanz", naechste), ("quadrant", quadrantliste_nach_definition(orte, D, 8))):
        graph = {frozenset((i, j)) for i in range(200) for j in liste[i]}
        assert satz["fehlend"][art][7] == len(paare - graph), art


@pytest.mark.parametrize("familie", B.FAMILIEN)
def test_abstandsmatrix_ist_die_der_basis(familie):
    orte = B.punkte(familie, 60, 100003)
    assert AL.abstandsmatrix(orte).tolist() == B.abstaende(orte)
