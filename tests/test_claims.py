"""Die Aussagen der App und der README, aus der gespeicherten Messreihe nachgerechnet.

Zeiten werden nicht geprüft (sie hängen am Rechner). Alles andere ist deterministisch: aus Zufalls-Seed und gespeicherten
Knotenpreisen entstehen auf jedem Rechner dieselben Listen und dieselben Suchläufe."""

from pathlib import Path

import pytest

import kdk_abdeckung as AB
import kdk_alpha as AL
import kdk_ansicht as AN
import kdk_basis as B
import kdk_constants as C
import kdk_daten as DA
import kdk_listen as L
import kdk_make_tables as MT
import kdk_messung as M
import kdk_texts as TX

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
GROESSEN = (200, 500, 1000)


# ---------------------------------------------------------------- die Daten selbst
@pytest.mark.parametrize("n", GROESSEN)
def test_je_groesse_fuenfzig_karten_mit_allen_laeufen(n):
    serie = DA.serie(n)
    assert set(serie) == {(f, s) for f in C.FAMILIEN for s in C.KARTEN_SEEDS}
    for satz in serie.values():
        assert set(satz["laeufe"]) == {f"{art}_{k}" for art in L.ARTEN for k in M.K_WERTE}
        assert all(len(v) == len(M.MARKEN) and v == sorted(v, reverse=True) for v in satz["laeufe"].values())
        assert len(satz["pi"]) == n and sorted(satz["tour"]) == list(range(n))


@pytest.mark.parametrize("n", GROESSEN)
def test_bezug_ist_die_laenge_der_gespeicherten_tour_und_kein_lauf_ist_kuerzer(n):
    for satz in DA.serie(n).values():
        orte = B.punkte(satz["familie"], n, satz["seed"])
        tour = satz["tour"]
        assert sum(B.abstand(orte[tour[i - 1]], orte[tour[i]]) for i in range(n)) == satz["bezug"]
        assert min(min(v) for v in satz["laeufe"].values()) >= satz["bezug"]
        assert min(satz["zeit"][art]["bei_T"] for art in L.ARTEN) >= satz["bezug"]
        assert satz["schranke"] <= satz["bezug"]


@pytest.mark.parametrize("n,familie,seed", [(1000, "netz", 100004), (1000, "cluster_eng", 100000), (500, "gleich", 100001),
                                            (200, "netz", 100002), (200, "gitter", 100009)])
def test_stichprobe_neu_gerechnet(n, familie, seed):
    """Schranke, Abdeckung, Streichzahlen und die drei Läufe mit K = 8 aus Seed und Knotenpreisen."""
    assert MT.pruefe_satz(DA.karte(n, familie, seed), ("distanz_8", "quadrant_8", "alpha_8")) == []


@pytest.mark.parametrize("n", C.N_VORGERECHNET)
def test_vorgerechnete_ansicht_der_app_passt_zu_den_gespeicherten_zahlen(n):
    """Was die App bei 500 und 1000 Orten zeigt: Die aus den gespeicherten Preisen gebauten Listen haben genau die gespeicherte
    Abdeckung, und Bezug und Läufe kommen unverändert an (erste und letzte Karte jeder Art)."""
    for familie in C.FAMILIEN:
        for seed in (C.KARTEN_SEEDS[0], C.KARTEN_SEEDS[-1]):
            satz = DA.karte(n, familie, seed)
            a = AN.vorgerechnet(n, familie, seed, 8)
            assert (a.n, a.bezug, a.bezug_tour, a.vorgerechnet) == (n, satz["bezug"], satz["tour"], True)
            assert a.zuege()[-1] == 100 * C.BUDGET_MAX
            for art in L.ARTEN:
                assert a.marken[art] == satz["laeufe"][f"{art}_8"]
                assert len(AB.fehlende_kanten(a.bezug_tour, a.liste(art, 8))) == a.fehlend[art][7], (familie, seed, art)


