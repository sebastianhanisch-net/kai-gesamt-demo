"""Die Aussagen der Vormessung (G1 bis G5) mit denselben Schwellen auf den vorgerechneten Werten, und die Urteils-Texte der Seite.

Die Rechnungen stehen hier als reine Funktionen auf den vorgerechneten Werten (`precomputed.json`), die Urteile (`verdict_*`) als reine Funktionen
`-> (Art, Text)` auf deren Ergebnissen; `tests/test_verdicts.py` prüft sie an handgesetzten Werten, `tests/test_kontrolle_zahlen.py` die Rechnungen gegen
die Rohdaten der Bestätigungsmessung. Die Vergleiche sind gepaart über die Zufalls-Seeds; Läufe, die verklemmt oder fehlgeschlagen sind (None), fallen aus allen gepaarten Seiten weg.
Pp heißt Prozentpunkte von U₀, dem Umschlag desselben Zufalls-Seeds im Bezugsfall R0 (Lkw bei Last*, kein Lager, kein Zug).
**G2 ist verfehlt und wird hier als verfehlt ausgewiesen, nicht umgedeutet.**
"""

import math

import ges_constants as C
import ges_evaluation as ev

EINST = C.EINST                                        # die sechs Einstellungen: 3 Bauarten × 3 und 6 Fahrzeuge je Brücke
BETRIEBE = C.BETRIEBE
K = ev.komma
SPAN_REGEL = {"G1": "B1", "G2": "B2", "G3": "B3"}      # Zellenname → Bahnregel der Fälle mit Lager, Lkw und Zug


def zz(d, betrieb, e, name, feld="ganz") -> list:
    """Die Werte aller Zufalls-Seeds einer Zelle (Betrieb, (Bauart, Fahrzeuge), Name des Falls)."""
    return d["zellen"]["%s|%s|%d|%s" % (betrieb, e[0], e[1], name)][feld]


def reihen(d, betrieb, e, namen, feld="ganz") -> list:
    """Je Zufalls-Seed ein Tupel der Werte der genannten Zellen; Seeds, in denen eine Zelle verklemmt oder fehlgeschlagen ist (None), entfallen für alle."""
    return [t for t in zip(*[zz(d, betrieb, e, n, feld) for n in namen], strict=True) if None not in t]


def m(xs) -> float:
    return ev.mittel(ev.beendet(xs))


def m_oder_none(xs):
    """Mittel über die vorhandenen Werte; None, wenn es keinen gibt (zum Beispiel Umstapelungen des Schiffs beim Löschen)."""
    w = ev.beendet(xs)
    return ev.mittel(w) if w else None


def verlust_je_seed(d, betrieb, e, name) -> list:
    """100 · (1 − U / U₀) je Zufalls-Seed, U₀ der Bezugsfall R0 desselben Zufalls-Seeds."""
    return [100 * (1 - u / u0) for u, u0 in reihen(d, betrieb, e, (name, C.BEZUG))]


def verlust(d, betrieb, e, name) -> float:
    return ev.mittel(verlust_je_seed(d, betrieb, e, name))


def anteil(d, betrieb, e, name) -> float:
    """Anteil der Züge, die ihre Frist gehalten haben: Mittel der Anteile je Lauf."""
    return m(zz(d, betrieb, e, name, "frist_gehalten"))


def stunden(d, betrieb, e, name, feld="zugdauer_mittel_s") -> float:
    return m(zz(d, betrieb, e, name, feld)) / 3600


def _je_einst(f) -> float:
    """Mittel über die sechs Einstellungen."""
    return ev.mittel([f(e) for e in EINST])


def bis(xs, stellen=1, einheit="", mit_vorzeichen=False) -> str:
    """„a bis b“ (kleinster bis größter Wert); sind beide gerundet gleich, steht nur ein Wert."""
    f = ev.vorzeichen if mit_vorzeichen else ev.tausend
    lo, hi = f(min(xs), stellen), f(max(xs), stellen)
    return "%s%s" % (lo if lo == hi else "%s bis %s" % (lo, hi), (" " + einheit) if einheit else "")


def n_von(n: int, von: int = len(EINST)) -> str:
    return "%d von %d" % (n, von)


def e_text(e) -> str:
    return "%s, %d Fahrzeuge je Brücke" % (C.BAUART_KURZ[e[0]], e[1])


def e_lang(e) -> str:
    return "%s mit %d Fahrzeugen je Brücke" % (C.BAUART_KURZ[e[0]], e[1])


def _p(xs, stellen=1) -> str:
    """Anteile (0 bis 1) als Prozent: „a bis b“."""
    return bis([100 * x for x in xs], stellen)


# ------------------------------------------------------------------ die Aussagen (je Betrieb eine Liste über die sechs Einstellungen)

def g1(d) -> dict:
    """Die Verluste addieren sich nicht: W = V(G2) − (V(L) + V(Z)) je Zufalls-Seed gepaart (Pp von U₀); „deutlich“ heißt |W| mindestens 1 Pp und mindestens 2 Standardfehler. Das Vorzeichen zählt nicht für die Erfüllung."""
    aus = {}
    for b in BETRIEBE:
        aus[b] = []
        for e in EINST:
            zeilen = reihen(d, b, e, ("G2", "L", "Z", C.BEZUG))
            v2 = [100 * (1 - x[0] / x[3]) for x in zeilen]
            vl = [100 * (1 - x[1] / x[3]) for x in zeilen]
            vz = [100 * (1 - x[2] / x[3]) for x in zeilen]
            w = [a - (p + q) for a, p, q in zip(v2, vl, vz, strict=True)]
            summe = ev.mittel(vl) + ev.mittel(vz)
            aus[b].append({"e": e, "v_g2": ev.mittel(v2), "v_l": ev.mittel(vl), "v_z": ev.mittel(vz), "summe": summe, "w": ev.mittel(w), "se": ev.standardfehler(w),
                           "verhaeltnis": ev.mittel(v2) / summe, "ok": abs(ev.mittel(w)) >= C.DEUTLICH_PP and abs(ev.mittel(w)) >= C.DEUTLICH_SE * ev.standardfehler(w)})
    return aus


def g2(d) -> dict:
    """Lkw verlieren im Lager Zeit durch das Umstapeln: Kranwartezeit der Lkw im Fall L gegen R0 mindestens 10 % länger und mindestens 2 Standardfehler. **Verfehlt** (über der Schwelle nur beim Laden; im Löschen klein, aber unter der Schwelle)."""
    aus = {}
    for b in BETRIEBE:
        aus[b] = []
        for e in EINST:
            zeilen = reihen(d, b, e, (C.BEZUG, "L"), "lkw_kran_s")
            diff = [y - x for x, y in zeilen]
            w0 = ev.mittel([x for x, _ in zeilen])
            aus[b].append({"e": e, "w0": w0, "w1": ev.mittel([y for _, y in zeilen]), "diff": ev.mittel(diff), "se": ev.standardfehler(diff), "prozent": 100 * ev.mittel(diff) / w0,
                           "se_zahl": ev.mittel(diff) / ev.standardfehler(diff),
                           "ok": ev.mittel(diff) >= C.DEUTLICH_WARTEN_PROZENT / 100 * w0 and ev.mittel(diff) >= C.DEUTLICH_SE * ev.standardfehler(diff)})
    return aus


