# Welche Nachbarn muss man kennen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kandidatenkanten-demo.streamlit.app/)**

Ein Stück der Konzepte-Linie „Rundreise“: Wer eine große Rundreise (Traveling Salesman Problem, TSP) Schritt für Schritt verbessert, probiert meist nicht jede Verbindung aus, sondern schaut je Ort nur auf eine kurze **Kandidatenliste**. Die Demo vergleicht drei Arten, diese Liste zu füllen: die nächsten Orte, die nächsten Orte aus jeder Himmelsrichtung (**Quadranten**) und die **Alpha-Nähe** aus dem 1-Baum (nach Helsgaun).

**Das Ergebnis in einem Satz** (1000 Orte, zehn Karten je Kartenart, K = 8, Suche mit 2-opt und Or-opt, 1000 Züge je Ort): Nur die 8 nächsten Orte zu kennen, kostet im Mittel auf dem Straßennetz rund 1,6 % und bei engen Haufen rund 0,8 % Tourlänge gegenüber einer Liste, die in jede Himmelsrichtung schaut, mit großen Unterschieden von Karte zu Karte; auf gleichmäßig verteilten Orten ist es egal.

## Warum dieses Problem

Die Kandidatenliste ist eine Entscheidung, die man selten sieht: Was nicht in der Liste steht, findet die Suche höchstens nebenbei. Die naheliegende Wahl, die K nächsten Orte, übersieht vor allem die langen Verbindungen, die eine Rundreise von einem Haufen zum nächsten braucht. Die Frage der Demo: Merkt man das an der Tourlänge, und wenn ja, wo?

## Modell

* Orte in der Ebene, Abstand = Luftlinie, auf ganze Zahlen aufgerundet. Fünf erfundene Kartenarten: gleichverteilt, geclustert, enge Haufen, Gitter mit Rauschen, ein künstliches „Straßennetz“ (Orte entlang weniger Strecken).
* Eine **Liste** gibt jedem Ort K andere Orte. Der **Kandidatengraph** enthält eine Verbindung, wenn sie in mindestens einer der beiden Listen ihrer Enden steht.
* **Entfernung:** die K nächsten Orte. **Quadranten:** aus jedem der vier Viertel (nach rechts oder links, nach oben oder unten) die bis zu K/4 nächsten (abgerundet), den Rest nach Entfernung. **Alpha-Nähe:** die K Orte mit dem kleinsten Alpha-Wert, also der Mehrlänge des kleinsten 1-Baums, wenn er diese Verbindung enthalten muss; die Knotenpreise dafür kommen aus einem Subgradienten-Verfahren.

Die Formeln stehen im Abschnitt „📐 Mathematische Formulierung“ der App.

## Methodik

* **Suche** (für alle drei Listen dieselbe): gierige Kantenwahl als Start, dann 2-opt und Or-opt mit Kandidatenliste, dann Iterated Local Search (kleiner zufälliger Umbau, behalten nur bei Verbesserung). Gleicher Zufalls-Seed für alle drei Listen.
* **Zähleinheit:** bewerteter Zug (jede berechnete Längenänderung zählt 1). Budget der Messreihe: 1000 Züge je Ort.
* **Messreihe:** je Kartenart zehn Karten (Zufalls-Seeds 100000 bis 100009) mit 200, 500 und 1000 Orten, K = 5, 8 und 12.
* **In der App:** Bei 500 und 1000 Orten wählt man eine dieser zehn Karten, die Läufe sind gespeichert. Nur bei 200 Orten wird live gerechnet, mit frei wählbarem Zufalls-Seed.
* **Bezug:** die kürzeste Tour aus allen Läufen plus eine längere Suche mit allen drei Listen zusammen. In der Messreihe wurden die Karten mit 200 Orten zusätzlich exakt gelöst (49 von 50 bewiesen); nur bei diesen heißt der Bezug Optimum.
* **Lücke:** wie viel Prozent eine Tour länger ist als der Bezug.

