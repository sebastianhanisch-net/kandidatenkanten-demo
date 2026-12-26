"""Welche Nachbarn muss man kennen? - interaktive Konzept-Demo über Kandidatenkanten der Rundreise
Sebastian Hanisch - Operations Research und Machine Learning

Drei Kandidatenlisten (Entfernung, Quadranten, Alpha-Nähe), dieselbe Suche, gleich viel Rechenarbeit: Welche Liste enthält die
Tour, und merkt man es an der Tourlänge? Karten mit 500 und 1000 Orten sind vorgerechnet (daten/), 200 Orte rechnet die App live.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor Namen importiert werden

import kdk_abdeckung as AB
import kdk_alpha as AL
import kdk_ansicht as AN
import kdk_constants as C
import kdk_daten as DA
import kdk_evaluation as E
import kdk_listen as L
import kdk_messung as M
import kdk_presets as P
import kdk_texts as TX
import kdk_visualization as V
from kdk_layout import dunkles_design, kopf_css

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Welche Nachbarn muss man kennen? – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False, max_entries=4)
def _vorgerechnet(n, familie, seed, laenge_k):
    return AN.vorgerechnet(n, familie, seed, laenge_k)


@st.cache_resource(show_spinner=False, max_entries=3)
def _live_basis(familie, n, seed):
    return M.live_basis(familie, n, seed)


@st.cache_resource(show_spinner=False, max_entries=6)
def _live_ansicht(familie, n, seed, laenge_k):
    basis = _live_basis(familie, n, seed)
    return AN.aus_live(basis, M.live_laeufe(basis, laenge_k))


@st.cache_data(show_spinner=False)
def _hand_noetiges_k(mit_preisen):
    """Handbeispiel: kleinstes K je Liste, mit dem die ganze beste Tour in der Liste steht."""
    D = AL.abstandsmatrix(C.HAND_ORTE)
    ordnung_d = L.ordnung_distanz(D)
    ordnung_a = L.ordnung_alpha(AL.alpha_matrix(D, C.HAND_PI if mit_preisen else None), D)
    tour = TX.HAND_TOUR
    return {art: AB.ab_k([f == 0 for f in AB.fehlend_je_k(tour, art, C.HAND_ORTE, ordnung_d, ordnung_a)]) for art in ("distanz", "alpha")}


dunkel = dunkles_design()
st.html(kopf_css(dunkel))
with st.container(key="kopf"):
    st.title("🧭 Welche Nachbarn muss man kennen?")
st.markdown(TX.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/kandidatenkanten-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Wer eine lange Rundreise Schritt für Schritt verbessert, probiert nicht jede Verbindung aus. Jeder Ort bekommt eine kurze Liste von Nachbarn. Jeden Umbau beginnt die Suche bei einem Ort aus einer Liste; welche Verbindungen dabei neu entstehen, ergibt sich daraus, und nicht jede muss auf einer Liste stehen. Dazu kommen kleine zufällige Umbauten, die keine Liste ansehen.

Diese Demo vergleicht drei Arten, die Liste zu füllen: die nächsten Orte, die nächsten Orte aus jeder Himmelsrichtung und die Orte, die zu einem möglichst billigen Verbindungsnetz aller Orte am besten passen. Die Suche ist für alle drei gleich, und alle bekommen gleich viel Rechenarbeit.

Der Haken: Fast alle Kanten der besten Tour auf der Liste zu haben, heißt nicht, die ganze Tour auf der Liste zu haben. Gerade die langen Verbindungen zwischen zwei Haufen fehlen leicht. Wie viel das ausmacht, hängt von der Karte ab; alle Karten sind erfunden.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/kandidatenkanten-erklaert.html)
        """
    )
# erklaerseite:einfach:end
st.markdown(TX.KERNBOTSCHAFT)
st.markdown(TX.ZWEITER_ABSATZ)

with st.expander("So funktioniert die Suche mit Kandidatenlisten", expanded=True):
    st.markdown(TX.SO_FUNKTIONIERT)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

P.load_permalink_settings()
P.init_session_state_defaults()

