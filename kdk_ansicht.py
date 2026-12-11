"""Was die App von einer Karte braucht, aus zwei Quellen: vorgerechnet (500 und 1000 Orte) oder live (200 Orte)."""

from dataclasses import dataclass

import numpy as np

import kdk_abdeckung as AB
import kdk_alpha as AL
import kdk_basis as B
import kdk_daten as DA
import kdk_listen as L
import kdk_messung as M


@dataclass
class Ansicht:
    familie: str
    n: int
    seed: int
    vorgerechnet: bool
    orte: list
    ordnung_d: np.ndarray
    ordnung_a: np.ndarray
    bezug: int                 # Länge der Bezugstour
    bezug_tour: list
    schranke: int              # 1-Baum-Schranke w(pi)
    bleibt_median: float       # Nachbarn je Ort, die man nicht beweisbar streichen kann (Median)
    fehlend: dict              # art -> fehlende Tourkanten für K = 1..30
    marken: dict               # art -> Länge nach MARKEN Zügen je Ort (bis zum Budget der Karte)

    def zuege(self) -> list:
        """Die Zwischenstände (Züge je Ort), zu denen `marken` gehört."""
        return list(M.MARKEN[: len(next(iter(self.marken.values())))])

    def kurven(self) -> dict:
        """art -> Lücken in Prozent über die Zwischenstände."""
        return {art: [M.luecke(v, self.bezug) for v in werte] for art, werte in self.marken.items()}

    def luecken(self, budget: int) -> dict:
        """art -> Lücke beim Budget (in Hunderten Zügen je Ort)."""
        i = self.zuege().index(100 * budget)
        return {art: werte[i] for art, werte in self.kurven().items()}

    def liste(self, art: str, laenge_k: int) -> list:
        return AB.liste_fuer(art, laenge_k, self.orte, self.ordnung_d, self.ordnung_a)


def vorgerechnet(n: int, familie: str, seed: int, laenge_k: int) -> Ansicht:
    """Karte der Messreihe: Läufe und Abdeckung sind gespeichert, die Listen entstehen aus den gespeicherten Preisen."""
    satz = DA.karte(n, familie, seed)
    orte = B.punkte(familie, n, seed)
    D = AL.abstandsmatrix(orte)
    ordnung_d = L.ordnung_distanz(D)
    ordnung_a = L.ordnung_alpha(AL.alpha_matrix(D, satz["pi"]), D)
    marken = {art: satz["laeufe"][f"{art}_{laenge_k}"] for art in L.ARTEN}
    fehlend = {art: satz["fehlend"][art] for art in L.ARTEN}       # die Datei hat zusätzlich "alpha_ohne_preise"
    return Ansicht(familie, n, seed, True, orte, ordnung_d, ordnung_a, satz["bezug"], satz["tour"], satz["schranke"],
                   satz["bleibt_median"], fehlend, marken)


def aus_live(basis: M.LiveBasis, laeufe: dict) -> Ansicht:
    """Live-Karte. Bezug ist die kürzeste Tour, die in dieser Rechnung gefunden wurde."""
    k, w = basis.karte, basis.wissen
    bezug, tour = basis.bezug, basis.bezug_tour
    for r in laeufe.values():
        if r.laenge < bezug:
            bezug, tour = r.laenge, r.tour
    fehlend = {art: AB.fehlend_je_k(tour, art, k.orte, k.ordnung_d, w.ordnung_a) for art in L.ARTEN}
    bleibt = float(np.median(AB.nachbarn_nach_streichen(w.alpha, w.schranke, bezug)))
    return Ansicht(k.familie, k.n, k.seed, False, k.orte, k.ordnung_d, w.ordnung_a, bezug, tour, w.schranke, bleibt, fehlend,
                   {art: r.marken for art, r in laeufe.items()})