## Befunde (gemessen, keine Behauptungen)

Die Zahlen der Abschnitte 1 bis 5 stammen aus der gespeicherten Messreihe (`daten/`, Zufalls-Seeds 100000 bis 100009) und werden in `tests/test_claims.py` nachgerechnet; die vollständige Ausgabe steht in `tools/auswertung_ausgabe.txt`. Die Abstimmung der Knotenpreise in Abschnitt 6 lief auf anderen Karten.

### 1. Merkt die Suche, welche Liste sie hat? (1000 Orte, K = 8, 1000 Züge je Ort)

Mittlere Lücke zur besten bekannten Tour; „minus“-Spalten in Prozentpunkten, positiv heißt: die zweitgenannte Liste ist besser.

<!-- T:luecken_1000 -->
| Art der Karte | Entfernung | Quadranten | Alpha-Nähe | Entfernung minus Quadranten | Quadranten besser auf | Entfernung minus Alpha | Alpha besser auf |
|---|---|---|---|---|---|---|---|
| gleichverteilt | 0,51 % | 0,45 % | 0,34 % | 0,05 | 5 von 10 | 0,17 | 8 von 10 |
| geclustert | 0,58 % | 0,36 % | 0,32 % | 0,23 | 8 von 10 | 0,27 | 10 von 10 |
| enge Haufen | 1,46 % | 0,65 % | 0,70 % | 0,80 | 9 von 10 | 0,76 | 7 von 10 |
| Gitter mit Rauschen | 0,18 % | 0,21 % | 0,19 % | -0,03 | 4 von 10 | -0,01 | 3 von 10 |
| Straßennetz | 1,98 % | 0,38 % | 0,62 % | 1,60 | 8 von 10 | 1,36 | 7 von 10 |
<!-- /T -->

* **Straßennetz:** Mit der Entfernungsliste ist die Tour im Mittel 1,60 Punkte länger als mit Quadranten (auf 8 von 10 Karten länger).
* **Enge Haufen:** 0,80 Punkte (9 von 10 Karten), aber der Median ist nur 0,34: Auf den meisten Karten ist der Unterschied kleiner als das Mittel.
* **Gleichverteilt, geclustert, Gitter:** 0,05, 0,23 und −0,03 Punkte.
* **Quadranten gegen Alpha-Nähe:** bei 1000 Orten und gleich vielen Zügen in allen fünf Kartenarten höchstens 0,24 Punkte Unterschied im Mittel. Bei anderen Größen kann es mehr sein (500 Orte, enge Haufen: 1,02 Punkte).
* **Listenlänge:** Mit K = 5 wächst der Abstand Entfernung minus Quadranten auf dem Straßennetz auf 1,92 und bei engen Haufen auf 1,29 Punkte; mit K = 12 sind es 0,72 und 1,02.

### 2. Andere Größen

500 Orte:

<!-- T:luecken_500 -->
| Art der Karte | Entfernung | Quadranten | Alpha-Nähe | Entfernung minus Quadranten | Quadranten besser auf | Entfernung minus Alpha | Alpha besser auf |
|---|---|---|---|---|---|---|---|
| gleichverteilt | 0,49 % | 0,32 % | 0,29 % | 0,17 | 5 von 10 | 0,20 | 7 von 10 |
| geclustert | 0,41 % | 0,57 % | 0,35 % | -0,16 | 4 von 10 | 0,05 | 5 von 10 |
| enge Haufen | 4,55 % | 1,24 % | 0,22 % | 3,31 | 8 von 10 | 4,33 | 9 von 10 |
| Gitter mit Rauschen | 0,16 % | 0,24 % | 0,14 % | -0,08 | 2 von 10 | 0,02 | 5 von 10 |
| Straßennetz | 1,02 % | 0,30 % | 0,14 % | 0,72 | 7 von 10 | 0,88 | 6 von 10 |
<!-- /T -->

200 Orte:

