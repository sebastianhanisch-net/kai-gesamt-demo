"""Urteils-Texte an handgesetzten Werten: Schwellen, Art der Aussage und die im Test genannten Zahlen des Textes (alle Zweige)."""

from types import SimpleNamespace

import ges_constants as C
import ges_urteile as u

E6 = list(C.EINST)
L, S = C.LADEN, C.LOESCHEN


def lauf(ganz, frist=None, n=3, mittel_s=7200.0, maximum_s=7500.0, verklemmt=False, stand_ms=0, umst=None, phi=(0.5, 0.34)):
    werte = None if verklemmt else {"ganz": ganz, "n_zuege": n, "frist_gehalten": frist, "zugdauer_mittel_s": mittel_s, "zugdauer_max_s": maximum_s,
                                    "umst_je_aus": umst, "phi_anfang": phi[0] if umst is not None else None, "phi_ende": phi[1] if umst is not None else None}
    return SimpleNamespace(verklemmt=verklemmt, stand_ms=stand_ms, werte=werte)


def test_einzel():
    art, text = u.verdict_einzel("X", lauf(23.0, 1.0), None, None, 20.0)
    assert art == "info" and "schafft „X“ 23,0 Container je Brückenstunde." in text and "Das sind 20,0 % weniger als im Bezug R0 mit demselben Zufalls-Seed." in text
    assert "Von 3 Zügen halten 100 % ihre Frist (Zugdauer im Mittel 2,00 h, größte 2,08 h)." in text and text.endswith("Ein Lauf ist kein Mittel.")
    assert "Das Lager:" not in text                                                    # ohne Lager kein Satz darüber
    ohne = u.verdict_einzel("Kein Zug", lauf(30.0, None, n=0), None, None, None)[1]
    assert "weniger als im Bezug" not in ohne and "Von" not in ohne                  # ohne Zug weder Verlust noch Züge
    assert "mehr als im Bezug R0 mit demselben Zufalls-Seed" in u.verdict_einzel("X", lauf(31.0, 1.0), None, None, -3.0)[1]
    mit_lager = u.verdict_einzel("X", lauf(23.0, 1.0, umst=0.856), None, None, 20.0)[1]
    assert "Das Lager: 0,86 Umstapelungen je Auslagerung, Füllgrad von 0,50 auf 0,34." in mit_lager
    text = u.verdict_einzel("X", lauf(21.0, 1.0), "Y", lauf(22.5, 0.0))[1]
    assert "schafft „Y“ 1,5 Container je Brückenstunde mehr als „X“" in text and "derselbe Zufalls-Seed" in text and "halten 100 % ihre Frist" in text
    assert "gleichauf" in u.verdict_einzel("X", lauf(22.01), "Y", lauf(22.0))[1]
    art, text = u.verdict_einzel("X", lauf(0, verklemmt=True, stand_ms=9_000_000), "Y", lauf(22.0))
    assert art == "error" and "„X“ ist in diesem Lauf verklemmt: Nach 2,5 h" in text
    assert u.verdict_einzel("X", lauf(22.0), "Y", lauf(0, verklemmt=True, stand_ms=3_600_000))[0] == "error"


def test_paar():
    gleich = [30.0] * 4
    art, text = u.verdict_paar("X", "Y", [31.0, 32.0, 31.0, 32.0], gleich)
    assert art == "success" and "„X“ liegt im Umschlag deutlich vor „Y“; „X“ liegt bei +5,0 % gegenüber „Y“ (Standardfehler 1,0 Prozentpunkte)." in text and "4 Zufalls-Seeds" in text
    art, text = u.verdict_paar("X", "Y", [29.0, 28.0, 29.0, 28.0], gleich)
    assert art == "warning" and "„Y“ liegt im Umschlag deutlich vor „X“; „X“ liegt bei −5,0 %" in text
    # klein, aber klar: unter der Schwelle „deutlich“ (2 %), aber mindestens 3 Standardfehler
    art, text = u.verdict_paar("X", "Y", [30.3, 30.4, 30.3, 30.4], gleich)
    assert art == "info" and "kein deutlicher Unterschied" not in text and "Der Unterschied ist klein (+1,2 % = 12 Standardfehler), liegt aber unter der Schwelle „deutlich“ (2 % und 2 Standardfehler" in text
    assert "die Prozent bezogen auf den Umschlag von „Y“" in text          # die 2 % beziehen sich auf B
    # nicht erkennbar: weniger als 3 Standardfehler, ob klein oder rauschend
    for a in ([34.0, 26.0, 34.0, 26.4], [30.2, 30.0, 30.2, 30.0]):
        art, text = u.verdict_paar("X", "Y", a, gleich)
        assert art == "info" and "kein deutlicher Unterschied" in text and "mindestens 2 % und 2 Standardfehler wären nötig, die Prozent bezogen auf den Umschlag von „Y“" in text and "klein" not in text
    assert u.C.KLAR_SE == 3 and C.DEUTLICH_PROZENT == 2.0 and C.DEUTLICH_SE == 2.0
    art, text = u.verdict_paar("X", "Y", gleich, gleich)
    assert art == "info" and "in allen Läufen denselben Umschlag" in text