def g3(d) -> dict:
    """Umstapeln kippt die Frist des Zuges nicht: B2 mit Lager (G2) hält die Frist in mindestens 90 % der Züge. Je Betrieb: Zahl der Einstellungen unter und über 90 %; „kippt“, wenn in einem Betrieb
    mindestens 2 von 6 darunter liegen, „hält weiter“, wenn in beiden Betrieben mindestens 5 von 6 mindestens 90 % halten, sonst „gemischt“. B3 mit Lager (G3) wird nur berichtet."""
    je = {}
    for b in BETRIEBE:
        je[b] = []
        for e in EINST:
            groesste = max(x for x in zz(d, b, e, "G2", "zugdauer_max_s") if x is not None) / 3600
            je[b].append({"e": e, "b2": anteil(d, b, e, "G2"), "b3": anteil(d, b, e, "G3"), "b1": anteil(d, b, e, "G1"), "z": anteil(d, b, e, "Z"),
                          "dauer_b2": stunden(d, b, e, "G2"), "dauer_b2_max": stunden(d, b, e, "G2", "zugdauer_max_s"), "dauer_b2_groesste": groesste,
                          "dauer_z": stunden(d, b, e, "Z"), "dauer_z_max": stunden(d, b, e, "Z", "zugdauer_max_s"),
                          "kran_z": m(zz(d, b, e, "Z", "zug_kranarbeit_min")), "kran_g2": m(zz(d, b, e, "G2", "zug_kranarbeit_min")),
                          "dauer_b3": stunden(d, b, e, "G3"), "ok": anteil(d, b, e, "G2") >= C.HALTEN})
    unter = {b: sum(1 for x in je[b] if not x["ok"]) for b in BETRIEBE}
    ueber = {b: sum(1 for x in je[b] if x["ok"]) for b in BETRIEBE}
    urteil = "kippt" if any(unter[b] >= 2 for b in BETRIEBE) else ("hält weiter" if all(ueber[b] >= C.MEHRHEIT_G2 for b in BETRIEBE) else "gemischt")
    b3_unter = {b: sum(1 for x in je[b] if x["b3"] < C.HALTEN) for b in BETRIEBE}
    return {"je": je, "unter": unter, "ueber": ueber, "urteil": urteil, "b3_unter": b3_unter}


def g5(d) -> dict:
    """Die Rangfolge der Bahnregeln bleibt: V(G1) < V(G3) < V(G2) (Mittel über die Zufalls-Seeds) in mindestens 5 von 6 Einstellungen je Betrieb."""
    aus = {}
    for b in BETRIEBE:
        aus[b] = []
        for e in EINST:
            v1, v3, v2 = (verlust(d, b, e, n) for n in ("G1", "G3", "G2"))
            aus[b].append({"e": e, "v1": v1, "v3": v3, "v2": v2, "ok": v1 < v3 < v2})
    return aus


def zaehle(d) -> dict:
    """Die Läufe der vorgerechneten Werte, soweit sie G4 betreffen: Anzahl, verklemmt, Fehler, Funde, unbediente Zubringer, Züge ohne Bilanz, Läufe ohne stimmige Bilanz der Höhen und Landplätze, längster Lauf."""
    aus = {"laeufe": 0, "verklemmt": 0, "fehler": 0, "funde": 0, "regel_funde": 0, "zub_fehlend": 0, "zuege_unstimmig": 0, "bilanz": 0, "ueber": 0, "laengster": 0.0, "zuege": 0, "zub": 0, "entfallen": 0}
    for key, z in d["zellen"].items():
        name = key.split("|")[3]
        soll = 3 if C.FAELLE[name][1] != C.KEIN_ZUG else 0
        aus["laeufe"] += len(z["status"])
        aus["verklemmt"] += sum(s == ev.STATUS_VERKLEMMT for s in z["status"])
        aus["fehler"] += sum(s == ev.STATUS_FEHLER for s in z["status"]) + len(z["fehler"])
        aus["funde"] += sum(f or 0 for f in z["funde"])
        aus["regel_funde"] += sum(f or 0 for f in z["regel_funde"])
        aus["zub_fehlend"] += sum(f or 0 for f in z["zub_fehlend"])
        aus["zuege_unstimmig"] += sum(1 for a, b in zip(z["n_zuege"], z["n_zuege_entfallen"], strict=True) if (a or 0) + (b or 0) != soll)
        aus["bilanz"] += sum(1 for x in z["bilanz"] if x != 1)
        aus["zuege"] += sum(x or 0 for x in z["n_zuege"])
        aus["entfallen"] += sum(x or 0 for x in z["n_zuege_entfallen"])
        aus["zub"] += sum(x or 0 for x in z["n_zub"])
        laenge = [x for x in z["dauer_h"] if x is not None]
        aus["ueber"] += sum(x >= C.LAUFLAENGE_H for x in laenge)
        aus["laengster"] = max(aus["laengster"], max(laenge))
    return aus


def g4(d) -> dict:
    """Kein Stillstand, kein verlorener Zug: keiner der Läufe verklemmt oder fehlgeschlagen, kein Fund des Protokollprüfers oder des Regelzählers, jeder Zubringer bedient, jeder Zug kam oder entfiel,
    die Bilanzen der Höhen und der Landplätze stimmen, kein Lauf über 100 h."""
    r = zaehle(d)
    r["ok"] = (not (r["verklemmt"] or r["fehler"] or r["funde"] or r["regel_funde"] or r["zub_fehlend"] or r["zuege_unstimmig"] or r["bilanz"] or r["ueber"])
               and r["laeufe"] == C.SOLL_LAEUFE)
    return r


def erfuellt(d) -> dict:
    """Die Aussagen mit ihren Schwellen: wahr, wenn erfüllt (G2 ist nicht erfüllt, G3 „hält weiter“ zählt als erfüllt). G0 (bitgleiche Abschaltungen) ist eine Messung vor dem Bau, nicht dieser Läufe."""
    def je_betrieb(r, n):
        return all(sum(x["ok"] for x in r[b]) >= n for b in BETRIEBE)

    return {"G1": je_betrieb(g1(d), C.MEHRHEIT_G1), "G2": je_betrieb(g2(d), C.MEHRHEIT_G2), "G3": g3(d)["urteil"] == "hält weiter", "G4": g4(d)["ok"], "G5": je_betrieb(g5(d), C.MEHRHEIT_G5)}


# ------------------------------------------------------------------ die Ergebnisse der Experimente (Tabellen und Abbildungen der Seite)