with st.sidebar:
    P.sidebar_presets()
    st.header("⚙️ Einstellungen")
    st.markdown("**Karte**")
    n = st.radio("Zahl der Orte", C.N_WERTE, key="kdk_n", horizontal=True,
                 help="200 Orte rechnet die App jetzt; die Karten mit 500 und 1000 Orten sind vorgerechnet.")
    familie = st.selectbox("Art der Karte", C.FAMILIEN, format_func=C.FAMILIEN_TEXT.get, key="kdk_familie",
                           help="Wie die erfundenen Orte verteilt sind.")
    if P.sichtbar("kdk_karte", n):
        P.seed_widget("kdk_karte")
        seed = st.selectbox("Zufalls-Seed der vorgerechneten Karte", C.KARTEN_SEEDS, key="kdk_karte",
                            help="Zehn Karten je Art, dieselben wie in der Messreihe.")
        P.merke_widget("kdk_karte")
    else:
        P.seed_widget("kdk_seed")
        seed = st.number_input("Zufalls-Seed der Karte", *P.bounds("kdk_seed"), key="kdk_seed", step=1)
        P.merke_widget("kdk_seed")
    st.button("🎲 Andere Karte", width="stretch", on_click=P.neue_karte)
    st.markdown("**Suche**")
    laenge_k = st.select_slider("Länge der Liste K", C.K_WERTE, key="kdk_k", help="Wie viele Nachbarn die Suche je Ort kennt.")
    budget = st.slider("Suchbudget (Hunderte Züge je Ort)", C.BUDGET_MIN, C.BUDGET_MAX, key="kdk_budget",
                       help="Wie viele Züge die Suche je Ort bewerten darf (10 = 1000 je Ort).")
    st.caption(f"Das sind {E.ganz(100 * budget * n)} bewertete Züge für jede der drei Listen.")

seed = int(seed)
P.sync_query_params(n)

if n in C.N_VORGERECHNET:
    with st.spinner("Vorgerechnete Karte wird geladen …"):
        a = _vorgerechnet(n, familie, seed, laenge_k)
else:
    with st.spinner(TX.SPINNER_LIVE):
        a = _live_ansicht(familie, n, seed, laenge_k)

luecken = a.luecken(budget)

# --- Ergebnis und Kernfrage ---------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis auf dieser Karte")
st.markdown(
    f"**Merkt die Suche, welche Liste sie hat?** {E.ganz(n)} Orte, {C.FAMILIEN_TEXT[familie]}, Zufalls-Seed {seed}. "
    f"Alle drei Läufe beginnen mit derselben Tour und bekommen gleich viele Züge. Angezeigt ist, um wie viel Prozent ihre beste Tour "
    f"länger ist als die {'Bezugstour (die beste bekannte Tour)' if a.vorgerechnet else 'kürzeste Tour, die diese Rechnung gefunden hat'}."
)
spalten = st.columns(3)
for spalte, art in zip(spalten, L.ARTEN):
    unterschied = round(luecken[art] - luecken["distanz"], 2)
    spalte.metric(
        f"Liste: {C.LISTEN_TEXT[art]}", f"{E.zahl(luecken[art])} %",
        delta=None if art == "distanz" or unterschied == 0 else f"{E.zahl(unterschied)} Punkte gegen Entfernung",
        delta_color="inverse", help=f"So viel länger als der Bezug ist die beste Tour mit dieser Liste: {C.LISTEN_ERKLAERUNG[art]}.",
    )
art_verdikt, text = E.verdikt_suche(luecken)
getattr(st, art_verdikt)(text)
st.caption(E.satz_serie(n, familie, DA.mittlere_luecken(n, familie, laenge_k, budget),
                        *DA.haeufigkeit_effekt(n, familie, laenge_k, budget), laenge_k, budget))
if n != C.N_KERNBOTSCHAFT:
    st.info(TX.hinweis_groesse(n))
st.plotly_chart(V.build_suche(a.zuege(), a.kurven(), 100 * budget), width="stretch", key="kdk_chart_suche")
st.caption("Je tiefer die Linie, desto kürzer die Tour. Die gepunktete Senkrechte markiert das eingestellte Suchbudget.")

st.markdown("---")

# --- Was steht in der Liste? -------------------------------------------------------------------------------------------------------