@pytest.mark.parametrize("familie", C.FAMILIEN)
def test_gespeicherte_knotenpreise_stammen_aus_der_voreinstellung(familie):
    """Der Subgradient rechnet mit Kommazahlen; auf einem anderen Rechner darf das letzte Bit abweichen, darum ein Band."""
    satz = DA.karte(200, familie, 100000)
    orte = B.punkte(familie, 200, 100000)
    D = AL.abstandsmatrix(orte)
    neu = AL.schranke(D, AL.knotenpreise(D, orte))
    assert neu == pytest.approx(satz["schranke"], rel=5e-3)


@pytest.mark.parametrize("n", GROESSEN)
def test_keine_kante_der_bezugstour_waere_gestrichen_worden(n):
    assert all(satz["gestrichen_in_tour"] == 0 for satz in DA.serie(n).values())


# ---------------------------------------------------------------- Kernbotschaft (n = 1000, K = 8, 1000 Züge je Ort)
def test_kern_die_acht_naechsten_enthalten_ueber_98_prozent_aber_fast_nie_alle():
    serie = DA.serie(1000).values()
    assert min(100.0 * (1000 - z["fehlend"]["distanz"][7]) / 1000 for z in serie) > 98        # auf JEDER der 50 Karten
    ohne_gitter = [z for z in serie if z["familie"] != "gitter"]
    assert len(ohne_gitter) == 40 and sum(z["fehlend"]["distanz"][7] == 0 for z in ohne_gitter) == 3
    assert sum(z["fehlend"]["distanz"][7] == 0 for z in serie if z["familie"] == "gitter") == 10
    assert "über 98 % der Kanten der besten bekannten Tour darin, aber außer auf dem Gitter fast nie alle" in TX.KERNBOTSCHAFT


def test_kern_strassennetz_und_enge_haufen():
    netz = DA.paar(1000, "netz", "distanz", "quadrant")
    eng = DA.paar(1000, "cluster_eng", "distanz", "quadrant")
    assert netz["mittel"] == pytest.approx(1.60, abs=0.05) and netz["positiv"] == 8
    assert eng["mittel"] == pytest.approx(0.80, abs=0.05) and eng["positiv"] == 9
    assert sum(d < eng["mittel"] for d in eng["werte"]) > 5                    # „auf den meisten Karten kleiner“
    assert "auf Straßennetzen rund 1,6 % und bei engen Haufen rund 0,8 % länger" in TX.KERNBOTSCHAFT


def test_kern_die_quadrantenliste_kostet_praktisch_nichts():
    """Aus den gespeicherten Zeiten: die Liste zu bauen dauert einen Bruchteil der Suche."""
    bauen = sorted(z["zeit"]["quadrant"]["kurve"][0][0] for z in DA.serie(1000).values())[25]
    assert bauen < 0.1 and bauen < 0.05 * DA.zeiten_median(1000)["suche"]


def test_kern_gleichverteilt_egal_geclustert_wenig():
    assert abs(DA.paar(1000, "gleich", "distanz", "quadrant")["mittel"]) < 0.2
    assert abs(DA.paar(1000, "cluster", "distanz", "quadrant")["mittel"]) < 0.5


def test_regel_fuer_ein_eigenes_stueck_ist_erfuellt():
    """Vorab festgelegt: ein Listenpaar verschiebt die Lücke um mindestens 0,5 Punkte, auf mindestens 9 von 10 Karten."""
    erfuellt = []
    for familie in C.FAMILIEN:
        for a, b in (("distanz", "quadrant"), ("distanz", "alpha"), ("quadrant", "alpha")):
            p = DA.paar(1000, familie, a, b)
            richtung = p["positiv"] if p["mittel"] > 0 else p["negativ"]
            if abs(p["mittel"]) >= 0.5 and richtung >= 9:
                erfuellt.append((familie, a, b))
    assert erfuellt == [("cluster_eng", "distanz", "quadrant")]


# ---------------------------------------------------------------- zweiter Absatz: Alpha-Nähe
@pytest.mark.parametrize("n", GROESSEN)
def test_die_alpha_liste_enthaelt_die_meisten_tourkanten(n):
    for familie in C.FAMILIEN:
        anteil = {art: DA.abdeckung(n, familie, art)["anteil"] for art in L.ARTEN}
        assert anteil["alpha"] >= max(anteil.values()) - 1e-9, (n, familie)