def lager_lkw(d) -> dict:
    """Experiment 1: Verlust von L (Lager mit Lkw) gegen R0 je Einstellung, Umstapelungen je Auslagerung nach Klasse, Zeit je Umstapelung, Kranwartezeit der Lkw (G2)."""
    r2 = g2(d)
    umst = {b: {kl: m_oder_none([x for e in EINST for x in zz(d, b, e, "L", "umst_je_aus_" + kl)]) for kl in "SLB"} for b in BETRIEBE}
    sek = [m_oder_none(zz(d, b, e, "G2", "umst_s_je_umst_" + kl)) for b in BETRIEBE for e in EINST for kl in "SLB"]
    return {"g2": r2, "v_l": {b: _je_einst(lambda e: verlust(d, b, e, "L")) for b in BETRIEBE},   # noqa: B023
            "v_l_je": {b: {e_text(e): verlust(d, b, e, "L") for e in EINST} for b in BETRIEBE},
            "prozent": {b: {e_text(x["e"]): x["prozent"] for x in r2[b]} for b in BETRIEBE},
            "umst": umst, "sek": [x for x in sek if x is not None],
            "lkw_kran": {b: {n: _je_einst(lambda e: m(zz(d, b, e, n, "lkw_kran_s"))) for n in (C.BEZUG, "L")} for b in BETRIEBE}}   # noqa: B023


def zug(d) -> dict:
    """Experiment 2: Verlust von Z (Zug mit B2 und Lkw, kein Lager) gegen R0, der Zug mit Lager (G2 gegen Z und gegen L), Zugdauer und Zugarbeit je Block."""
    r3 = g3(d)
    aus = {"v_z": {}, "v_g2": {}, "v_l": {}, "zug_mit_lager": {}, "lager_mit_zug": {}, "z_je": {b: {e_text(e): verlust(d, b, e, "Z") for e in EINST} for b in BETRIEBE},
           "g2_je": {b: {e_text(e): verlust(d, b, e, "G2") for e in EINST} for b in BETRIEBE}, "g3": r3}
    for b in BETRIEBE:
        aus["v_z"][b] = _je_einst(lambda e: verlust(d, b, e, "Z"))               # noqa: B023
        aus["v_g2"][b] = _je_einst(lambda e: verlust(d, b, e, "G2"))             # noqa: B023
        aus["v_l"][b] = _je_einst(lambda e: verlust(d, b, e, "L"))               # noqa: B023
        aus["zug_mit_lager"][b] = aus["v_g2"][b] - aus["v_l"][b]                  # was der Zug kostet, wenn das Lager schon da ist (Mittel der Differenzen = Differenz der Mittel)
        aus["lager_mit_zug"][b] = aus["v_g2"][b] - aus["v_z"][b]                  # was das Lager kostet, wenn der Zug schon da ist
    return aus


def addieren(d) -> dict:
    """Experiment 3 (G1): W je Einstellung, Summe und gemeinsamer Verlust."""
    r1 = g1(d)
    return {"g1": r1, "mittel": {b: {"V(L)": ev.mittel([x["v_l"] for x in r1[b]]), "V(Z)": ev.mittel([x["v_z"] for x in r1[b]]), "Summe": ev.mittel([x["summe"] for x in r1[b]]),
                                     "V(G2)": ev.mittel([x["v_g2"] for x in r1[b]])} for b in BETRIEBE},
            "verhaeltnis": {b: sum(x["v_g2"] for x in r1[b]) / sum(x["summe"] for x in r1[b]) for b in BETRIEBE},
            "w_je": {b: {e_text(x["e"]): x["w"] for x in r1[b]} for b in BETRIEBE}}


def frist(d) -> dict:
    """Experiment 4 (G3): gehaltene Fristen und Zugdauer unter B1, B2, B3 mit Lager, B2 ohne Lager, Zugarbeit je Block."""
    r3 = g3(d)
    je = r3["je"]
    mittel = {b: {"B1": ev.mittel([x["b1"] for x in je[b]]), "B2": ev.mittel([x["b2"] for x in je[b]]), "B3": ev.mittel([x["b3"] for x in je[b]]), "B2 ohne Lager": ev.mittel([x["z"] for x in je[b]])}
              for b in BETRIEBE}
    dauer = {b: {"B1": _je_einst(lambda e: stunden(d, b, e, "G1")), "B2": ev.mittel([x["dauer_b2"] for x in je[b]]), "B3": ev.mittel([x["dauer_b3"] for x in je[b]]),     # noqa: B023
                 "B2 ohne Lager": ev.mittel([x["dauer_z"] for x in je[b]])} for b in BETRIEBE}
    return {"g3": r3, "mittel": mittel, "dauer": dauer, "mehrarbeit": {b: [x["kran_g2"] - x["kran_z"] for x in je[b]] for b in BETRIEBE}}


def regeln(d) -> dict:
    """Experiment 5 (G5): Verlust unter B1, B3, B2 (mit Lager, Lkw und Zug) und Wartezeit am Kran je Klasse."""
    r5 = g5(d)
    verlust_ = {b: {"B1": ev.mittel([x["v1"] for x in r5[b]]), "B3": ev.mittel([x["v3"] for x in r5[b]]), "B2": ev.mittel([x["v2"] for x in r5[b]])} for b in BETRIEBE}
    warte = {b: {n: {"Schiff": _je_einst(lambda e: m(zz(d, b, e, f, "see_warten_s"))),             # noqa: B023
                     "Lkw": _je_einst(lambda e: m(zz(d, b, e, f, "lkw_kran_s"))),                  # noqa: B023
                     "Zubringer": _je_einst(lambda e: m(zz(d, b, e, f, "zub_platz_s")) + m(zz(d, b, e, f, "zub_kran_s")))}    # noqa: B023
                 for n, f in (("B1", "G1"), ("B2", "G2"), ("B3", "G3"))} for b in BETRIEBE}
    return {"g5": r5, "verlust": verlust_, "warte": warte}


def lkw_haengt(d) -> dict:
    """Experiment 6: G2 gegen G2o (Lkw im Lager mit Zug) und L gegen Lo (Lkw im Lager ohne Zug); V(Lo) mit dem Hinweis auf den Bezug R0."""
    aus = {"v": {b: {n: _je_einst(lambda e: verlust(d, b, e, n)) for n in ("Lo", "L", "G2o", "G2")} for b in BETRIEBE},      # noqa: B023
           "v_je": {b: {e_text(e): {n: verlust(d, b, e, n) for n in ("Lo", "L", "G2o", "G2")} for e in EINST} for b in BETRIEBE},
           "dauer": {b: {n: _je_einst(lambda e: stunden(d, b, e, n)) for n in ("G2o", "G2")} for b in BETRIEBE},            # noqa: B023
           "halten": {b: {n: _je_einst(lambda e: anteil(d, b, e, n)) for n in ("G2o", "G2")} for b in BETRIEBE},            # noqa: B023
           "lo_negativ": {b: sum(1 for e in EINST if verlust(d, b, e, "Lo") < 0) for b in BETRIEBE}}
    return aus


