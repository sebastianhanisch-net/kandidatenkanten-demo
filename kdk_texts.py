"""Die Texte der App. Zahlen in Tabellen werden aus der Messreihe gerechnet; Zahlen im Fließtext prüft tests/test_claims.py."""

import kdk_constants as C
import kdk_daten as DA
import kdk_evaluation as E
import kdk_listen as L

HAND_TOUR = [0, 1, 3, 5, 7, 6, 4, 2]      # die kürzeste Tour des Handbeispiels (Länge 180)

EINLEITUNG = (
    "Eine **Rundreise** (englisch: Traveling Salesman Problem, TSP) besucht jeden Ort genau einmal und kehrt zurück; gesucht ist "
    "eine möglichst kurze. Schnelle Verfahren, die eine Tour Schritt für Schritt verbessern, probieren dabei meist nicht jede "
    "mögliche Verbindung aus. Sie schauen je Ort nur auf eine **Kandidatenliste**: wenige Nachbarn, zu denen sich eine neue Verbindung (**Kante**) "
    "überhaupt lohnen könnte. Diese Demo vergleicht drei Arten, die Liste zu füllen. Alle Karten sind erfunden."
)

KERNBOTSCHAFT = (
    "**Wer eine große Rundreise verbessert, schaut bei jedem Ort meist nur auf eine kurze Liste von Nachbarn. Nimmt man bei 1000 Orten die "
    "8 nächsten, stehen über 98 % der Kanten der besten bekannten Tour darin, aber außer auf dem Gitter fast nie alle. Die Tour "
    "wird damit im Mittel auf Straßennetzen rund 1,6 % und bei engen Haufen rund 0,8 % länger als mit einer Liste, die in jede "
    "Himmelsrichtung schaut, und die kostet praktisch nichts extra (bei engen Haufen ist der Unterschied auf den meisten Karten "
    "kleiner). Auf gleichmäßig verteilten Orten ist es egal, auf locker geclusterten macht es wenig aus. (Gemessen mit 1000 Orten "
    "auf zehn Karten je Typ, mit einfachen Verbesserungszügen und gleich viel Suche; von Karte zu Karte schwankt der Unterschied "
    "stark.)**"
)

ZWEITER_ABSATZ = (
    "Eine dritte Liste, die **Alpha-Nähe** aus dem 1-Baum, enthält die meisten Kanten der Tour, braucht dafür aber Vorlauf: bei "
    "1000 Orten auf dem Messrechner rund 4 Sekunden, etwa doppelt so lange wie die Suche selbst. Rechnet man diese Zeit mit, ist "
    "sie der Quadrantenliste nicht verlässlich überlegen: Auf dem Straßennetz lag bei gleicher Zeit sogar die Quadrantenliste im "
    "Mittel 0,4 Punkte vorn, allerdings nur auf 7 von 10 Karten."
)

SO_FUNKTIONIERT = """
**Die Suche** ist für alle drei Listen dieselbe:

1. **Startlösung** mit der gierigen Kantenwahl (Greedy): immer die kürzeste Verbindung nehmen, die noch erlaubt ist.
2. **Verbessern** mit zwei einfachen Zügen. **2-opt** ersetzt zwei Verbindungen der Tour durch zwei andere. **Or-opt** nimmt ein
   kurzes Stück von bis zu drei Orten heraus und setzt es an anderer Stelle wieder ein.
3. Hilft kein Zug mehr, wird die Tour ein wenig zufällig umgebaut und neu verbessert; behalten wird das Ergebnis nur, wenn es
   kürzer ist (**Iterated Local Search**).

**Wo die Liste eingreift:** Für jeden Zug kommen als Anknüpfungspunkt nur Orte aus **der Liste** eines Ortes in Frage. Bei 2-opt ist die Verbindung dorthin
eine der zwei neuen; bei Or-opt wird das Teilstück neben einen solchen Ort gesetzt, je nach Richtung mit dem einen oder dem anderen
Ende an ihn. Die übrigen neuen Verbindungen ergeben sich daraus und müssen auf keiner Liste stehen, ebenso wenig die des zufälligen
Umbaus in Schritt 3. Fehlt eine gute Verbindung in beiden Listen ihrer Enden, kann die Suche sie nur noch nebenbei bekommen.

| Liste | Was steht drin? |
|---|---|
| **Entfernung** | die K nächsten Orte |
| **Quadranten** | aus jedem der vier Himmelsrichtungs-Viertel die bis zu K/4 nächsten (abgerundet), der Rest nach Entfernung |
| **Alpha-Nähe** | die K Orte mit dem kleinsten Alpha-Wert: Wie viel länger wird der kleinste **1-Baum**, wenn er diese Verbindung enthalten muss? (Was ein 1-Baum ist, steht beim Handbeispiel unten.) |

Alle drei bekommen **gleich viele bewertete Züge**: Jedes Mal, wenn die Suche ausrechnet, ob ein Zug die Tour kürzen würde,
zählt das als einer.
"""