def test_vorlauf_rund_vier_sekunden_und_doppelt_so_lang_wie_die_suche():
    """Gespeicherte Zeiten des Messrechners (keine neue Messung im Test)."""
    z = DA.zeiten_median(1000)
    assert 3.5 < z["vorlauf"] < 4.5 and 1.7 < z["vorlauf"] / z["suche"] < 2.5


def test_bei_gleicher_zeit_ist_alpha_der_quadrantenliste_nirgends_verlaesslich_ueberlegen():
    for n in GROESSEN:
        for familie in C.FAMILIEN:
            d = DA.gleiche_zeit(n, familie)                      # Quadranten minus Alpha
            mittel = sum(d) / len(d)
            assert not (mittel >= 0.1 and sum(x > 1e-12 for x in d) >= 9), (n, familie)


def test_bei_gleicher_zeit_auf_dem_strassennetz_quadranten_vorn_aber_nur_auf_sieben_karten():
    d = DA.gleiche_zeit(1000, "netz")
    assert sum(d) / len(d) == pytest.approx(-0.42, abs=0.05) and sum(x < -1e-12 for x in d) == 7
    assert "im Mittel 0,4 Punkte vorn, allerdings nur auf 7 von 10 Karten" in TX.ZWEITER_ABSATZ


# ---------------------------------------------------------------- Bezug
def test_neunundvierzig_von_fuenfzig_optima_bei_200_orten_bewiesen():
    offen = [(z["familie"], z["seed"]) for z in DA.serie(200).values() if not z["bewiesen"]]
    assert offen == [("netz", 100005)]
    assert not any(z["bewiesen"] for n in (500, 1000) for z in DA.serie(n).values())
    assert "auf 49 von 50 Karten das bewiesene Optimum" in TX.BEZUG_ERKLAERT[200]


# ---------------------------------------------------------------- README
def test_readme_tabellen_stammen_aus_der_messreihe():
    import kdk_readme_tabellen as RT

    assert README.count("<!-- T:") == len(RT.TABELLEN)
    assert RT.eingesetzt(README) == README


def test_readme_zahlen_zur_listenlaenge_und_zu_quadranten_gegen_alpha():
    soll = {(5, "netz"): 1.92, (5, "cluster_eng"): 1.29, (12, "netz"): 0.72, (12, "cluster_eng"): 1.02,
            (8, "netz"): 1.60, (8, "cluster_eng"): 0.80, (8, "gleich"): 0.05, (8, "cluster"): 0.23, (8, "gitter"): -0.03}
    for (laenge, familie), wert in soll.items():
        assert round(DA.paar(1000, familie, "distanz", "quadrant", laenge)["mittel"], 2) == pytest.approx(wert, abs=0.011), (laenge, familie)
    assert DA.paar(1000, "cluster_eng", "distanz", "quadrant")["median"] == pytest.approx(0.34, abs=0.01)
    groesster = max(abs(DA.paar(1000, f, "quadrant", "alpha")["mittel"]) for f in C.FAMILIEN)
    assert groesster == pytest.approx(0.24, abs=0.01)
    assert abs(DA.paar(500, "cluster_eng", "quadrant", "alpha")["mittel"]) == pytest.approx(1.02, abs=0.01)
    for text in ("1,60 Punkte", "0,80 Punkte", "Median ist nur 0,34", "1,92 und bei engen Haufen auf 1,29", "0,72 und 1,02",
                 "höchstens 0,24 Punkte", "500 Orte, enge Haufen: 1,02 Punkte"):
        assert text in README, text


def test_readme_zahlen_zu_500_und_200_orten():
    assert DA.paar(500, "cluster_eng", "distanz", "quadrant")["mittel"] == pytest.approx(3.31, abs=0.01)
    netz = DA.paar(500, "netz", "distanz", "quadrant")
    assert netz["mittel"] == pytest.approx(0.72, abs=0.01) and netz["median"] == pytest.approx(0.03, abs=0.01)
    assert sum(DA.haeufigkeit_effekt(200, f)[0] for f in C.FAMILIEN) == 13
    assert (DA.haeufigkeit_effekt(200, "netz")[0], DA.haeufigkeit_effekt(200, "cluster_eng")[0]) == (2, 3)
    for text in ("im Mittel 3,31 Punkte", "das Mittel dort 0,72, der Median aber nur 0,03", "13 von 50 Karten mindestens 0,5 Punkte zurück"):
        assert text in README, text