def tabelle_alle(d) -> list:
    """Experiment 7: je Betrieb und Einstellung: Umschlag im Bezug R0, Verlust der sieben übrigen Fälle und gehaltene Fristen der Fälle mit Zug (Mittel über die Zufalls-Seeds)."""
    return [{"betrieb": b, "e": e, "u0": m(zz(d, b, e, C.BEZUG)), "verlust": {n: verlust(d, b, e, n) for n in C.FAELLE if n != C.BEZUG},
             "halten": {n: anteil(d, b, e, n) for n in ("Z", "G1", "G2", "G3", "G2o")}} for b in BETRIEBE for e in EINST]


# ------------------------------------------------------------------ Urteile der Seite: reine Funktionen auf den Ergebnissen oben, jede gibt (Art, Text) zurück

def verdict_lager_lkw(r: dict):
    """Experiment 1. `r`: Ergebnis von `lager_lkw`. Ist G2 nicht in beiden Betrieben erfüllt, ist die Art „warning“ und das Urteil sagt „verfehlt“."""
    L, S = C.LADEN, C.LOESCHEN
    g = r["g2"]
    n = {b: sum(x["ok"] for x in g[b]) for b in BETRIEBE}
    erf = all(n[b] >= C.MEHRHEIT_G2 for b in BETRIEBE)
    kleinste = min(x["se_zahl"] for x in g[L])
    u = r["umst"]
    if erf:
        schluss = "„Lkw verlieren im Lager durch das Umstapeln Zeit“ gilt in diesen Messungen in beiden Betrieben."
    elif n[L] >= C.MEHRHEIT_G2:
        klein = min(x["se_zahl"] for x in g[S])
        loeschen = ("im Löschen ist der Anstieg klein (%s Standardfehler über null), aber unter der Schwelle." % bis([x["se_zahl"] for x in g[S]], 1)
                    if klein >= C.DEUTLICH_SE else "im Löschen liegt der Anstieg unter der Schwelle.")
        schluss = "„Lkw verlieren im Lager durch das Umstapeln Zeit“ gilt in diesen Messungen nur für das Laden, bei der Schwelle von %d %%; %s" % (C.DEUTLICH_WARTEN_PROZENT, loeschen)
    elif n[S] >= C.MEHRHEIT_G2:
        schluss = "„Lkw verlieren im Lager durch das Umstapeln Zeit“ gilt in diesen Messungen nur für das Löschen."
    else:
        schluss = "„Lkw verlieren im Lager durch das Umstapeln Zeit“ gilt in diesen Messungen in keinem der beiden Betriebe."
    text = ("Das Lager kostet das Schiff bei vorhandenen Lkw: Der Verlust von „Lager mit Lkw“ (L) gegen den Bezug R0 (Lkw, kein Lager, kein Zug, derselbe Zufalls-Seed) beträgt im Mittel der sechs Einstellungen "
            "im Laden %s Pp von U₀ (Spanne %s) und im Löschen %s Pp (%s); „kostet“ heißt hier nur dieser Verlust bei gleichem Zufalls-Seed, keine Aussage über die Ursache. "
            "Die Lkw nehmen ihre Container aus dem wirklichen Stapelzustand: Je Auslagerung gibt es im Laden %s Umstapelungen beim Schiff und %s beim Lkw, "
            "im Löschen %s beim Lkw (das Schiff löscht ohne Umstapeln); eine Umstapelung kostet %s s Kranzeit. "
            "**G2 ist %s:** Die Kranwartezeit der Lkw steigt gegen den Bezug im Laden um %s %% (%s Einstellungen mit mindestens %d %% und %d Standardfehlern; jede Differenz mindestens %s Standardfehler), "
            "im Löschen %sum %s %% (%s). %s"
            % (K(r["v_l"][L]), bis(list(r["v_l_je"][L].values())), K(r["v_l"][S]), bis(list(r["v_l_je"][S].values())), K(u[L]["S"], 2), K(u[L]["L"], 2), K(u[S]["L"], 2), bis(r["sek"], 0), "erfüllt" if erf else "verfehlt",
               bis([x["prozent"] for x in g[L]], 1, mit_vorzeichen=True), n_von(n[L]), C.DEUTLICH_WARTEN_PROZENT, C.DEUTLICH_SE, K(math.floor(round(10 * kleinste, 6)) / 10),
               "nur " if n[S] < C.MEHRHEIT_G2 and n[S] < n[L] else "", bis([x["prozent"] for x in g[S]], 1, mit_vorzeichen=True), n_von(n[S]), schluss))
    return ("success" if erf else "warning"), text


def verdict_zug(r: dict):
    """Experiment 2. `r`: Ergebnis von `zug`."""
    L, S = C.LADEN, C.LOESCHEN
    je = r["g3"]["je"]
    text = ("Der Zug (B2, mit Lkw, ohne Lager) kostet das Schiff im Mittel der sechs Einstellungen im Laden %s Pp von U₀ (Spanne %s) und im Löschen %s Pp (%s), jeweils als Verlust gegen R0 bei gleichem Zufalls-Seed. "
            "Kommt das Lager dazu (G2), ist der Verlust gegen R0 im Laden %s Pp (%s) und im Löschen %s Pp (%s): "
            "das Lager kostet bei schon vorhandenem Zug im Laden %s und im Löschen %s Pp, der Zug bei schon vorhandenem Lager im Laden %s und im Löschen %s Pp. "
            "Die Frist von %d Stunden hält der Zug unter B2 ohne Lager in %s %% (Laden) und %s %% (Löschen) der Züge und mit Lager in %s %% und %s %%; die mittlere Zugdauer liegt ohne Lager bei %s h und mit Lager bei %s h (Laden), im Löschen bei %s h und %s h. "
            "Die Kranarbeit eines Zuges je Block ändert sich durch das Lager um %s min (Laden) und %s min (Löschen)."
            % (K(r["v_z"][L]), bis(list(r["z_je"][L].values())), K(r["v_z"][S]), bis(list(r["z_je"][S].values())),
               K(r["v_g2"][L]), bis(list(r["g2_je"][L].values())), K(r["v_g2"][S]), bis(list(r["g2_je"][S].values())), ev.vorzeichen(r["lager_mit_zug"][L]), ev.vorzeichen(r["lager_mit_zug"][S]),
               ev.vorzeichen(r["zug_mit_lager"][L]), ev.vorzeichen(r["zug_mit_lager"][S]), C.FRIST_H,
               _p([x["z"] for x in je[L]], 0), _p([x["z"] for x in je[S]], 0), _p([x["b2"] for x in je[L]], 0), _p([x["b2"] for x in je[S]], 0),
               K(ev.mittel([x["dauer_z"] for x in je[L]]), 2), K(ev.mittel([x["dauer_b2"] for x in je[L]]), 2), K(ev.mittel([x["dauer_z"] for x in je[S]]), 2), K(ev.mittel([x["dauer_b2"] for x in je[S]]), 2),
               bis([x["kran_g2"] - x["kran_z"] for x in je[L]], 1, mit_vorzeichen=True), bis([x["kran_g2"] - x["kran_z"] for x in je[S]], 1, mit_vorzeichen=True)))
    return "info", text