SPINNER_LIVE = "Rechne Knotenpreise, drei Suchläufe und die Bezugstour für 200 Orte (wenige Sekunden) …"


def hinweis_groesse(n: int) -> str:
    """Für die Größen, für die die Kernbotschaft nicht gilt: was die Messreihe dort zeigt."""
    zaehlung = {familie: DA.haeufigkeit_effekt(n, familie) for familie in C.FAMILIEN}
    netz, m = zaehlung["netz"]
    eng, _ = zaehlung["cluster_eng"]
    alle, karten = sum(k for k, _ in zaehlung.values()), sum(z for _, z in zaehlung.values())
    anfang = "Die" if n in C.N_VORGERECHNET else f"Mit {n} Orten ist das Ihre eigene Karte; die"
    return (f"{anfang} Kernbotschaft oben gilt für {C.N_KERNBOTSCHAFT} Orte. In der Messreihe mit {n} Orten "
            f"(K = 8, 1.000 Züge je Ort) lag die Entfernungsliste auf {alle} von {karten} Karten mindestens 0,5 Punkte hinter der "
            f"besten anderen, darunter {netz} von {m} Straßennetzen und {eng} von {m} Karten mit engen Haufen.")


def tabelle_abdeckung(n: int, familie: str) -> str:
    zeilen = ["| Liste | Tourkanten in der Liste bei K = 8 | Karten mit der ganzen Tour bei K = 8 | nötiges K für die ganze Tour (Median) |",
              "|---|---|---|---|"]
    for art in L.ARTEN:
        a = DA.abdeckung(n, familie, art)
        noetig = "über 30" if a["noetig_median"] > 30 else E.zahl(a["noetig_median"], 0 if a["noetig_median"] == int(a["noetig_median"]) else 1)
        zeilen.append(f"| {C.LISTEN_TEXT[art]} | {E.zahl(a['anteil'])} % | {a['ganz']} von {a['m']} | {noetig} |")
    return "\n".join(zeilen)


def tabelle_abdeckung_alle(n: int) -> str:
    """Alle Kartenarten: Anteil bei K = 8, Karten mit der ganzen Tour, nötiges K (Median)."""
    zeilen = ["| Art der Karte | " + " | ".join(C.LISTEN_TEXT[art] for art in L.ARTEN) + " |", "|---|---|---|---|"]
    for familie in C.FAMILIEN:
        felder = []
        for art in L.ARTEN:
            a = DA.abdeckung(n, familie, art)
            noetig = "über 30" if a["noetig_median"] > 30 else E.zahl(a["noetig_median"], 0 if a["noetig_median"] == int(a["noetig_median"]) else 1)
            felder.append(f"{E.zahl(a['anteil'])} % · {a['ganz']} · {noetig}")
        zeilen.append(f"| {C.FAMILIEN_TEXT[familie]} | " + " | ".join(felder) + " |")
    return "\n".join(zeilen)