<!-- T:luecken_200 -->
| Art der Karte | Entfernung | Quadranten | Alpha-Nähe | Entfernung minus Quadranten | Quadranten besser auf | Entfernung minus Alpha | Alpha besser auf |
|---|---|---|---|---|---|---|---|
| gleichverteilt | 0,39 % | 0,28 % | 0,19 % | 0,12 | 4 von 10 | 0,21 | 6 von 10 |
| geclustert | 0,64 % | 0,43 % | 0,04 % | 0,21 | 4 von 10 | 0,60 | 6 von 10 |
| enge Haufen | 1,47 % | 0,05 % | 0,01 % | 1,42 | 7 von 10 | 1,46 | 7 von 10 |
| Gitter mit Rauschen | 0,37 % | 0,29 % | 0,18 % | 0,08 | 4 von 10 | 0,19 | 5 von 10 |
| Straßennetz | 0,31 % | 0,14 % | 0,02 % | 0,17 | 3 von 10 | 0,29 | 4 von 10 |
<!-- /T -->

Auf wie vielen von zehn Karten liegt die Entfernungsliste mindestens 0,5 Punkte hinter der besten anderen (K = 8)?

<!-- T:effekt_karten -->
| Art der Karte | 200 Orte | 500 Orte | 1.000 Orte |
|---|---|---|---|
| gleichverteilt | 2 von 10 | 2 von 10 | 1 von 10 |
| geclustert | 4 von 10 | 1 von 10 | 1 von 10 |
| enge Haufen | 3 von 10 | 7 von 10 | 3 von 10 |
| Gitter mit Rauschen | 2 von 10 | 0 von 10 | 0 von 10 |
| Straßennetz | 2 von 10 | 3 von 10 | 6 von 10 |
<!-- /T -->

Bei 500 Orten trifft es die engen Haufen am stärksten (Entfernung minus Quadranten im Mittel 3,31 Punkte); auf dem Straßennetz ist das Mittel dort 0,72, der Median aber nur 0,03. Bei 200 Orten liegt die Entfernungsliste nur auf 13 von 50 Karten mindestens 0,5 Punkte zurück.

### 3. Fast alle Kanten ist nicht die Tour (1000 Orte)

Je Feld: Anteil der Tourkanten in der Liste bei K = 8 · Karten (von 10) mit der **ganzen** Tour · nötiges K für die ganze Tour (Median, geprüft bis 30).

<!-- T:abdeckung_1000 -->
| Art der Karte | Entfernung | Quadranten | Alpha-Nähe |
|---|---|---|---|
| gleichverteilt | 99,57 % · 2 · 11 | 99,76 % · 1 · 10 | 99,96 % · 8 · 6,5 |
| geclustert | 99,74 % · 1 · 11,5 | 99,81 % · 2 · 9,5 | 99,97 % · 7 · 7 |
| enge Haufen | 98,95 % · 0 · über 30 | 99,56 % · 0 · 12,5 | 99,86 % · 5 · 8 |
| Gitter mit Rauschen | 100,00 % · 10 · 6,5 | 99,99 % · 9 · 6 | 100,00 % · 10 · 5 |
| Straßennetz | 98,70 % · 0 · über 30 | 99,51 % · 0 · 16 | 99,84 % · 3 · über 30 |
<!-- /T -->

Die 8 nächsten Orte enthalten auf jeder der 50 Karten über 98 % der Tourkanten, aber außer auf dem Gitter nur auf 3 von 40 Karten alle.

### 4. Was kostet das Wissen?

Die Alpha-Liste braucht Vorlauf: bei 1000 Orten im Median 3,8 s für Knotenpreise und Alpha-Werte, die Suche selbst (1000 Züge je Ort) 1,8 s (Messrechner, Suche in reinem Python). Zur selben Zeit verglichen:

<!-- T:zeit_1000 -->
Alle fünf Kartenarten mit 1.000 Orten, Unterschied der Lücken **zur selben Zeit** in Prozentpunkten (K = 8):