st.subheader("🔬 Was steht in der Liste?")
st.markdown(
    "Der **Kandidatengraph** (grau) enthält jede Verbindung, die in mindestens einer Liste steht: Jeden Verbesserungszug beginnt "
    "die Suche bei einem Ort aus einer Liste. Rot sind die Verbindungen der "
    + ("Bezugstour" if a.vorgerechnet else "kürzesten gefundenen Tour")
    + ", die in keiner Liste stehen."
)
st.session_state.setdefault("kdk_liste_karte", "distanz")
st.session_state.setdefault("kdk_k_liste", C.K_KARTE_STANDARD)
links, rechts = st.columns([1, 1])
art_karte = links.radio("Welche Liste?", L.ARTEN, format_func=C.LISTEN_TEXT.get, horizontal=True, key="kdk_liste_karte")
k_karte = rechts.slider("Länge der Liste K (nur für dieses Bild)", C.K_KARTE_MIN, C.K_KARTE_MAX, key="kdk_k_liste")
st.caption(f"**{C.LISTEN_TEXT[art_karte]}:** {C.LISTEN_ERKLAERUNG[art_karte]}.")
liste = a.liste(art_karte, k_karte)
fehlt = AB.fehlende_kanten(a.bezug_tour, liste)
art_verdikt, text = E.verdikt_liste(art_karte, k_karte, n, len(fehlt))
getattr(st, art_verdikt)(text)
st.plotly_chart(V.build_karte(a.orte, L.kandidatengraph(liste), AB.tourkanten(a.bezug_tour), fehlt, art_karte, dunkel),
                width="stretch", key="kdk_chart_karte")
st.caption(f"Fehlende Tourkanten bei K = {k_karte}: " + ", ".join(
    f"{C.LISTEN_TEXT[art]} {len(AB.fehlende_kanten(a.bezug_tour, a.liste(art, k_karte)))}" for art in L.ARTEN) + f" von {E.ganz(n)}.")

st.markdown("---")

# --- Wie lang muss die Liste sein? -------------------------------------------------------------------------------------------------

st.subheader("🔬 Wie lang muss die Liste sein? Die Falle „99 % reichen“")
st.markdown(
    "„Fast alle Kanten sind in der Liste“ ist etwas anderes als „**die Tour** ist in der Liste“. Eine Tour mit "
    f"{E.ganz(n)} Orten hat {E.ganz(n)} Kanten; bei 99 % fehlen immer noch bis zu {E.ganz(n // 100)}."
)
st.plotly_chart(V.build_abdeckung(a.fehlend, n), width="stretch", key="kdk_chart_abdeckung")
st.caption("Gefüllter Punkt: Die ganze Tour steht in der Liste. Offener Punkt: Mindestens eine Kante fehlt. Geprüft bis K = 30.")
a99, voll = AB.schwellen(a.fehlend[art_karte], n)
art_verdikt, text = E.verdikt_laenge(art_karte, a99, voll)
getattr(st, art_verdikt)(text)
zeilen = ["| Liste | 99 % der Kanten ab | ganze Tour ab |", "|---|---|---|"]
for art in L.ARTEN:
    x, y = AB.schwellen(a.fehlend[art], n)
    zeilen.append(f"| {C.LISTEN_TEXT[art]} | {'über 30' if x is None else f'K = {x}'} | {'über 30' if y is None else f'K = {y}'} |")
st.markdown("\n".join(zeilen))
st.markdown(f"**Über zehn Karten dieser Art** ({C.FAMILIEN_TEXT[familie]}, {E.ganz(n)} Orte):")
st.markdown(TX.tabelle_abdeckung(n, familie))

st.markdown("---")

# --- Was kostet das Wissen? ---------------------------------------------------------------------------------------------------------