def verdict_addieren(r: dict):
    """Experiment 3 (G1). `r`: Ergebnis von `addieren`. Die Richtung (weniger oder mehr als die Summe) steht im Text je nach Vorzeichen von V(G2) − Summe."""
    g = r["g1"]
    L, S = C.LADEN, C.LOESCHEN
    n = {b: sum(x["ok"] for x in g[b]) for b in BETRIEBE}
    mt = r["mittel"]
    erf = all(n[b] >= C.MEHRHEIT_G1 for b in BETRIEBE)
    wort = {b: "weniger" if mt[b]["V(G2)"] < mt[b]["Summe"] else "mehr" for b in BETRIEBE}
    if not erf:
        kopf = "Dass sich die Verluste nicht addieren, ist nicht in beiden Betrieben deutlich."
    elif wort[L] != wort[S]:
        kopf = "Die Verluste addieren sich nicht, und die Richtung hängt vom Betrieb ab."
    else:
        kopf = "Die Verluste addieren sich nicht, in beiden Betrieben mit %s als die Summe." % wort[L]
    text = ("%s **Laden:** V(L) + V(Z) = %s + %s = %s Pp (Mittel der sechs Einstellungen), gemeinsam (G2) %s Pp, also **%s** als die Summe "
            "(W = %s Pp je Einstellung, %s Einstellungen mit mindestens %d Pp und %d Standardfehlern; gemeinsam %s der Summe). **Löschen:** %s + %s = %s Pp, gemeinsam %s Pp, also **%s** als die Summe "
            "(W = %s Pp, %s; gemeinsam %s der Summe). Die Richtung ist gemessen; warum sie vom Betrieb abhängt, ist nicht geprüft."
            % (kopf, K(mt[L]["V(L)"]), K(mt[L]["V(Z)"]), K(mt[L]["Summe"]), K(mt[L]["V(G2)"]), wort[L], bis([x["w"] for x in g[L]], 1, mit_vorzeichen=True), n_von(n[L]), C.DEUTLICH_PP, C.DEUTLICH_SE,
               K(r["verhaeltnis"][L], 2), K(mt[S]["V(L)"]), K(mt[S]["V(Z)"]), K(mt[S]["Summe"]), K(mt[S]["V(G2)"]), wort[S], bis([x["w"] for x in g[S]], 1, mit_vorzeichen=True), n_von(n[S]),
               K(r["verhaeltnis"][S], 2)))
    return ("success" if erf else "info"), text


def verdict_frist(r: dict):
    """Experiment 4 (G3). `r`: Ergebnis von `frist`."""
    L, S = C.LADEN, C.LOESCHEN
    g = r["g3"]
    je = g["je"]
    lead = {"hält weiter": "hält die Frist von %d Stunden auch mit Lager", "kippt": "hält die Frist von %d Stunden mit Lager in mindestens einem Betrieb nicht", "gemischt": "hält die Frist von %d Stunden mit Lager nicht eindeutig"}[g["urteil"]] % C.FRIST_H
    n_zuege = len(EINST) * len(C.MESS_SEEDS) * len(C.ZUEGE)
    vor = C.NEBEN_VOR_FRIST
    text = ("B2 (Bahn vor allem) " + lead + ": in %s %% der Züge im Laden und in %s %% im Löschen (%s bzw. %s Einstellungen mindestens %d %%; je Betrieb %s Züge auf den %d Zufalls-Seeds der Demo); "
            "die längste Zugdauer eines Laufs liegt im Mittel über die Zufalls-Seeds höchstens bei %s h (Laden) und %s h (Löschen), "
            "die längste beobachtete bei %s h und %s h. In der Vormessung auf 30 anderen Zufalls-Seeds (10000 bis 10029) hielt %d von %s Zügen die Frist nicht (%s h; %s). "
            "Die Aussage gilt für %d Container auf %d Blöcken, Spiel %d s, Frist %d Stunden und feste Füllgrade. Die Zugarbeit je Block ändert sich durch das Lager um %s min (Laden) und %s min (Löschen). "
            "**B3** (Vorrang erst, wenn der Zug dringend wird) hält mit Lager nur %s %% (Laden) und %s %% (Löschen) der Züge (%s bzw. %s Einstellungen unter %d %%); B3 ohne Lager ist in diesem Raster nicht gemessen, ein Vergleich steht aus. "
            "**B1** (See vor Bahn) hält mit Lager höchstens %s %%. G3 lautet auf diesen %d Zufalls-Seeds: %s."
            % (_p([x["b2"] for x in je[L]], 0), _p([x["b2"] for x in je[S]], 0), n_von(g["ueber"][L]), n_von(g["ueber"][S]), 100 * C.HALTEN, ev.tausend(n_zuege), len(C.MESS_SEEDS),
               K(max(x["dauer_b2_max"] for x in je[L]), 2), K(max(x["dauer_b2_max"] for x in je[S]), 2), K(max(x["dauer_b2_groesste"] for x in je[L]), 2), K(max(x["dauer_b2_groesste"] for x in je[S]), 2),
               vor[0], ev.tausend(vor[1]), K(vor[2], 2), C.NEBEN_KENNZ, C.ZUG_CONTAINER, C.ZUG_BLOECKE, C.SPIEL_S, C.FRIST_H,
               bis(r["mehrarbeit"][L], 0, mit_vorzeichen=True), bis(r["mehrarbeit"][S], 0, mit_vorzeichen=True),
               _p([x["b3"] for x in je[L]], 0), _p([x["b3"] for x in je[S]], 0), n_von(g["b3_unter"][L]), n_von(g["b3_unter"][S]), 100 * C.HALTEN,
               K(100 * max(x["b1"] for b in BETRIEBE for x in je[b])), len(C.MESS_SEEDS), g["urteil"]))
    return ("success" if g["urteil"] == "hält weiter" else "warning"), text