def tabelle_haeufigkeit(laenge_k: int = 8) -> str:
    """Auf wie vielen von zehn Karten liegt die Entfernungsliste mindestens 0,5 Punkte hinter der besten anderen?"""
    zeilen = ["| Art der Karte | 200 Orte | 500 Orte | 1.000 Orte |", "|---|---|---|---|"]
    for familie in C.FAMILIEN:
        felder = ["{} von {}".format(*DA.haeufigkeit_effekt(n, familie, laenge_k)) for n in C.N_WERTE]
        zeilen.append(f"| {C.FAMILIEN_TEXT[familie]} | " + " | ".join(felder) + " |")
    return "\n".join(zeilen)


def tabelle_zeit(n: int) -> str:
    zeilen = [f"Alle fünf Kartenarten mit {E.ganz(n)} Orten, Unterschied der Lücken **zur selben Zeit** in Prozentpunkten (K = 8):", "",
              "| Art der Karte | Quadranten minus Alpha (Mittel) | Quadranten kürzer auf | Entfernung minus Alpha (Mittel) | Entfernung kürzer auf |",
              "|---|---|---|---|---|"]
    for familie in C.FAMILIEN:
        q = DA.gleiche_zeit(n, familie, "quadrant", "alpha")
        d = DA.gleiche_zeit(n, familie, "distanz", "alpha")
        zeilen.append(f"| {C.FAMILIEN_TEXT[familie]} | {E.zahl(sum(q) / len(q))} | {sum(x < -1e-12 for x in q)} von {len(q)} "
                      f"| {E.zahl(sum(d) / len(d))} | {sum(x < -1e-12 for x in d)} von {len(d)} |")
    zeilen += ["", "Negativ heißt: Die erstgenannte Liste war zur selben Zeit kürzer als die Alpha-Liste."]
    return "\n".join(zeilen)


def tabelle_luecken(n: int, laenge_k: int) -> str:
    zeilen = ["| Art der Karte | Entfernung | Quadranten | Alpha-Nähe | Entfernung minus Quadranten | Quadranten besser auf | Entfernung minus Alpha | Alpha besser auf |",
              "|---|---|---|---|---|---|---|---|"]
    for familie in C.FAMILIEN:
        m = DA.mittlere_luecken(n, familie, laenge_k)
        q = DA.paar(n, familie, "distanz", "quadrant", laenge_k)
        a = DA.paar(n, familie, "distanz", "alpha", laenge_k)
        zeilen.append(f"| {C.FAMILIEN_TEXT[familie]} | {E.zahl(m['distanz'])} % | {E.zahl(m['quadrant'])} % | {E.zahl(m['alpha'])} % "
                      f"| {E.zahl(q['mittel'])} | {q['positiv']} von {q['m']} | {E.zahl(a['mittel'])} | {a['positiv']} von {a['m']} |")
    return "\n".join(zeilen)


def tabelle_streichen(n: int) -> str:
    zeilen = [f"| Art der Karte ({E.ganz(n)} Orte) | übrige Nachbarn je Ort, von {E.ganz(n - 1)} (Median über zehn Karten) | Abstand Bezugstour zur Schranke (Mittel) |",
              "|---|---|---|"]
    for familie in C.FAMILIEN:
        s = DA.streichen(n, familie)
        zeilen.append(f"| {C.FAMILIEN_TEXT[familie]} | {E.zahl(s, 0)} | {E.zahl(DA.abstand_schranke(n, familie))} % |")
    return "\n".join(zeilen)


BEZUG_ERKLAERT = {
    200: "Bezug bei 200 Orten: auf 49 von 50 Karten das bewiesene Optimum (exaktes Verfahren), auf einer die beste bekannte Tour.",
    500: "Bezug bei 500 Orten: die beste bekannte Tour (die kürzeste aus allen Läufen und einer längeren Suche mit allen drei "
         "Listen zusammen), nicht als Optimum bewiesen.",
    1000: "Bezug bei 1000 Orten: die beste bekannte Tour (die kürzeste aus allen Läufen und einer längeren Suche mit allen drei "
          "Listen zusammen), nicht als Optimum bewiesen.",
}