def test_readme_zahlen_zur_gleichen_zeit():
    z = DA.zeiten_median(1000)
    assert z["vorlauf"] == pytest.approx(3.8, abs=0.05) and z["suche"] == pytest.approx(1.8, abs=0.05)
    for familie, mittel, karten in (("netz", -0.42, 7), ("cluster_eng", -0.36, 8), ("gitter", -0.10, 9)):
        d = DA.gleiche_zeit(1000, familie)
        assert sum(d) / 10 == pytest.approx(mittel, abs=0.01) and sum(x < -1e-12 for x in d) == karten, familie
    verlaesslich = []
    for n in GROESSEN:
        for familie in C.FAMILIEN:
            d = DA.gleiche_zeit(n, familie)
            mittel = sum(d) / len(d)
            if abs(mittel) >= 0.1 and sum((x < -1e-12) if mittel < 0 else (x > 1e-12) for x in d) >= 9:
                verlaesslich.append((n, familie, mittel < 0))
    assert verlaesslich == [(1000, "gitter", True)]
    for text in ("im Median 3,8 s", "1,8 s", "(0,42 Punkte)", "(0,36)", "(0,10 Punkte, 9 von 10)"):
        assert text in README, text


def test_readme_zahlen_zum_streichen():
    assert [DA.streichen(1000, f) for f in ("gitter", "gleich", "cluster_eng")] == pytest.approx([91, 184, 138], abs=0.5)
    assert "| 91, 184 und 138." in README
    assert sum(len(DA.serie(n)) for n in GROESSEN) == 150 and "Auf keiner der 150 Karten" in README


# ---------------------------------------------------------------- Knotenpreise
def test_gegenprobe_mit_anderer_schrittweite():
    andere = DA.faktor_serie()
    verschiebung = {}
    for familie in C.FAMILIEN:
        karten = DA.karten(1000, familie)
        haupt = sum(M.luecke(z["laeufe"]["alpha_8"][-1], z["bezug"]) for z in karten) / 10
        alt = sum(M.luecke(andere[(5.0, familie, z["seed"])]["laenge"], z["bezug"]) for z in karten) / 10
        verschiebung[familie] = (alt, haupt)
    betraege = [abs(a - h) for a, h in verschiebung.values()]
    assert min(betraege) == pytest.approx(0.04, abs=0.011) and max(betraege) == pytest.approx(0.25, abs=0.011)
    assert any(a > h for a, h in verschiebung.values()) and any(a < h for a, h in verschiebung.values())
    assert verschiebung["cluster_eng"] == pytest.approx((0.45, 0.70), abs=0.011)
    assert verschiebung["netz"] == pytest.approx((0.80, 0.62), abs=0.011)
    assert "um 0,04 bis 0,25 Punkte" in README and "um bis zu 0,25 Punkte" in TX.ANNAHMEN


def test_ohne_knotenpreise_weniger_tourkanten():
    assert DA.abdeckung(1000, "netz", "alpha_ohne_preise")["anteil"] == pytest.approx(99.13, abs=0.011)
    assert DA.abdeckung(1000, "netz", "alpha")["anteil"] == pytest.approx(99.84, abs=0.011)
    assert "99,13 % statt 99,84 %" in README


def test_der_laengere_aufstieg_bringt_hoechstens_037_prozent():
    """Aus der gespeicherten Ausgabe der Abstimmung (der Lauf selbst dauert Minuten)."""
    ausgabe = (ROOT / "tools" / "abstimmung_nachtrag.txt").read_text(encoding="utf-8")
    zuwachs = [float(z.rsplit("Zuwachs ", 1)[1].split()[0]) for z in ausgabe.splitlines() if "Zuwachs" in z]
    assert len(zuwachs) == 5 and max(zuwachs) == pytest.approx(0.374, abs=0.001)
    assert "GEWÄHLT: Faktor 12" in ausgabe and AL.SCHRITTFAKTOR == 12
    assert "höchstens 0,37 % mehr Schranke" in README and "auf fünf Abstimm-Karten mit 1000 Orten" in README