def verdict_regeln(r: dict):
    """Experiment 5 (G5). `r`: Ergebnis von `regeln`."""
    L, S = C.LADEN, C.LOESCHEN
    g = r["g5"]
    n = {b: sum(x["ok"] for x in g[b]) for b in BETRIEBE}
    v, w = r["verlust"], r["warte"]
    erf = all(n[b] >= C.MEHRHEIT_G5 for b in BETRIEBE)
    kopf = ("Die Rangfolge der Bahnregeln bleibt mit Lager: Das Schiff verliert unter B1 am wenigsten, unter B3 mehr und unter B2 am meisten" if erf else
            "Die Rangfolge der Bahnregeln (Verlust B1 < B3 < B2) bleibt mit Lager nicht in allen Einstellungen")
    text = ("%s (Mittel der sechs Einstellungen: Laden %s / %s / %s Pp, Löschen %s / %s / %s Pp von U₀ unter B1 / B3 / B2; "
            "V(G1) < V(G3) < V(G2) in %s bzw. %s Einstellungen). Die Wartezeit am Kran (Schiff, Lkw, Zubringer; verschieden gerechnet: Schiff ab Bereitschaft, Lkw ab Landplatz ohne die Wartezeit davor, Zubringer ab Ankunft einschließlich der Wartezeit vor dem Landplatz, jeweils bis zum Kranbeginn) beträgt im Laden unter B1 %s / %s / %s s "
            "und unter B2 %s / %s / %s s, im Löschen unter B1 %s / %s / %s s und unter B2 %s / %s / %s s (Mittel der sechs Einstellungen)."
            % (kopf, K(v[L]["B1"]), K(v[L]["B3"]), K(v[L]["B2"]), K(v[S]["B1"]), K(v[S]["B3"]), K(v[S]["B2"]), n_von(n[L]), n_von(n[S]),
               *[ev.tausend(w[L]["B1"][k]) for k in ("Schiff", "Lkw", "Zubringer")], *[ev.tausend(w[L]["B2"][k]) for k in ("Schiff", "Lkw", "Zubringer")],
               *[ev.tausend(w[S]["B1"][k]) for k in ("Schiff", "Lkw", "Zubringer")], *[ev.tausend(w[S]["B2"][k]) for k in ("Schiff", "Lkw", "Zubringer")]))
    return ("success" if erf else "info"), text


def verdict_lkw_haengt(r: dict):
    """Experiment 6. `r`: Ergebnis von `lkw_haengt`."""
    L, S = C.LADEN, C.LOESCHEN
    v = r["v"]
    text = ("Die Lkw kosten das Schiff bei vorhandenem Lager mit Zug im Laden %s Pp (G2 gegen G2o: %s gegen %s Pp von U₀) und im Löschen %s Pp (%s gegen %s Pp); die mittlere Zugdauer ist ohne Lkw im Lager kürzer (Laden %s h gegen %s h, Löschen %s h gegen %s h; G2o gegen G2), "
            "die Frist halten beide in %s %% bzw. %s %% (G2o: %s %% bzw. %s %%). Ohne Zug kosten sie bei vorhandenem Lager (L gegen Lo) im Laden %s und im Löschen %s Pp; ob sie ohne Lager ähnlich viel kosten, ist nicht gemessen. "
            "**Hinweis zum Bezug:** V ist gegen R0 gerechnet, und R0 hat Lkw, „nur Lager“ (Lo) hat keine. Darum ist V(Lo) im Löschen negativ (%s Pp von U₀, in %s Einstellungen unter null), "
            "und V(Lo) ist nicht der Lagerverlust allein; der Lagerverlust mit Lkw ist V(L). Ein Bezug auf „kein Lkw, kein Lager“ wurde nicht gemessen."
            % (ev.vorzeichen(v[L]["G2"] - v[L]["G2o"]), K(v[L]["G2"]), K(v[L]["G2o"]), ev.vorzeichen(v[S]["G2"] - v[S]["G2o"]), K(v[S]["G2"]), K(v[S]["G2o"]),
               K(r["dauer"][L]["G2o"], 2), K(r["dauer"][L]["G2"], 2), K(r["dauer"][S]["G2o"], 2), K(r["dauer"][S]["G2"], 2),
               K(100 * r["halten"][L]["G2"], 0), K(100 * r["halten"][S]["G2"], 0), K(100 * r["halten"][L]["G2o"], 0), K(100 * r["halten"][S]["G2o"], 0),
               ev.vorzeichen(v[L]["L"] - v[L]["Lo"]), ev.vorzeichen(v[S]["L"] - v[S]["Lo"]), K(v[S]["Lo"]), n_von(r["lo_negativ"][S])))
    return "info", text


AUSSAGE = {"G1": "Die Verluste von Lager und Zug addieren sich nicht, je nach Betrieb in verschiedener Richtung",
           "G2": "Lkw verlieren im Lager Zeit durch das Umstapeln (bei der Schwelle von 10 % nur beim Laden)",
           "G3": "B2 hält die Frist von 3 Stunden auch mit Lager (auf den 50 Zufalls-Seeds der Demo)",
           "G4": "In den 4 800 Läufen kein Stillstand, kein verlorener Zug (Fenster W = 4)",
           "G5": "Die Rangfolge der Bahnregeln bleibt: B1 < B3 < B2 im Verlust des Schiffs"}


def verdict_alle(erf: dict):
    """Experiment 7. `erf`: `erfuellt`."""
    gut = [k for k in AUSSAGE if erf[k]]
    nicht = [k for k in AUSSAGE if not erf[k]]
    text = "Erfüllt (nach den Schwellen der Vormessung): %s." % "; ".join("%s %s" % (k, AUSSAGE[k]) for k in gut)
    if nicht:
        text += " **Nicht erfüllt: %s.**" % "; ".join("%s %s" % (k, AUSSAGE[k]) for k in nicht)
    text += " G0 (bitgleiche Abschaltungen) ist eine Messung vor dem Bau (%s Konfigurationen je Abschaltung, keine abweichend; %s)." % (ev.tausend(C.NEBEN_ABSCHALTUNG), C.NEBEN_KENNZ)
    return ("success" if not nicht else "warning"), text


# ------------------------------------------------------------------ was die Messung nicht getragen hat (steht auf der Seite und in der README, Wort für Wort)

def verfehlt(d) -> list:
    """Die Erwartungen, die vor der Messung festgelegt waren und die Messung nicht oder nur zum Teil bestanden haben: (Kürzel, Erwartung, Befund)."""
    L, S = C.LADEN, C.LOESCHEN
    r2, r1, r3 = g2(d), g1(d), g3(d)
    n2 = {b: sum(x["ok"] for x in r2[b]) for b in BETRIEBE}
    lo = lkw_haengt(d)
    return [
        ("G2", "Lkw verlieren im Lager Zeit durch das Umstapeln: Ihre Kranwartezeit steigt gegen den Bezug um mindestens 10 % (und 2 Standardfehler) in mindestens 5 von 6 Einstellungen, im Laden und im Löschen.",
         "**Verfehlt.** Laden %s %% (%s Einstellungen), Löschen nur %s %% (%s; klein, aber %s Standardfehler über null). Warum, ist nicht gemessen."
         % (bis([x["prozent"] for x in r2[L]], 1, mit_vorzeichen=True), n_von(n2[L]), bis([x["prozent"] for x in r2[S]], 1, mit_vorzeichen=True), n_von(n2[S]), bis([x["se_zahl"] for x in r2[S]], 1))),
        ("G1", "Die Verluste addieren sich nicht (die Richtung stand nicht fest).",
         "Erfüllt, aber mit entgegengesetztem Vorzeichen: Laden W = %s Pp (weniger als die Summe), Löschen W = %s Pp (mehr als die Summe); die Erklärung ist nicht geprüft."
         % (bis([x["w"] for x in r1[L]], 1, mit_vorzeichen=True), bis([x["w"] for x in r1[S]], 1, mit_vorzeichen=True))),
        ("G3 (B3)", "Auch B3 hält die Frist mit Lager (berichtet, ohne Schwelle).",
         "B3 mit Lager hält %s %% (Laden) und %s %% (Löschen) der Züge; B3 ohne Lager wurde in diesem Raster nicht gemessen."
         % (_p([x["b3"] for x in r3["je"][L]], 0), _p([x["b3"] for x in r3["je"][S]], 0))),
        ("V(Lo)", "Der Fall „nur Lager“ (Lo) zeigt den Lagerverlust allein.",
         "Nein: V(Lo) liegt im Löschen bei %s Pp von U₀ (negativ in %s Einstellungen), weil der Bezug R0 Lkw hat und Lo keine; der Lagerverlust mit Lkw ist V(L) (%s Pp im Laden, %s Pp im Löschen)."
         % (K(lo["v"][S]["Lo"]), n_von(lo["lo_negativ"][S]), K(lo["v"][L]["L"]), K(lo["v"][S]["L"]))),
    ]