ALPHA_ERKLAERT = (
    "Ein **Spannbaum** verbindet alle Orte ohne Kreis. Ein **1-Baum** ist ein Spannbaum über alle Orte außer einem (hier Ort 0), "
    "dazu zwei Verbindungen dieses Orts; im **kleinsten** 1-Baum sind es die zwei kürzesten. Jede Rundreise ist selbst ein "
    "1-Baum, also ist der kleinste 1-Baum höchstens so lang wie die kürzeste Tour: eine **untere Schranke**.\n\n"
    "Der **Alpha-Wert** einer Verbindung sagt: Um so viel wird der kleinste 1-Baum länger, wenn man ihn zwingt, sie zu benutzen. "
    "Alpha = 0 heißt: Es gibt einen kleinsten 1-Baum, der sie schon enthält. Große Werte heißen, sie passt schlecht.\n\n"
    "**Knotenpreise** verschärfen das: Jeder Ort bekommt eine Zahl, die zu all seinen Verbindungen addiert wird. Jede Rundreise "
    "wird dadurch um denselben Betrag länger, die kürzeste bleibt also dieselbe. Der kleinste 1-Baum ändert sich aber: Teurere "
    "Orte bekommen weniger Verbindungen, billigere mehr. Gute Preise zwingen den 1-Baum näher an eine Tour. "
    "(Ausführlich in der Demo „Wie weit ist es höchstens noch?“ derselben Linie.)"
)

HAND_BEMERKUNG = (
    "Acht Orte in zwei Haufen, beste Tour 180. Mit der Entfernungsliste und K = 3 kennt hier kein Ort einen Ort des anderen "
    "Haufens; es gibt dann genau eine Tour (Länge 184), aus der **2-opt allein** nicht mehr herauskommt. Mit Or-opt, wie in der "
    "Suche dieser Demo, genügt von dort ein Zug zur besten Tour. Quadranten brauchen in diesem Beispiel auch K = 4."
)

STREICHEN_ERKLAERT = (
    "Eine Kandidatenliste **rät**, welche Verbindungen wichtig sind. Man kann auch **beweisen**, dass eine Verbindung unwichtig ist: "
    "Jede Rundreise mit dieser Verbindung ist mindestens so lang wie *Schranke plus Alpha-Wert*. Ist das schon mehr als eine Tour, "
    "die man kennt, dann steckt die Verbindung in keiner Tour, die so gut ist. Man darf sie streichen."
)

STREICHEN_LITERATUR = (
    "Es gibt weitere Streichregeln, zum Beispiel von Hougardy und Schroeder (2014, [arXiv 1402.7301](https://arxiv.org/abs/1402.7301)): "
    "Auf den TSPLIB-Instanzen bleiben nach ihren Angaben mit ihrem Hauptsatz etwa 30·n Kanten oder weniger übrig, mit zusätzlichen "
    "Methoden und einer Backtracking-Suche etwa 5·n. Sie sind hier nicht nachgebaut und nicht mit dieser Regel verglichen."
)