| Art der Karte | Quadranten minus Alpha (Mittel) | Quadranten kürzer auf | Entfernung minus Alpha (Mittel) | Entfernung kürzer auf |
|---|---|---|---|---|
| gleichverteilt | -0,07 | 8 von 10 | -0,01 | 4 von 10 |
| geclustert | -0,08 | 6 von 10 | 0,13 | 3 von 10 |
| enge Haufen | -0,36 | 8 von 10 | 0,24 | 5 von 10 |
| Gitter mit Rauschen | -0,10 | 9 von 10 | -0,10 | 9 von 10 |
| Straßennetz | -0,42 | 7 von 10 | 1,07 | 3 von 10 |

Negativ heißt: Die erstgenannte Liste war zur selben Zeit kürzer als die Alpha-Liste.
<!-- /T -->

Der Vorsprung der Quadrantenliste auf dem Straßennetz (0,42 Punkte) und bei engen Haufen (0,36) zeigt sich nur auf 7 beziehungsweise 8 von 10 Karten; nach der vorab festgelegten Regel (im Mittel mindestens 0,1 Punkte und 9 von 10 Karten in dieselbe Richtung) ist er nicht verlässlich. Die einzige Zelle mit verlässlichem Vorsprung ist das Gitter, und dort liegt er an der Schwelle der Regel (0,10 Punkte, 9 von 10); ein neuer Zeitmesslauf kann das ändern. Umgekehrt ist die Alpha-Liste bei gleicher Zeit in keiner der 15 Zellen (fünf Kartenarten, drei Größen) verlässlich besser als die Quadrantenliste.

### 5. Beweisbar streichen

Eine Verbindung liegt in keiner Tour, die so kurz ist wie eine bekannte, wenn *Schranke plus Alpha-Wert* länger ist als diese Tour. Übrig bleiben:

<!-- T:streichen_1000 -->
| Art der Karte (1.000 Orte) | übrige Nachbarn je Ort, von 999 (Median über zehn Karten) | Abstand Bezugstour zur Schranke (Mittel) |
|---|---|---|
| gleichverteilt | 184 | 1,05 % |
| geclustert | 217 | 1,14 % |
| enge Haufen | 138 | 1,12 % |
| Gitter mit Rauschen | 91 | 0,51 % |
| Straßennetz | 331 | 1,98 % |
<!-- /T -->

<!-- T:streichen_200 -->
| Art der Karte (200 Orte) | übrige Nachbarn je Ort, von 199 (Median über zehn Karten) | Abstand Bezugstour zur Schranke (Mittel) |
|---|---|---|
| gleichverteilt | 12 | 0,87 % |
| geclustert | 8 | 0,32 % |
| enge Haufen | 15 | 0,29 % |
| Gitter mit Rauschen | 7 | 0,39 % |
| Straßennetz | 14 | 1,04 % |
<!-- /T -->

Bei 1000 Orten bleiben je Ort im Median zwischen 91 und 331 Nachbarn, also viel mehr als in einer Liste mit 8: Diese einfache Streichregel ersetzt die Kandidatenliste dort nicht. Auf keiner der 150 Karten wurde eine Kante der Bezugstour gestrichen.

### 6. Knotenpreise

Die Alpha-Liste hängt an den Knotenpreisen.

* **Schrittweite:** auf eigenen Abstimm-Karten gewählt (Zufalls-Seeds 9000 bis 9002, nicht die Mess-Karten): Faktor 12, 3000 Schritte (`tools/abstimmung_ausgabe.txt`, `tools/abstimmung_nachtrag.txt`). Ein mehr als dreimal so langer Aufstieg (10000 Schritte) brachte auf fünf Abstimm-Karten mit 1000 Orten (eine je Art, Zufalls-Seed 9000) höchstens 0,37 % mehr Schranke.
* **Gegenprobe mit Faktor 5** (1000 Orte, K = 8): Die mittlere Lücke der Alpha-Liste ändert sich je Kartenart um 0,04 bis 0,25 Punkte, in beide Richtungen (enge Haufen 0,45 statt 0,70 %, Straßennetz 0,80 statt 0,62 %). Die Kernbotschaft vergleicht Entfernung und Quadranten und hängt davon nicht ab.
* **Ohne Knotenpreise** enthält die Alpha-Liste weniger Tourkanten (Straßennetz, 1000 Orte, K = 8: 99,13 % statt 99,84 %).