# ------------------------------------------------------------------ Experiment 1

def g2_werte(prozent_l=(58.4, 66.2), prozent_s=(4.4, 5.4), n_l=6, n_s=0, se=39.6, se_s=3.1):
    return {L: [{"prozent": prozent_l[i % 2], "se_zahl": se + i, "ok": i < n_l} for i in range(6)],
            S: [{"prozent": prozent_s[i % 2], "se_zahl": se_s + i, "ok": i < n_s} for i in range(6)]}


def r_lager_lkw(**kw):
    return {"g2": g2_werte(**kw), "v_l": {L: 28.5, S: 2.5}, "v_l_je": {L: {"a": 28.0, "b": 28.9}, S: {"a": 2.3, "b": 2.8}}, "umst": {L: {"S": 0.85, "L": 0.86, "B": 0.9}, S: {"S": None, "L": 0.71, "B": 0.7}}, "sek": [66.2, 68.9, 67.5]}


def test_lager_lkw_g2_verfehlt():
    art, text = u.verdict_lager_lkw(r_lager_lkw())
    assert art == "warning"
    assert "Das Lager kostet das Schiff bei vorhandenen Lkw:" in text and "dazukommen" not in text
    assert "beträgt im Mittel der sechs Einstellungen im Laden 28,5 Pp von U₀ (Spanne 28,0 bis 28,9) und im Löschen 2,5 Pp (2,3 bis 2,8); „kostet“ heißt hier nur dieser Verlust bei gleichem Zufalls-Seed, keine Aussage über die Ursache." in text
    assert "Je Auslagerung gibt es im Laden 0,85 Umstapelungen beim Schiff und 0,86 beim Lkw, im Löschen 0,71 beim Lkw" in text and "eine Umstapelung kostet 66 bis 69 s Kranzeit" in text
    assert "**G2 ist verfehlt:**" in text and "erfüllt" not in text
    assert "im Laden um +58,4 bis +66,2 % (6 von 6 Einstellungen mit mindestens 10 % und 2 Standardfehlern; jede Differenz mindestens 39,6 Standardfehler), im Löschen nur um +4,4 bis +5,4 % (0 von 6)" in text
    assert text.endswith("gilt in diesen Messungen nur für das Laden, bei der Schwelle von 10 %; im Löschen ist der Anstieg klein (3,1 bis 8,1 Standardfehler über null), aber unter der Schwelle.")
    # liegt der Anstieg im Löschen nicht klar über null, steht keine Zahl von Standardfehlern da
    assert u.verdict_lager_lkw(r_lager_lkw(se_s=0.5))[1].endswith("bei der Schwelle von 10 %; im Löschen liegt der Anstieg unter der Schwelle.")
    # eine Untergrenze wird abgerundet: 5,19 Standardfehler heißen „mindestens 5,1“
    assert "jede Differenz mindestens 5,1 Standardfehler" in u.verdict_lager_lkw(r_lager_lkw(se=5.19))[1]


def test_lager_lkw_andere_zweige():
    art, text = u.verdict_lager_lkw(r_lager_lkw(n_s=5, prozent_s=(11.0, 12.0)))
    assert art == "success" and "**G2 ist erfüllt:**" in text and "im Löschen um +11,0 bis +12,0 % (5 von 6)" in text and text.endswith("in beiden Betrieben.")
    art, text = u.verdict_lager_lkw(r_lager_lkw(n_l=4, n_s=5, prozent_s=(11.0, 12.0)))
    assert art == "warning" and text.endswith("nur für das Löschen.") and "im Laden um" in text
    art, text = u.verdict_lager_lkw(r_lager_lkw(n_l=0))
    assert art == "warning" and text.endswith("in keinem der beiden Betriebe.")
    assert u.verdict_lager_lkw(r_lager_lkw(n_l=4))[0] == "warning"                      # Schwelle: 5 von 6