HEATMAPS = (
    "**Dieser Reiter ist nur Literatur, nichts davon ist hier nachgerechnet.**\n\n"
    "Neuere Verfahren lassen ein neuronales Netz für jede Verbindung schätzen, wie wahrscheinlich sie zur besten Tour gehört "
    "(**Heatmap**), und suchen dann mit einer zufallsgesteuerten Suche (Monte-Carlo-Baumsuche). Xia und andere (ICML 2024, "
    "[arXiv 2406.03503](https://arxiv.org/abs/2406.03503)) haben daneben eine Heatmap ohne jedes Lernen "
    "gestellt: **SoftDist**, ein Softmax über die Entfernung (je näher, desto höher der Wert). In ihrem Aufbau (gleichverteilte "
    "Orte, 1000 Stück, Abstand zur Lösung des Programms Concorde) lag SoftDist nahe an mehreren gelernten Verfahren, aber nicht vor "
    "allen:\n\n"
    "| Heatmap | Abstand zu Concorde |\n|---|---|\n| DIFUSCO (gelernt) | 1,18 % |\n| SoftDist (ohne Lernen) | 2,20 % |\n"
    "| Att-GCN (gelernt) | 2,37 % |\n| DIMES (gelernt) | 2,44 % |\n\n"
    "Die Zahlen gelten für ihre Suche und ihre Rechenzeiten. Yimeng Min, Erstautor eines der verglichenen Verfahren, widerspricht: "
    "Zeiten und Hardware seien nicht einheitlich gemessen worden ([arXiv 2406.09441](https://arxiv.org/abs/2406.09441)).\n\n"
    "**Was das mit dieser Seite zu tun hat** (eigene Überlegung): Nimmt man von einer solchen Heatmap je Ort nur die K höchsten "
    "Werte als Kandidatenliste, dann ist SoftDist genau die **Entfernungsliste**, denn ein Softmax ändert die Reihenfolge nicht. "
    "Ob eine gelernte Heatmap eine bessere Liste ergibt, wurde hier nicht gemessen."
)

GRENZEN_TABELLE = """
| Annahme in dieser Demo | Wo sie endet |
|---|---|
| Hin und zurück sind gleich lang | Mit Einbahnstraßen muss die Liste Richtungen unterscheiden (Demo „Einbahnstraßen“ derselben Linie). |
| Orte liegen in der Ebene, Abstand ist die Luftlinie | Bei Fahrzeiten auf echten Straßen gibt es keine Himmelsrichtungs-Viertel im selben Sinn; dort nicht gemessen. |
| 200 bis 1000 Orte | Größere Karten wurden nicht gemessen. |
| Eine einfache Suche mit 2-opt und Or-opt | Stärkere Verfahren mit längeren Zügen ([Lin-Kernighan](https://sebastianhanisch-lin-kernighan-demo.streamlit.app/), LKH) wurden hier nicht verglichen. |
| Die Bezugstour ist „die beste bekannte“ | Bei 500 und 1000 Orten (und auf einer Karte mit 200) ist sie nicht als Optimum bewiesen; die Lücken sind dort eher zu klein als zu groß. |
| Alpha-Listen aus näherungsweise bestimmten Knotenpreisen | Auch laut Heins und anderen (2024, [arXiv 2407.03927](https://arxiv.org/abs/2407.03927)) sind Alpha-Listen nicht unfehlbar. |
"""

ANNAHMEN = """
* Alle Karten sind erfunden und aus einem Zufalls-Seed erzeugt: gleichverteilt, geclustert, enge Haufen, ein verwackeltes Gitter
  und ein künstliches „Straßennetz“ (Orte entlang weniger Strecken). Abstände sind die Luftlinie, auf ganze Zahlen aufgerundet.
* Gemessen wurde mit 200, 500 und 1000 Orten, hin und zurück gleich lang. Größere Karten, Einbahnstraßen und Fahrzeiten auf echten
  Straßen wurden nicht gemessen.
* Die Suche ist einfach (2-opt und Or-opt). Mit längeren Zügen (Lin-Kernighan, LKH) kann sich das Bild ändern.
* Je Kartenart und Größe wurden zehn Karten gemessen. Eine einzelne Karte kann anders aussehen als das Mittel; Unterschiede von
  wenigen Zehnteln können auf anderen Karten die Richtung wechseln.
* „Gleich viel Suche“ heißt gleich viele bewertete Züge, nicht gleich viel Zeit. Der Zeitvergleich steht in einem eigenen Abschnitt.
* Die Zeiten stammen von einem einzigen Rechner, die Suche läuft in reinem Python, die Alpha-Werte mit numpy. Wie sich Vorlauf und
  Suchzeit zueinander verhalten, hängt von der Umsetzung ab.
* Die Knotenpreise sind eine Näherung (Subgradienten-Verfahren, feste Schrittzahl). Eine Gegenprobe mit anderer Schrittweite
  verschob die mittlere Lücke der Alpha-Liste bei 1000 Orten je Kartenart um bis zu 0,25 Punkte, in beide Richtungen. Auch laut
  Heins und anderen (2024, [arXiv 2407.03927](https://arxiv.org/abs/2407.03927)) sind Alpha-Listen nicht
  unfehlbar.
* Der Bezug ist bei 500 und 1000 Orten (und auf einer von 50 Karten mit 200 Orten) nicht als Optimum bewiesen; die Lücken sind dort
  eher zu klein als zu groß. Auf den Live-Karten ist der Bezug die kürzeste Tour, die diese Rechnung gefunden hat.
* Die Abdeckung bezieht sich auf **eine** Bezugstour. Gibt es mehrere gleich gute Touren, kann eine andere besser in die Liste passen.
* Gelernte Heatmaps kommen nur als Literatur vor.
* Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wurde automatisiert und in Stichproben.
"""

