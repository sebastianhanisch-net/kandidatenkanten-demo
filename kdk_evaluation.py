"""Kennzahlen und Verdikte als reine Funktionen: jede gibt (Art, Text) zurück, die App ruft `getattr(st, Art)(Text)`."""

import kdk_constants as C


def zahl(x: float, stellen: int = 2) -> str:
    """Deutsche Schreibweise mit Komma; ein gerundetes Minus-Null wird zu Null."""
    wert = round(x, stellen)
    if wert == 0:
        wert = 0.0
    return f"{wert:.{stellen}f}".replace(".", ",")


def ganz(x: int) -> str:
    """Tausenderpunkt."""
    return f"{x:,}".replace(",", ".")


def verdikt_suche(luecken: dict):
    """Merkt die Suche, welche Liste sie hat? d = Lücke der Entfernungsliste minus Lücke der besten anderen."""
    beste_andere = min(luecken["quadrant"], luecken["alpha"])
    d = round(luecken["distanz"] - beste_andere, 2)
    if d >= C.SCHWELLE_EFFEKT:
        gleich = round(luecken["quadrant"], 2) == round(luecken["alpha"], 2)
        wer = "die beiden anderen Listen" if gleich else C.LISTEN_SATZ[min(("quadrant", "alpha"), key=luecken.get)]
        return "warning", f"Auf dieser Karte endet die Entfernungsliste **{zahl(d)} Punkte weiter weg** als {wer}."
    if d <= -C.SCHWELLE_EFFEKT:
        return "info", f"Hier ist die Entfernungsliste **{zahl(-d)} Punkte besser** als beide anderen."
    return "success", (f"Hier liegen die Entfernungsliste und die beste andere Liste **weniger als "
                       f"{zahl(C.SCHWELLE_EFFEKT, 1)} Punkte** auseinander.")


def verdikt_liste(art: str, k: int, n: int, fehlend: int):
    """Was steht in der Liste? Wie viele Kanten der Bezugstour fehlen bei dieser Liste und Länge."""
    if fehlend == 0:
        return "success", f"**Alle {ganz(n)} Kanten** der Tour sind drin ({C.LISTEN_TEXT[art]}, K = {k})."
    anteil = zahl(100.0 * (n - fehlend) / n, 1)
    verb = "fehlt" if fehlend == 1 else "fehlen"
    return "warning", (f"{anteil} % der Tourkanten stehen in der Liste, **{ganz(fehlend)} {verb}**: "
                       f"Die Tour ist **nicht** drin ({C.LISTEN_TEXT[art]}, K = {k}).")


def verdikt_laenge(art: str, a99, voll, k_max: int = 30):
    """Wie lang muss die Liste sein? `a99`: K, ab dem 99 % der Kanten drin sind; `voll`: K, ab dem die ganze Tour drin ist."""
    wer = C.LISTEN_TEXT[art]
    if a99 is None:
        return "warning", f"{wer}: Auch mit K = {k_max} sind keine 99 % der Kanten verlässlich drin."
    if voll is None:
        return "warning", f"{wer}: Ab K = {a99} sind 99 % der Kanten drin, die ganze Tour auch mit K = {k_max} nicht."
    if voll == a99:
        return "success", f"{wer}: Ab K = {a99} sind 99 % und zugleich die ganze Tour drin."
    return "info", f"{wer}: Ab K = {a99} sind 99 % der Kanten drin, die ganze Tour **erst ab K = {voll}**."


def verdikt_gleiche_zeit(differenzen: list):
    """Quadranten gegen Alpha bei gleicher Zeit. `differenzen`: je Karte Lücke(Quadranten) minus Lücke(Alpha)."""
    m = len(differenzen)
    mittel = sum(differenzen) / m
    if round(abs(mittel), 2) < C.SCHWELLE_ZEIT:
        return "info", f"Zur gleichen Zeit **kein nennenswerter Unterschied** (im Mittel unter {zahl(C.SCHWELLE_ZEIT, 1)} Punkten, {m} Karten)."
    wer = "die Quadrantenliste" if mittel < 0 else "die Alpha-Liste"
    k = sum((x < -1e-12) if mittel < 0 else (x > 1e-12) for x in differenzen)
    if 10 * k >= 9 * m:
        satz = f"Zur gleichen Zeit liegt **{wer} vorn**, im Mittel um {zahl(abs(mittel))} Punkte ({k} von {m} Karten)."
        if round(abs(mittel), 2) == C.SCHWELLE_ZEIT:   # genau an der Schwelle: nicht als klarer Befund zeigen
            return "info", satz + " Das ist **genau an der Schwelle** der Regel; ein neuer Zeitmesslauf kann das ändern."
        return "success", satz
    return "warning", f"Im Mittel {zahl(abs(mittel))} Punkte für {wer}, aber nur auf {k} von {m} Karten: **nicht verlässlich**."


def verdikt_hand(k_mit: int, k_ohne: int, k_entfernung: int):
    """Handbeispiel: wie lang muss jede Liste sein, damit die ganze beste Tour darin steht?"""
    return "success", (f"Mit Knotenpreisen reicht **K = {k_mit}**, ohne K = {k_ohne}, nach Entfernung K = {k_entfernung}.")


def satz_serie(n: int, familie: str, mittel: dict, haeufig: int, m: int, laenge_k: int, budget: int) -> str:
    """Einordnung einer einzelnen Karte: Mittel und Häufigkeit über die zehn Karten dieser Zelle."""
    teile = ", ".join(f"{C.LISTEN_TEXT[art]} {zahl(mittel[art])} %" for art in ("distanz", "quadrant", "alpha"))
    return (f"Das ist eine einzelne Karte. Über zehn Karten dieser Art mit {ganz(n)} Orten (K = {laenge_k}, "
            f"{ganz(100 * budget)} Züge je Ort) liegen die Listen im Mittel bei: {teile}. Einen Effekt von mindestens "
            f"0,5 Punkten gegen die beste andere Liste gab es auf **{haeufig} von {m}** Karten.")