# ------------------------------------------------------------------ der eine Lauf und das Paar A gegen B

def _zug_satz(w) -> str:
    """Satz über die Züge eines Laufs (leer, wenn der Lauf keinen Zug hat)."""
    if w is None or not w.get("n_zuege") or w.get("frist_gehalten") is None:
        return ""
    return " Von %d Zügen halten %s ihre Frist (Zugdauer im Mittel %s h, größte %s h)." % (w["n_zuege"], K(100 * w["frist_gehalten"], 0) + " %", K(w["zugdauer_mittel_s"] / 3600, 2), K(w["zugdauer_max_s"] / 3600, 2))


def _lager_satz(w) -> str:
    """Satz über das Lager eines Laufs (leer, wenn der Lauf kein Lager hat)."""
    if w is None or w.get("umst_je_aus") is None:
        return ""
    return " Das Lager: %s Umstapelungen je Auslagerung, Füllgrad von %s auf %s." % (K(w["umst_je_aus"], 2), K(w["phi_anfang"], 2), K(w["phi_ende"], 2))


def verdict_einzel(name_a: str, a, name_b: str | None, b, verlust_a: float | None = None):
    """Satz zu dem einen Lauf der Seite; `a`, `b`: Lauf mit `verklemmt`, `stand_ms`, `werte`; `verlust_a`: Verlust von A gegen den Bezug R0 desselben Zufalls-Seeds (in %), falls A nicht der Bezug ist."""
    for lauf, name in ((a, name_a), (b, name_b)):
        if lauf is not None and lauf.verklemmt:
            return "error", "„%s“ ist in diesem Lauf verklemmt: Nach %s h geschieht nichts mehr, obwohl noch Aufträge offen sind." % (name, K(lauf.stand_ms / 3_600_000))
    if b is None:
        zusatz = "" if verlust_a is None else (" Das sind %s %% weniger als im Bezug R0 mit demselben Zufalls-Seed." % K(verlust_a) if verlust_a > 0 else
                                                " Das sind %s %% mehr als im Bezug R0 mit demselben Zufalls-Seed." % K(-verlust_a))
        return "info", "In diesem einen Lauf schafft „%s“ %s Container je Brückenstunde.%s%s%s Ein Lauf ist kein Mittel." % (name_a, K(a.werte["ganz"]), zusatz, _zug_satz(a.werte), _lager_satz(a.werte))
    diff = a.werte["ganz"] - b.werte["ganz"]
    if abs(diff) < 0.05:
        kern = "liegen „%s“ und „%s“ im Umschlag gleichauf" % (name_a, name_b)
    else:
        vorn, hinten = (name_a, name_b) if diff > 0 else (name_b, name_a)
        kern = "schafft „%s“ %s Container je Brückenstunde mehr als „%s“" % (vorn, K(abs(diff)), hinten)
    return "info", "In diesem einen Lauf %s (derselbe Zufalls-Seed: dieselben Dauern der Brücke).%s%s Ein Lauf ist kein Mittel." % (kern, _zug_satz(a.werte), _lager_satz(a.werte))


def verdict_paar(name_a: str, name_b: str, ua: list, ub: list):
    """Mittel über die vorgerechneten Zufalls-Seeds: Umschlag `ua`, `ub` (gepaart)."""
    n = len(ua)
    kopf = "Im Mittel über %d Zufalls-Seeds: " % n
    v = ev.differenz(ua, ub)
    if v.mittel == 0 and v.se == 0:
        return "info", kopf + "„%s“ und „%s“ ergeben in allen Läufen denselben Umschlag." % (name_a, name_b)
    zahl = "%s %% gegenüber „%s“ (Standardfehler %s Prozentpunkte)" % (ev.vorzeichen(v.prozent), name_b, K(100 * v.se / ev.mittel(ub)))
    deutlich = abs(v.prozent) >= C.DEUTLICH_PROZENT and abs(v.mittel) >= C.DEUTLICH_SE * v.se
    if not deutlich and abs(v.mittel) >= C.KLAR_SE * v.se:
        groesse = "%s %% = %d Standardfehler" % (ev.vorzeichen(v.prozent), int(abs(v.mittel) / v.se)) if v.se > 0 else "%s %%, in allen Läufen gleich groß" % ev.vorzeichen(v.prozent)
        return "info", kopf + "„%s“ liegt bei %s. Der Unterschied ist klein (%s), liegt aber unter der Schwelle „deutlich“ (%d %% und %d Standardfehler, die Prozent bezogen auf den Umschlag von „%s“)." % (
            name_a, zahl, groesse, C.DEUTLICH_PROZENT, C.DEUTLICH_SE, name_b)
    if not deutlich:
        return "info", kopf + "zwischen „%s“ und „%s“ ist im Umschlag kein deutlicher Unterschied zu erkennen (mindestens %d %% und %d Standardfehler wären nötig, die Prozent bezogen auf den Umschlag von „%s“): „%s“ liegt bei %s." % (
            name_a, name_b, C.DEUTLICH_PROZENT, C.DEUTLICH_SE, name_b, name_a, zahl)
    vorn, hinten = (name_a, name_b) if v.mittel > 0 else (name_b, name_a)
    return ("success" if v.mittel > 0 else "warning"), kopf + "„%s“ liegt im Umschlag deutlich vor „%s“; „%s“ liegt bei %s." % (vorn, hinten, name_a, zahl)


# ------------------------------------------------------------------ Wo die Annahmen enden