# ------------------------------------------------------------------ Experiment 2

def r_zug(dauer_z=2.0, dauer_b2=2.3, kran=(12.0, 12.6)):
    je = {b: [{"z": 1.0, "b2": 1.0, "dauer_z": dauer_z, "dauer_b2": dauer_b2, "kran_z": 20.0, "kran_g2": 20.0 + kran[i % 2]} for i in range(6)] for b in C.BETRIEBE}
    return {"v_z": {L: 15.6, S: 19.0}, "v_g2": {L: 38.0, S: 23.5}, "v_l": {L: 28.5, S: 2.5}, "lager_mit_zug": {L: 22.4, S: 4.5}, "zug_mit_lager": {L: 9.4, S: 21.0}, "g3": {"je": je},
            "z_je": {L: {"a": 14.6, "b": 16.3}, S: {"a": 15.9, "b": 20.3}}, "g2_je": {L: {"a": 37.3, "b": 38.4}, S: {"a": 20.6, "b": 24.7}}}


def test_zug():
    art, text = u.verdict_zug(r_zug())
    assert art == "info"
    assert "kostet das Schiff im Mittel der sechs Einstellungen im Laden 15,6 Pp von U₀ (Spanne 14,6 bis 16,3) und im Löschen 19,0 Pp (15,9 bis 20,3), jeweils als Verlust gegen R0 bei gleichem Zufalls-Seed." in text
    assert "ist der Verlust gegen R0 im Laden 38,0 Pp (37,3 bis 38,4) und im Löschen 23,5 Pp (20,6 bis 24,7): das Lager kostet bei schon vorhandenem Zug im Laden +22,4 und im Löschen +4,5 Pp, der Zug bei schon vorhandenem Lager im Laden +9,4 und im Löschen +21,0 Pp" in text
    assert "Die Frist von 3 Stunden hält der Zug unter B2 ohne Lager in 100 % (Laden) und 100 % (Löschen) der Züge und mit Lager in 100 % und 100 %" in text
    assert "liegt ohne Lager bei 2,00 h und mit Lager bei 2,30 h (Laden), im Löschen bei 2,00 h und 2,30 h" in text
    assert "ändert sich durch das Lager um +12,0 bis +12,6 min (Laden) und +12,0 bis +12,6 min (Löschen)" in text


# ------------------------------------------------------------------ Experiment 3

def r_addieren(n=6, w_l=(-6.7, -5.2), w_s=(1.7, 2.3), g2=(38.0, 23.5)):
    def eintraege(w, nok):
        return [{"w": w[i % 2], "ok": i < nok} for i in range(6)]
    return {"g1": {L: eintraege(w_l, n), S: eintraege(w_s, n)},
            "mittel": {L: {"V(L)": 28.5, "V(Z)": 15.6, "Summe": 44.1, "V(G2)": g2[0]}, S: {"V(L)": 2.5, "V(Z)": 19.0, "Summe": 21.5, "V(G2)": g2[1]}},
            "verhaeltnis": {L: 0.86, S: 1.09}}


def test_addieren():
    art, text = u.verdict_addieren(r_addieren())
    assert art == "success" and text.startswith("Die Verluste addieren sich nicht, und die Richtung hängt vom Betrieb ab.")
    assert "**Laden:** V(L) + V(Z) = 28,5 + 15,6 = 44,1 Pp (Mittel der sechs Einstellungen), gemeinsam (G2) 38,0 Pp, also **weniger** als die Summe (W = −6,7 bis −5,2 Pp je Einstellung, 6 von 6 Einstellungen mit mindestens 1 Pp und 2 Standardfehlern; gemeinsam 0,86 der Summe)" in text
    assert "**Löschen:** 2,5 + 19,0 = 21,5 Pp, gemeinsam 23,5 Pp, also **mehr** als die Summe (W = +1,7 bis +2,3 Pp, 6 von 6; gemeinsam 1,09 der Summe)" in text
    assert text.endswith("warum sie vom Betrieb abhängt, ist nicht geprüft.")
    assert u.verdict_addieren(r_addieren(4))[0] == "success" and u.verdict_addieren(r_addieren(3))[0] == "info"          # Schwelle: 4 von 6
    art, text = u.verdict_addieren(r_addieren(3))
    assert text.startswith("Dass sich die Verluste nicht addieren, ist nicht in beiden Betrieben deutlich.")
    art, text = u.verdict_addieren(r_addieren(g2=(38.0, 20.0)))                           # beide Betriebe unter der Summe
    assert art == "success" and "in beiden Betrieben mit weniger als die Summe" in text