st.subheader("🔬 Was kostet das Wissen?")
zeiten = DA.zeiten_median(n)
st.markdown(
    "Die beiden einfachen Listen sind sofort da. Die Alpha-Liste braucht vorher die **Knotenpreise** (sie werden in vielen "
    f"1-Bäumen gesucht) und die Alpha-Werte: bei {E.ganz(n)} Orten im Median {E.zahl(zeiten['vorlauf'], 1)} s, während die "
    f"Suche selbst (1.000 Züge je Ort) {E.zahl(zeiten['suche'], 1)} s braucht (Messrechner, reines Python für die Suche). "
    "Fairer Vergleich also: **zur selben Zeit**. Die anderen Listen dürfen in der Zeit einfach weitersuchen."
)
if (familie, seed) in DA.serie(n):
    zeit_seed, zeit_hinweis = seed, "Gezeigt ist die gewählte Karte aus der gespeicherten Messreihe."
else:
    zeit_seed = DA.preset_karte(familie, n)
    zeit_hinweis = (f"Zeiten werden nicht live gemessen. Gezeigt ist die Karte mit Zufalls-Seed {zeit_seed} aus der gespeicherten "
                    f"Messreihe ({C.FAMILIEN_TEXT[familie]}, {E.ganz(n)} Orte), nicht Ihre Karte.")
satz = DA.karte(n, familie, zeit_seed)
kurven = {art: ([t for t, _ in satz["zeit"][art]["kurve"]], [M.luecke(v, satz["bezug"]) for _, v in satz["zeit"][art]["kurve"]])
          for art in L.ARTEN}
st.plotly_chart(V.build_zeit(kurven, satz["zeit"]["T"]), width="stretch", key="kdk_chart_zeit")
st.caption(zeit_hinweis + " Die Alpha-Linie beginnt erst nach ihrem Vorlauf. Gerechnet mit K = 8.")
art_verdikt, text = E.verdikt_gleiche_zeit(DA.gleiche_zeit(n, familie))
getattr(st, art_verdikt)(f"**Quadranten gegen Alpha, zehn Karten ({C.FAMILIEN_TEXT[familie]}, {E.ganz(n)} Orte):** " + text)
st.markdown(TX.tabelle_zeit(n))

st.markdown("---")

# --- Handbeispiel Alpha -------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Woher kommt die Alpha-Nähe?")
st.markdown(TX.ALPHA_ERKLAERT)
st.session_state.setdefault("kdk_hand_preise", False)
st.session_state.setdefault("kdk_hand_kante", (3, 5))
links, rechts = st.columns([1, 1])
mit_preisen = links.toggle("Knotenpreise einschalten", key="kdk_hand_preise",
                           help="Die Zahl in Klammern am Ort wird zu jeder Kante an diesem Ort addiert.")
hand_D = AL.abstandsmatrix(C.HAND_ORTE)
paare = [(i, j) for i in range(8) for j in range(i + 1, 8)]
kante = rechts.selectbox("Diese Kante muss in den 1-Baum", paare, key="kdk_hand_kante",
                         format_func=lambda e: f"{e[0]} – {e[1]} (Länge {int(hand_D[e])})")
preise = C.HAND_PI if mit_preisen else None
baum_kanten, raus, alpha_wert = AL.erzwungener_einsbaum(hand_D, preise, kante)
grund = AL.schranke(hand_D, preise)
m1, m2, m3 = st.columns(3)
m1.metric("Kleinster 1-Baum (Schranke)", f"{grund}", help="Keine Rundreise ist kürzer. Die beste Tour dieses Beispiels ist 180 lang.")
m2.metric("Mit der erzwungenen Kante", f"{grund + int(alpha_wert)}", help="Keine Rundreise, die diese Kante benutzt, ist kürzer.")
m3.metric("Alpha-Wert der Kante", f"{int(alpha_wert)}", help="Um so viel wird der kleinste 1-Baum länger.")
st.plotly_chart(V.build_hand(C.HAND_ORTE, baum_kanten, kante, raus, preise, dunkel), width="stretch", key="kdk_chart_hand")
if raus is None:
    st.caption(f"Die Kante {kante[0]} – {kante[1]} liegt schon im kleinsten 1-Baum: Ihr Alpha-Wert ist 0.")
elif int(alpha_wert) == 0:
    st.caption(f"Die Kante {kante[0]} – {kante[1]} kann die Kante {raus[0]} – {raus[1]} (rot gestrichelt) ersetzen, ohne dass der "
               "Baum länger wird: Sie liegt in einem anderen, gleich kurzen 1-Baum. Ihr Alpha-Wert ist 0.")