def grenzen(d) -> list:
    """Die Zeilen der Tabelle „Wo die Annahmen enden“: (Was das Modell annimmt oder weglässt, Was daraus folgt). Diese Zeilen stehen Wort für Wort auf der Seite und in der README."""
    L, S = C.LADEN, C.LOESCHEN
    r4, lo = g4(d), lkw_haengt(d)
    r3, r2 = g3(d), g2(d)
    n2 = {b: sum(x["ok"] for x in r2[b]) for b in BETRIEBE}
    o = C.NEBEN_OHNE_FENSTER
    return [
        ("**Ein Schiffsanlauf, kein Terminal über eine Woche.** „Alles zusammen“ heißt Schiff, Lkw, Zug und das Lager an den Blöcken dieses einen Anlaufs",
         "Kein Lager über Tage (Liegezeiten, Auslagern zwischen den Schiffen), kein Bahnkran als Server, keine Gleise, keine Verspätungen. Der Fahrplan hat einen Zug alle 4 Stunden, jeder auf seinem eigenen Paar von Blöcken; unter B1 dauern die Züge im Mittel länger als 4 Stunden und überlappen sich "
         "(Stichprobe: 10 von 10 nachgerechneten Läufen je Betrieb, ATT mit Übergaberahmen, 6 Fahrzeuge je Brücke, Zufalls-Seeds 11000 bis 11009; nicht in der Demo gerechnet), mehrere Züge am selben Block gibt es nicht. Die Zahlen sagen nichts über eine Woche Betrieb."),
        ("**Kein Bestandsbuch:** Seeseite, Lkw und Zubringer wählen bei der Auslagerung gleichverteilt unter den belegten Plätzen des Blocks, bei der Einlagerung gleichverteilt unter den Stapeln mit freiem Platz, nicht klug",
         "Ein Auftrag kennt seinen Container nicht; Liegezeiten und Stapelreihenfolge sind nicht modelliert. Die Umstapelungen (%s je Auslagerung im Laden, %s im Löschen für Lkw) gelten für diese blinde Wahl, nicht für eine kluge Stapelung."
         % (K(m_oder_none([x for e in EINST for x in zz(d, L, e, "L", "umst_je_aus_L")]), 2), K(m_oder_none([x for e in EINST for x in zz(d, S, e, "L", "umst_je_aus_L")]), 2))),
        ("**Alle Annahmen ohne Beleg:** Anfangsfüllgrad φ₀ fest (%s beim Laden, %s beim Löschen), Lkw bei Last*, %d Container je Zug auf %d Blöcken, Fahrplan (Stunde 2, 6, 10), Fahrt %d min, Spiel %d s, Frist %d Stunden, Reserve %d min"
         % (K(C.PHI0[L]), K(C.PHI0[S]), C.ZUG_CONTAINER, C.ZUG_BLOECKE, C.FAHRT_MIN, C.SPIEL_S, C.FRIST_H, C.RESERVE_MIN),
         "Nur diese Werte wurden gemessen; ein anderer Füllgrad kann die Größe der Wechselwirkung ändern; ob sich dabei das Vorzeichen ändert, ist nicht gemessen (mit Lager, Lkw und Zug unter B2 steigt der Füllgrad im Lauf im Mittel der sechs Einstellungen beim Löschen von %s auf %s und fällt beim Laden von %s auf %s)."
         % (K(_je_einst(lambda e: m(zz(d, S, e, "G2", "phi_anfang"))), 2), K(_je_einst(lambda e: m(zz(d, S, e, "G2", "phi_ende"))), 2),
            K(_je_einst(lambda e: m(zz(d, L, e, "G2", "phi_anfang"))), 2), K(_je_einst(lambda e: m(zz(d, L, e, "G2", "phi_ende"))), 2))),
        ("**G2 ist verfehlt und steht so da:** Die Kranwartezeit der Lkw steigt im Lager nur beim Laden über die Schwelle von %d %%" % C.DEUTLICH_WARTEN_PROZENT,
         "Die Kranwartezeit der Lkw steigt im Laden um %s %%, im Löschen nur um %s %% (Schwelle %d %%, %s Einstellungen; im Löschen ist der Anstieg klein, aber %s Standardfehler über null); "
         "„Lkw verlieren im Lager durch Umstapeln Zeit“ gilt bei der Schwelle von %d %% nur für das Laden."
         % (bis([x["prozent"] for x in r2[L]], 1, mit_vorzeichen=True), bis([x["prozent"] for x in r2[S]], 1, mit_vorzeichen=True), C.DEUTLICH_WARTEN_PROZENT, n_von(n2[S]),
            bis([x["se_zahl"] for x in r2[S]], 1), C.DEUTLICH_WARTEN_PROZENT)),
        ("**V(Lo) ist beim Löschen negativ, weil der Bezug R0 Lkw hat und Lo nicht**",
         "Der Fall „nur Lager“ ist kein reiner Lagerverlust (V(Lo) im Löschen %s Pp von U₀); der Lagerverlust mit Lkw ist V(L). Ein Bezug auf „kein Lkw, kein Lager“ wurde nicht gemessen." % K(lo["v"][S]["Lo"])),
        ("**Die Richtung von G1 ist gemessen, ihre Erklärung nicht geprüft.** B3 mit Lager wurde nicht gegen B3 ohne Lager gemessen; die Landregel ist fest („älteste zuerst“), das Auftragsfenster W = %d ist Voraussetzung" % C.FENSTER,
         "Ohne Fenster endeten in der Suche vor dem Bau (%s) %s von %s Läufen mit Lager und Zug mit „die vorab gezogenen Ankünfte reichen nicht“, keiner verklemmte; mit Fenster verklemmte keiner der %s Läufe. Derselbe Fehler trat ohne Fenster auch ohne Lager und Zug auf (%d von %s Läufen) und nur beim Laden. "
         "B3 hält mit Lager nur in %s (Laden) und %s (Löschen) Einstellungen mindestens %d %% der Fristen."
         % (C.NEBEN_KENNZ, ev.tausend(o[0]), ev.tausend(o[1]), ev.tausend(C.NEBEN_FENSTER_LAEUFE), C.NEBEN_OHNE_FENSTER_KERN[0], ev.tausend(C.NEBEN_OHNE_FENSTER_KERN[1]),
            n_von(len(EINST) - r3["b3_unter"][L]), n_von(len(EINST) - r3["b3_unter"][S]), 100 * C.HALTEN)),
        ("**Keine Verklemmung in den Läufen der Demo gefunden, bewiesen ist nichts; nicht validiert.** Der Anschluss eigener Verfahren (Stück 8b) ist nicht gebaut",
         "In den vorgerechneten %s Läufen kam keine vor (längster Lauf %s h), ebenso nicht in der Suche mit Fenster %d (%s Läufe). In der Zufallsprüfung der Zweitumsetzung mit beliebigen Parametern (%s Läufe) verklemmten %d, in beiden Umsetzungen gleich (%s). "
         "Bestätigt ist nur die Reproduzierbarkeit auf anderen Zufalls-Seeds, nicht die Wirklichkeit."
         % (ev.tausend(r4["laeufe"]), K(r4["laengster"]), C.FENSTER, ev.tausend(C.NEBEN_FENSTER_LAEUFE), ev.tausend(C.NEBEN_ZWEIT[0]), C.NEBEN_ZWEIT[1], C.NEBEN_KENNZ)),
    ]