## Ehrliche Grenzen

<!-- T:annahmen -->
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
  Heins und anderen (2024, [arXiv 2407.03927](https://arxiv.org/html/2407.03927v1); nur in Teilen gelesen) sind Alpha-Listen nicht
  unfehlbar.
* Der Bezug ist bei 500 und 1000 Orten (und auf einer von 50 Karten mit 200 Orten) nicht als Optimum bewiesen; die Lücken sind dort
  eher zu klein als zu groß. Auf den Live-Karten ist der Bezug die kürzeste Tour, die diese Rechnung gefunden hat.
* Die Abdeckung bezieht sich auf **eine** Bezugstour. Gibt es mehrere gleich gute Touren, kann eine andere besser in die Liste passen.
* Gelernte Heatmaps kommen nur als Literatur vor.
* Idee, Modell, Code und Erklärtexte sind KI-gestützt entstanden; geprüft wurde automatisiert und in Stichproben.
<!-- /T -->

## Befunde und Korrekturen gegenüber dem Plan

Vor dem Bau gab es eine Vormessung. Im Bau wurde alles mit den Modulen dieser Demo neu gemessen, mit anderen Knotenpreisen (Schrittfaktor 12 statt 8). Die Karten und die Suche sind dieselbe Bauart; wo die neue Messung anders ausfiel, wurde die Aussage geändert.

| Aussage der Vormessung | Neue Messung |
|---|---|
| „Auf Straßennetzen und engen Haufen im Mittel rund 1 % länger“ | Straßennetz 1,60 Punkte, enge Haufen 0,80. Die Seite nennt beide Zahlen einzeln. |
| Die Entscheidungsregel (im Mittel mindestens 0,5 Punkte und 9 von 10 Karten in dieselbe Richtung; 1000 Orte, K = 8) war in drei Zellen erfüllt | Nur noch in einer (enge Haufen, Entfernung gegen Quadranten). Auf dem Straßennetz ist der Abstand größer geworden, zeigt aber nur auf 8 von 10 Karten in diese Richtung. |
| „Bei gleicher Zeit war auf dem Straßennetz die Quadrantenliste besser“ | Im Mittel weiterhin (0,42 Punkte), aber nur auf 7 von 10 Karten: nicht verlässlich. |
| Bei 200 Orten Effekt auf 1 von 10 Straßennetzen und 2 von 10 Karten mit engen Haufen | 2 und 3 von 10. |
| Beweisbar streichen bei 1000 Orten: übrig 98 (Gitter), 221 (gleichverteilt), 537 (enge Haufen) Nachbarn je Ort | 91, 184 und 138. Bei engen Haufen liegt das zum großen Teil an den besseren Knotenpreisen; beim Gitter und bei gleichverteilten Orten ändert der Schrittfaktor fast nichts; woher dort der Unterschied zur Vormessung kommt, ist offen. |
| Im Handbeispiel bleibt die Suche mit der kurzen Entfernungsliste in einer Tour hängen | Das gilt für 2-opt allein. Mit Or-opt, wie in der Suche dieser Demo, genügt ein Zug aus dieser Tour heraus. |

## Tests

260 Tests, in Gruppen:

* **Handbeispiel und kleine Instanzen:** Listen, Alpha-Werte, Abdeckung und Streichregel auf Karten, die man von Hand nachrechnen kann.
* **Orakel gegen die Definition:** Alpha-Werte gegen das Aufzählen aller 1-Bäume, Schranke gegen alle Touren, Quadrantenregel und Abdeckung neu aus der Beschreibung.
* **Aussagen:** die Zahlen aus dieser README und der App werden aus `daten/` nachgerechnet, einzelne Karten komplett neu gerechnet.
* **Verdikte, Presets, Ansichten:** jedes Verdikt an seinen Schwellen; jedes Preset zeigt, was sein Name sagt; die App läuft im Streamlit-AppTest in allen Ansichten und an den Reglergrenzen.
* **Kopien:** die gemeinsamen Module der Linie gegen eingefrorene Werte.

```bash
pip install -r requirements-dev.txt
pytest tests/ -q
```

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `kdk_alpha.py` | Alpha-Werte, Knotenpreise (Voreinstellung), erzwungener 1-Baum |
| `kdk_listen.py` | die drei Kandidatenlisten und der Kandidatengraph |
| `kdk_abdeckung.py` | Anteil und „ganze Tour“, nötiges K, Streichregel |
| `kdk_messung.py` | eine Karte durchrechnen (Messreihe und Live-Karten) |
| `kdk_daten.py` | die gespeicherte Messreihe laden und zusammenfassen |
| `kdk_ansicht.py` | eine Karte für die App, vorgerechnet oder live |
| `kdk_evaluation.py` | Verdikte als reine Funktionen |
| `kdk_texts.py` | Texte und Tabellen der App |
| `kdk_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `kdk_presets.py`, `kdk_constants.py`, `kdk_layout.py` | Presets und Permalink, Konstanten, fester Kopf |
| `kdk_basis.py`, `kdk_rng.py`, `kdk_suche.py`, `kdk_baum.py` | Kopien der gemeinsamen Module der Linie: Karten, Zufallszahlen, Suche, 1-Baum und Subgradient |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `daten/` | die Messreihe: je Karte Längen, Zwischenstände, Zeiten, Abdeckung, Knotenpreise, Bezugstour |
| `tools/kdk_abstimmen.py` | Schrittfaktor der Knotenpreise auf eigenen Abstimm-Karten wählen (Ausgaben `abstimmung_*.txt`) |
| `tools/kdk_make_tables.py` | Messreihe erzeugen und mit `--check` nachrechnen; Entscheidungsregeln im Kopf |
| `tools/kdk_auswertung.py` | alle Kennzahlen als Text (`auswertung_ausgabe.txt`) |
| `tools/kdk_readme_tabellen.py` | die Tabellen dieser README aus der Messreihe einsetzen, mit `--check` vergleichen |
| `tools/kdk_laufzeit.py` | Rechenzeit der App je Klick messen (`laufzeit_ausgabe.txt`) |
| `tools/kdk_gegenprobe.py` | die bewiesenen Optima mit CP-SAT gegenprüfen: 42 bestätigt, bei 7 kein Beweis in der Zeit, keine Widersprüche (`gegenprobe_ausgabe.txt`) |
| `tools/kdk_loeser.py`, `tools/kdk_trennung.py` | exakter Löser (Kopien), nur für den Erzeuger |
| `tests/` | Handbeispiel, Orakel, Randfälle, Kopie-Prüfung, Aussagen, Verdikte, Presets, Layout, AppTest, Footer, Importe |

## Bewusst nicht umgesetzt

* **Lin-Kernighan / LKH:** Tiefere Züge können ändern, wie sehr es auf die Liste ankommt; das ist hier nicht gemessen. Wie Lin-Kernighan Listen nutzt, zeigt die [Lin-Kernighan-Demo](https://sebastianhanisch-lin-kernighan-demo.streamlit.app/).
* **Weitere Listenarten** (POPMUSIC, Delaunay-Dreiecke, Kanten aus mehreren guten Touren).
* **Gelernte Heatmaps:** in der App nur als Literatur, nichts nachgebaut.
* **Weitere Streichregeln** (Hougardy und Schroeder).

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Rundreise: Start, Schranke, Beweis, Einbahn](https://sebastianhanisch.net/konzepte-rundreise.html).