else:
    st.caption(f"Damit die Kante {kante[0]} – {kante[1]} hineinpasst, muss die Kante {raus[0]} – {raus[1]} (rot gestrichelt) "
               f"weichen. Der Baum wird um {int(alpha_wert)} länger.")
mit, ohne = _hand_noetiges_k(True), _hand_noetiges_k(False)
art_verdikt, text = E.verdikt_hand(mit["alpha"], ohne["alpha"], mit["distanz"])
getattr(st, art_verdikt)(text)
st.caption(TX.HAND_BEMERKUNG)

st.markdown("---")

# --- Zusätze --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔎 Weiterführendes")
tab_streichen, tab_heatmap, tab_zahlen = st.tabs(["✂️ Beweisbar streichen", "🗺️ Gelernte Heatmaps (nur Literatur)", "📊 Messzahlen"])
with tab_streichen:
    st.markdown(TX.STREICHEN_ERKLAERT)
    st.markdown(f"**Auf Ihrer Karte** bleiben je Ort im Median **{E.zahl(a.bleibt_median, 0)}** von {E.ganz(n - 1)} möglichen Nachbarn "
                "übrig. Eine Kandidatenliste mit 8 Einträgen beweist dagegen nichts: Sie rät.")
    st.session_state.setdefault("kdk_streich_n", 200)
    streich_n = st.radio("Messreihe mit wie vielen Orten?", C.N_WERTE, horizontal=True, key="kdk_streich_n")
    st.markdown(TX.tabelle_streichen(streich_n))
    st.caption(TX.STREICHEN_LITERATUR)
with tab_heatmap:
    st.markdown(TX.HEATMAPS)
with tab_zahlen:
    st.markdown("Mittlere Lücke zum Bezug in Prozent, je zehn Karten, 1.000 Züge je Ort. „besser auf“ zählt die Karten.")
    c1, c2 = st.columns(2)
    st.session_state.setdefault("kdk_zahlen_n", 1000)
    st.session_state.setdefault("kdk_zahlen_k", 8)
    zahlen_n = c1.radio("Orte", C.N_WERTE, horizontal=True, key="kdk_zahlen_n")
    zahlen_k = c2.radio("Länge der Liste K", C.K_WERTE, horizontal=True, key="kdk_zahlen_k")
    st.markdown(TX.tabelle_luecken(zahlen_n, zahlen_k))
    st.caption(TX.BEZUG_ERKLAERT[zahlen_n])

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(TX.GRENZEN_TABELLE)
with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(TX.ANNAHMEN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/kandidatenkanten-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $n$ Orte mit Abständen $d_{ij}$ und Knotenpreisen $\pi_i$. Die Formeln zeigen, wie daraus die untere Schranke $w(\pi)$ und der Alpha-Wert $\alpha_{ij}$ einer Kante entstehen, wie man damit Kanten beweisbar streicht, wie die Preise gesucht werden und wie die Lücke zur Bezugstour gemessen wird.

| Symbol | Bedeutung |
|---|---|
| $n$ | Zahl der Orte |
| $d_{ij}$ | Abstand der Orte $i$ und $j$ (aufgerundet) |
| $\pi_i$ | Knotenpreis des Orts $i$, wird zu jeder Kante an $i$ addiert |
| $c_{ij}$, $c_e$ | Länge der Kante $(i,j)$ bzw. $e$ mit Preisen |
| $T$ | ein 1-Baum (Spannbaum ohne Ort 0, plus zwei Kanten an Ort 0) |
| $w(\pi)$ | untere Schranke aus dem kleinsten 1-Baum |
| $\alpha_{ij}$ | Alpha-Wert: um so viel wird der kleinste 1-Baum länger, wenn er die Kante $(i,j)$ enthalten muss |
| $U$ | Länge einer bekannten Tour |
| $g_i^{(k)}$, $t_k$ | Grad des Orts $i$ im 1-Baum im Schritt $k$ und Schrittweite des Schritts $k$ |
| $L$, $B$ | Länge einer Tour und Länge der Bezugstour |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/kandidatenkanten-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(TX.MATHE)

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html)."
)