MATHE = r"""
Die Formeln beschreiben die Alpha-Nähe, die Streichregel und die gemessenen Größen. Die Suche selbst (2-opt, Or-opt, Iterated
Local Search) ist ein Verfahren ohne eigenes Optimierungsmodell.

| Zeichen | Bedeutung |
|---|---|
| $n$ | Zahl der Orte |
| $d_{ij}$ | Abstand zwischen den Orten $i$ und $j$ (aufgerundet) |
| $\pi_i$ | Knotenpreis des Orts $i$ |
| $c_{ij}$ | Länge mit Preisen |
| $T$ | ein 1-Baum (Spannbaum ohne Ort 0, plus zwei Kanten an Ort 0) |
| $w(\pi)$ | untere Schranke aus dem kleinsten 1-Baum |
| $\alpha_{ij}$ | Alpha-Wert der Kante $(i,j)$ |
| $U$ | Länge einer bekannten Tour |
| $K$ | Länge der Kandidatenliste |

**Länge mit Knotenpreisen**

$$c_{ij} = d_{ij} + \pi_i + \pi_j$$

**Untere Schranke** (jede Tour hat an jedem Ort genau zwei Kanten, darum wird jeder Preis zweimal gezahlt)

$$w(\pi) = \min_{T} \sum_{(i,j) \in T} c_{ij} \; - \; 2 \sum_{i} \pi_i$$

**Alpha-Wert** (kleinster 1-Baum, der die Kante enthalten muss, minus kleinster 1-Baum)

$$\alpha_{ij} = \min_{T \ni (i,j)} \sum_{e \in T} c_e \; - \; \min_{T} \sum_{e \in T} c_e$$

Für $i, j \neq 0$ ist $\alpha_{ij}$ gleich $c_{ij}$ minus die längste Kante auf dem Weg von $i$ nach $j$ im Baum. Für eine Kante
an Ort 0 ist es $c_{0j}$ minus die zweitkleinste Länge an Ort 0, mindestens 0.

**Beweisbar streichen**

$$w(\pi) + \alpha_{ij} > U \;\Longrightarrow\; (i,j) \text{ liegt in keiner Tour der Länge höchstens } U$$

**Knotenpreise finden** (Subgradienten-Verfahren): Hat Ort $i$ im 1-Baum den Grad $g_i$, wird sein Preis in Richtung $g_i - 2$ verschoben,
mit einer Schrittweite $t_k$, die über die Schritte bis auf 0 fällt.

$$\pi_i^{(k+1)} = \pi_i^{(k)} + t_k \left( g_i^{(k)} - 2 \right)$$

(Im Programm ist die Richtung zusätzlich geglättet: 0,7 mal die neue plus 0,3 mal die vorige.)

**Abdeckung:** Eine Tourkante $(i,j)$ steht in der Liste, wenn $j$ unter den $K$ Kandidaten von $i$ ist oder $i$ unter denen von $j$.

**Lücke** zur Bezugstour der Länge $B$ für eine Tour der Länge $L$:

$$\text{Lücke} = \frac{L - B}{B}$$

(in der Anzeige mal 100, also in Prozent)
"""