# ------------------------------------------------------------------ Experiment 4

def r_frist(b2=1.0, b3_l=(0.67, 0.80), b3_s=(0.55, 0.93), urteil="hält weiter", ueber=6):
    je = {b: [{"b1": 0.013 if i == 0 else 0.0, "b2": b2, "b3": (b3_l if b == L else b3_s)[i % 2], "dauer_b2_max": 2.52 if b == L else 2.10, "dauer_b2_groesste": 2.98 if b == L else 2.73} for i in range(6)]
          for b in C.BETRIEBE}
    return {"g3": {"je": je, "unter": {L: 6 - ueber, S: 0}, "ueber": {L: ueber, S: 6}, "urteil": urteil, "b3_unter": {L: 6, S: 5}}, "mehrarbeit": {L: [12.3, 12.8], S: [11.2, 11.5]}}


def test_frist():
    art, text = u.verdict_frist(r_frist())
    assert art == "success" and text.startswith("B2 (Bahn vor allem) hält die Frist von 3 Stunden auch mit Lager: in 100 % der Züge im Laden und in 100 % im Löschen (6 von 6 bzw. 6 von 6 Einstellungen mindestens 90 %; je Betrieb 900 Züge auf den 50 Zufalls-Seeds der Demo)")
    assert "höchstens bei 2,52 h (Laden) und 2,10 h (Löschen), die längste beobachtete bei 2,98 h und 2,73 h" in text
    assert "In der Vormessung auf 30 anderen Zufalls-Seeds (10000 bis 10029) hielt 1 von 1 080 Zügen die Frist nicht (3,13 h; nicht in precomputed.json und nicht im Test)." in text
    assert "Die Aussage gilt für 54 Container auf 2 Blöcken, Spiel 120 s, Frist 3 Stunden und feste Füllgrade." in text
    assert "ändert sich durch das Lager um +12 bis +13 min (Laden) und +11 bis +12 min (Löschen)" in text
    assert "hält mit Lager nur 67 bis 80 % (Laden) und 55 bis 93 % (Löschen) der Züge (6 von 6 bzw. 5 von 6 Einstellungen unter 90 %)" in text and "nicht gemessen" in text
    assert "hält mit Lager höchstens 1,3 %" in text and text.endswith("G3 lautet auf diesen 50 Zufalls-Seeds: hält weiter.")
    art, text = u.verdict_frist(r_frist(b2=0.8, urteil="kippt", ueber=0))
    assert art == "warning" and "mit Lager in mindestens einem Betrieb nicht: in 80 %" in text and text.endswith("G3 lautet auf diesen 50 Zufalls-Seeds: kippt.")
    art, text = u.verdict_frist(r_frist(urteil="gemischt"))
    assert art == "warning" and "mit Lager nicht eindeutig:" in text


# ------------------------------------------------------------------ Experiment 5

def r_regeln(nl=6, ns=6):
    g5 = {L: [{"ok": i < nl} for i in range(6)], S: [{"ok": i < ns} for i in range(6)]}
    warte = {b: {r: {"Schiff": 300.0 + i, "Lkw": 400.0 + i, "Zubringer": 4500.0 + i} for i, r in enumerate(("B1", "B3", "B2"))} for b in C.BETRIEBE}
    return {"g5": g5, "verlust": {L: {"B1": 30.6, "B3": 35.9, "B2": 38.0}, S: {"B1": 2.9, "B3": 20.7, "B2": 23.5}}, "warte": warte}


