"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Scrollen auf dem Telefon nicht im Bild hängen bleibt."""

import plotly.graph_objects as go

import kdk_constants as C


def _sperren(fig, hoehe: int):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=10, b=10), dragmode=False,
                      legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0))
    return fig


def _linien(orte, kanten):
    """Viele Strecken als eine Spur: Koordinaten mit None dazwischen."""
    x, y = [], []
    for a, b in kanten:
        x += [orte[a][0], orte[b][0], None]
        y += [orte[a][1], orte[b][1], None]
    return x, y


def build_karte(orte, graph, tour_kanten, fehlend, art: str, dunkel: bool = False):
    """Karte: Kandidatengraph (dünn), Bezugstour (kräftig), fehlende Tourkanten rot."""
    fig = go.Figure()
    x, y = _linien(orte, graph)
    fig.add_trace(go.Scattergl(x=x, y=y, mode="lines", line=dict(color=C.COLOR_KANTE, width=1),
                               name=f"Kandidatenkanten ({C.LISTEN_TEXT[art]})", hoverinfo="skip"))
    drin = [e for e in tour_kanten if e not in set(fehlend)]
    x, y = _linien(orte, drin)
    fig.add_trace(go.Scattergl(x=x, y=y, mode="lines", line=dict(color=C.COLOR_TOUR_DUNKEL if dunkel else C.COLOR_TOUR, width=1.6),
                               name="Tourkante in der Liste", hoverinfo="skip"))
    x, y = _linien(orte, fehlend)
    fig.add_trace(go.Scattergl(x=x or [None], y=y or [None], mode="lines", line=dict(color=C.COLOR_FEHLT, width=4),
                               name="Tourkante fehlt in der Liste", hoverinfo="skip"))
    fig.add_trace(go.Scattergl(x=[p[0] for p in orte], y=[p[1] for p in orte], mode="markers",
                               marker=dict(size=3 if len(orte) > 400 else 5, color=C.COLOR_ORT), name="Orte", showlegend=False,
                               hoverinfo="skip"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    return _sperren(fig, 620)


def build_suche(zuege: list, kurven: dict, budget_zuege: int):
    """Lücke über den bewerteten Zügen je Ort. `kurven`: art -> Liste der Lücken zu `zuege`."""
    fig = go.Figure()
    for art, werte in kurven.items():
        fig.add_trace(go.Scatter(x=zuege, y=werte, mode="lines+markers", name=C.LISTEN_TEXT[art],
                                 line=dict(color=C.COLOR_ART[art], width=2.5), marker=dict(size=5),
                                 hovertemplate="%{x} Züge je Ort: %{y:.2f} % über dem Bezug<extra></extra>"))
    fig.add_vline(x=budget_zuege, line=dict(color="rgba(128,128,128,0.7)", dash="dot"))
    fig.update_xaxes(title="bewertete Züge je Ort", rangemode="tozero")
    fig.update_yaxes(title="Lücke zum Bezug in %", rangemode="tozero")
    return _sperren(fig, 340)


def build_zeit(kurven: dict, zeit_t: float):
    """Lücke über der Zeit. `kurven`: art -> (Sekunden, Lücken). Gestrichelt: der Zeitpunkt T des Vergleichs."""
    fig = go.Figure()
    for art, (t, werte) in kurven.items():
        fig.add_trace(go.Scatter(x=t, y=werte, mode="lines", name=C.LISTEN_TEXT[art], line=dict(color=C.COLOR_ART[art], width=2.5, shape="hv"),
                                 hovertemplate="%{x:.1f} s: %{y:.2f} % über dem Bezug<extra></extra>"))
    fig.add_vline(x=zeit_t, line=dict(color="rgba(128,128,128,0.7)", dash="dot"), annotation_text="Vergleichszeitpunkt")
    fig.update_xaxes(title="Sekunden (auf dem Messrechner)", rangemode="tozero")
    oben = max(max(w[2:] or w) for _, w in kurven.values())          # die Greedy-Tour am Anfang nicht mit skalieren
    fig.update_yaxes(title="Lücke zum Bezug in %", range=[0, max(0.5, 1.1 * oben)])
    return _sperren(fig, 340)


def build_abdeckung(fehlend: dict, n: int):
    """Anteil der Tourkanten im Kandidatengraphen über K; gefüllter Punkt = die ganze Tour ist drin."""
    fig = go.Figure()
    for art, werte in fehlend.items():
        k = list(range(1, len(werte) + 1))
        anteil = [100.0 * (n - f) / n for f in werte]
        fig.add_trace(go.Scatter(
            x=k, y=anteil, mode="lines+markers", name=C.LISTEN_TEXT[art], line=dict(color=C.COLOR_ART[art], width=2),
            marker=dict(size=[10 if f == 0 else 5 for f in werte], symbol=["circle" if f == 0 else "circle-open" for f in werte]),
            customdata=[["ganze Tour drin" if f == 0 else f"{f} Kanten fehlen"] for f in werte],
            hovertemplate="K = %{x}: %{y:.1f} % (%{customdata[0]})<extra></extra>"))
    fig.add_hline(y=99, line=dict(color="rgba(128,128,128,0.7)", dash="dot"), annotation_text="99 %", annotation_position="bottom right")
    unten = min(100.0 * (n - w[min(2, len(w) - 1)]) / n for w in fehlend.values())
    fig.update_xaxes(title="K = Länge der Liste je Ort", dtick=3)
    fig.update_yaxes(title="Anteil der Tourkanten in der Liste in %", range=[max(0.0, min(94.0, unten)), 100.4])
    return _sperren(fig, 340)


def build_hand(orte, einsbaum_kanten, gewaehlt, entfernt, pi, dunkel: bool = False):
    """Handbeispiel: der (erzwungene) 1-Baum; gewählte Kante grün bzw. blau, die dafür entfernte Kante rot gestrichelt."""
    fig = go.Figure()
    x, y = _linien(orte, [e for e in einsbaum_kanten if e != gewaehlt])
    farbe = C.COLOR_TOUR_DUNKEL if dunkel else C.COLOR_TOUR
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=farbe, width=2), name="1-Baum", hoverinfo="skip"))
    x, y = _linien(orte, [gewaehlt])
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=C.COLOR_ART["alpha"], width=5), name="gewählte Kante", hoverinfo="skip"))
    if entfernt is not None:
        x, y = _linien(orte, [entfernt])
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=C.COLOR_FEHLT, width=3, dash="dash"),
                                 name="dafür entfernt", hoverinfo="skip"))
    beschriftung = [f"{i}" if pi is None else f"{i} ({pi[i]:+d})" for i in range(len(orte))]
    fig.add_trace(go.Scatter(x=[p[0] for p in orte], y=[p[1] for p in orte], mode="markers", showlegend=False,
                             marker=dict(size=13, color="#7a7a7a"), hoverinfo="skip"))
    for i, p in enumerate(orte):
        fig.add_annotation(x=p[0], y=p[1], text=beschriftung[i], showarrow=False, yshift=18 if p[1] > 6 else -18)
    # Rand über zwei unsichtbare Punkte (scaleanchor verträgt sich nicht mit festem range)
    fig.add_trace(go.Scatter(x=[-6, 82], y=[-8, 21], mode="markers", marker=dict(opacity=0), showlegend=False, hoverinfo="skip"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    return _sperren(fig, 320)