def test_regeln():
    art, text = u.verdict_regeln(r_regeln())
    assert art == "success" and text.startswith("Die Rangfolge der Bahnregeln bleibt mit Lager: Das Schiff verliert unter B1 am wenigsten, unter B3 mehr und unter B2 am meisten")
    assert "Laden 30,6 / 35,9 / 38,0 Pp, Löschen 2,9 / 20,7 / 23,5 Pp von U₀ unter B1 / B3 / B2; V(G1) < V(G3) < V(G2) in 6 von 6 bzw. 6 von 6 Einstellungen" in text
    assert "im Laden unter B1 300 / 400 / 4 500 s und unter B2 302 / 402 / 4 502 s, im Löschen unter B1 300 / 400 / 4 500 s und unter B2 302 / 402 / 4 502 s" in text
    assert ("verschieden gerechnet: Schiff ab Bereitschaft, Lkw ab Landplatz ohne die Wartezeit davor, Zubringer ab Ankunft einschließlich der Wartezeit vor dem Landplatz, jeweils bis zum Kranbeginn") in text
    assert u.verdict_regeln(r_regeln(5, 5))[0] == "success" and u.verdict_regeln(r_regeln(4, 6))[0] == "info"          # Schwelle: 5 von 6
    art, text = u.verdict_regeln(r_regeln(6, 4))
    assert art == "info" and text.startswith("Die Rangfolge der Bahnregeln (Verlust B1 < B3 < B2) bleibt mit Lager nicht in allen Einstellungen") and "in 6 von 6 bzw. 4 von 6 Einstellungen" in text


# ------------------------------------------------------------------ Experiment 6

def r_haengt(neg=6):
    return {"v": {L: {"G2": 38.0, "G2o": 22.5, "L": 28.5, "Lo": 9.9}, S: {"G2": 23.5, "G2o": 15.0, "L": 2.5, "Lo": -7.8}}, "dauer": {L: {"G2o": 1.93, "G2": 2.28}, S: {"G2o": 1.91, "G2": 1.99}},
            "halten": {L: {"G2o": 1.0, "G2": 1.0}, S: {"G2o": 1.0, "G2": 1.0}}, "lo_negativ": {L: 0, S: neg}}


def test_lkw_haengt():
    art, text = u.verdict_lkw_haengt(r_haengt())
    assert art == "info"
    assert "Die Lkw kosten das Schiff bei vorhandenem Lager mit Zug im Laden +15,5 Pp (G2 gegen G2o: 38,0 gegen 22,5 Pp von U₀) und im Löschen +8,5 Pp (23,5 gegen 15,0 Pp)" in text
    assert "ob sie ohne Lager ähnlich viel kosten, ist nicht gemessen." in text
    assert "(Laden 1,93 h gegen 2,28 h, Löschen 1,91 h gegen 1,99 h; G2o gegen G2)" in text and "die Frist halten beide in 100 % bzw. 100 % (G2o: 100 % bzw. 100 %)" in text
    assert "(L gegen Lo) im Laden +18,6 und im Löschen +10,3 Pp" in text
    assert "**Hinweis zum Bezug:** V ist gegen R0 gerechnet, und R0 hat Lkw, „nur Lager“ (Lo) hat keine. Darum ist V(Lo) im Löschen negativ (−7,8 Pp von U₀, in 6 von 6 Einstellungen unter null)" in text
    assert "Ein Bezug auf „kein Lkw, kein Lager“ wurde nicht gemessen." in text


# ------------------------------------------------------------------ Experiment 7

def test_alle():
    erf = {k: True for k in u.AUSSAGE}
    art, text = u.verdict_alle(erf)
    assert art == "success" and "Erfüllt (nach den Schwellen der Vormessung)" in text and "Nicht erfüllt" not in text
    erf["G2"] = False
    art, text = u.verdict_alle(erf)
    assert art == "warning" and "**Nicht erfüllt: G2 Lkw verlieren im Lager Zeit durch das Umstapeln (bei der Schwelle von 10 % nur beim Laden).**" in text
    gut = text.split("Nicht erfüllt")[0]
    assert "G1 Die Verluste von Lager und Zug addieren sich nicht" in gut and "G3 B2 hält die Frist von 3 Stunden auch mit Lager (auf den 50 Zufalls-Seeds der Demo)" in gut and "G5 Die Rangfolge der Bahnregeln bleibt" in gut
    assert "G4 In den 4 800 Läufen kein Stillstand, kein verlorener Zug (Fenster W = 4)" in gut and "G2" not in gut.replace("G2o", "")
    assert "G0 (bitgleiche Abschaltungen) ist eine Messung vor dem Bau (1 500 Konfigurationen je Abschaltung, keine abweichend; nicht in precomputed.json und nicht im Test)" in text


def test_aussagen():
    assert set(u.AUSSAGE) == {"G1", "G2", "G3", "G4", "G5"}
    assert (C.MEHRHEIT_G1, C.MEHRHEIT_G2, C.MEHRHEIT_G5, C.HALTEN, C.DEUTLICH_PP, C.DEUTLICH_WARTEN_PROZENT) == (4, 5, 5, 0.9, 1.0, 10.0)
