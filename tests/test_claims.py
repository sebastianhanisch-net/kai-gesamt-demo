"""Die Zahlen der Befunde und Grenzen in README und Seite aus den vorgerechneten Werten neu gebildet (eigener Code, ohne `ges_urteile`; was nicht dazugehört, nennt die README als „Messung dieser README, nicht im Test“).

Was hier gebildet wird, muss wörtlich in der README stehen (Zeilenumbrüche egal) und, wo die Seite dieselbe Zahl nennt, im Text der Seite (Streamlit-AppTest).
Die beiden Tabellen „Ehrliche Grenzen“ („Wo die Annahmen enden“) und „verfehlte Erwartungen“ stehen Wort für Wort auf der Seite und in der README; hier werden ihre Zeilen verglichen und ihre Zahlen neu gebildet.
"""

import math
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import ges_constants as C

ROOT = Path(__file__).resolve().parent.parent
STUECK8 = ROOT.parent / "terminalsimulation-planung" / "stueck8"
E6 = list(C.EINST)                                   # die sechs Einstellungen (Bauart, Fahrzeuge je Brücke)
L, S = C.LADEN, C.LOESCHEN


# ------------------------------------------------------------------ eigene Hilfen (bewusst nicht aus ges_urteile)

def k(x, n=1):
    """Dezimalkomma, echtes Minus, gerundet null ohne Vorzeichen."""
    t = ("%.*f" % (n, x)).replace(".", ",")
    if t.startswith("-"):
        return t[1:] if float(t[1:].replace(",", ".")) == 0 else "−" + t[1:]
    return t


def pm(x, n=1):
    t = k(abs(x), n)
    return "±" + t if float(t.replace(",", ".")) == 0 else ("+" if x > 0 else "−") + t


def tausend(x, n=0):
    ganz, _, rest = k(abs(x), n).partition(",")
    return ("−" if x < 0 else "") + "{:,}".format(int(ganz)).replace(",", " ") + ("," + rest if rest else "")


def mittel(xs):
    return sum(xs) / len(xs)


def se(xs):
    mu = mittel(xs)
    return math.sqrt(sum((x - mu) ** 2 for x in xs) / (len(xs) - 1)) / math.sqrt(len(xs))


def bis(xs, n=1, f=k):
    lo, hi = f(min(xs), n), f(max(xs), n)
    return lo if lo == hi else "%s bis %s" % (lo, hi)


def zeile(d, betrieb, e, name, feld="ganz"):
    return d["zellen"]["%s|%s|%d|%s" % (betrieb, e[0], e[1], name)][feld]


def m(d, betrieb, e, name, feld="ganz"):
    return mittel(zeile(d, betrieb, e, name, feld))


def halten(d, betrieb, e, name):
    """Anteil der Züge mit gehaltener Frist in Prozent (Mittel der Anteile je Lauf)."""
    return 100 * m(d, betrieb, e, name, "frist_gehalten")


def verlust(d, betrieb, e, name):
    """Mittel der Verluste je Zufalls-Seed gegen den Bezug R0 desselben Zufalls-Seeds, in Prozent."""
    return mittel([100 * (1 - x / y) for x, y in zip(zeile(d, betrieb, e, name), zeile(d, betrieb, e, "R0"), strict=True)])


def diff(d, betrieb, e, a, b, feld="ganz"):
    """Gepaarte Differenz a − b je Zufalls-Seed."""
    return [x - y for x, y in zip(zeile(d, betrieb, e, a, feld), zeile(d, betrieb, e, b, feld), strict=True)]


def anstieg(d, betrieb, e, a, b, feld):
    """Anstieg von b auf a in Prozent von b (Mittel gegen Mittel) und die Zahl der Standardfehler der gepaarten Differenz."""
    df = diff(d, betrieb, e, a, b, feld)
    return 100 * mittel(df) / m(d, betrieb, e, b, feld), mittel(df) / se(df)


def je_betrieb(f):
    return {b: [f(b, e) for e in E6] for b in C.BETRIEBE}


def alle_werte(d, betrieb, name, feld):
    """Alle Werte (ohne None) eines Feldes über die sechs Einstellungen und alle Zufalls-Seeds."""
    return [x for e in E6 for x in zeile(d, betrieb, e, name, feld) if x is not None]


@pytest.fixture(scope="module")
def d():
    import ges_evaluation

    return ges_evaluation.lade_precomputed()


@pytest.fixture(scope="module")
def text():
    return " ".join((ROOT / "README.md").read_text(encoding="utf-8").replace("**", "").split())


@pytest.fixture(scope="module")
def seite():
    """Alle Texte der Seite (Markdown, Meldungen, Beschriftungen) beim Start, in einer Zeichenkette."""
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    teile = [x.value for x in (*at.markdown, *at.caption, *at.info, *at.success, *at.warning, *at.error)]
    return " ".join(" ".join(teile).replace("**", "").split())


def da(text, *teile):
    for t in teile:
        assert t in text, t


# ------------------------------------------------------------------ Raster und feste Größen

def test_raster(d, text):
    zellen = d["zellen"]
    assert len(zellen) == 96 and len(d["seeds"]) == 50 and d["seeds"][0] == 11000 and d["seeds"][-1] == 11049
    assert all(len(v["ganz"]) == 50 for v in zellen.values()) and sum(len(v["ganz"]) for v in zellen.values()) == 4_800
    namen = [kk.split("|")[3] for kk in zellen]
    assert sorted(set(namen)) == sorted(["R0", "Lo", "L", "Z", "G1", "G2", "G3", "G2o"]) and all(namen.count(n) == 12 for n in set(namen))
    da(text, "12 Einstellungen (2 Betriebe × 3 Bauarten × 3 und 6 Fahrzeuge je Brücke) × 8 Fälle = 96 Zellen", "je 50 Zufalls-Seeds (11000 bis 11049), zusammen 4 800 Läufe (96 × 50)",
       "Raster: 12 Einstellungen × 8 Fälle × 50 Zufalls-Seeds = 4 800 Läufe")


def test_anlage_und_feste_werte(text, seite):
    assert (C.N_BRUECKEN, C.N_BLOECKE, C.N_CONTAINER, C.PLAETZE, C.FENSTER, C.STAPEL_JE_BLOCK, C.N_LAGE) == (3, 6, 500, 4, 4, 400, 4)
    assert (C.ZUEGE, C.ZUG_CONTAINER, C.ZUG_BLOECKE, C.ZUG_ABHOLUNG, C.FAHRT_MIN, C.SPIEL_S, C.FRIST_H, C.RESERVE_MIN) == ((2.0, 6.0, 10.0), 54, 2, 0.5, 4, 120, 3, 90)
    assert (C.LASTSTERN, C.PHI0) == ({L: 4.0, S: 2.0}, {L: 0.5, S: 0.3}) and C.MESS_SEEDS == tuple(range(11000, 11050))
    da(text, "zu den Stunden 2, 6 und 10 und bringt 54 Container auf zwei benachbarte Blöcke", "Reserve (90 Minuten)", "Anfangsfüllgrad ist fest (Laden 0,5, Löschen 0,3)", "Last* (Laden 4, Löschen 2 je Stunde und Block)",
       "Spiel (120 Sekunden)", "400 Stapel mit höchstens vier Lagen")
    da(seite, "Der Zug (Stück 7) kommt zu den Stunden 2, 6 und 10 und bringt 54 Container auf zwei benachbarten Blöcken", "Der Anfangsfüllgrad ist fest (Laden 0,5, Löschen 0,3)", "Last\\* (Laden 4, Löschen 2 je Stunde und Block)")


# ------------------------------------------------------------------ Experiment 1: Lager mit Lkw (G2)

def test_lager_lkw_und_g2(d, text, seite):
    vl = {b: mittel([verlust(d, b, e, "L") for e in E6]) for b in C.BETRIEBE}
    pro = je_betrieb(lambda b, e: anstieg(d, b, e, "L", "R0", "lkw_kran_s"))
    n = {b: sum(p >= 10 and z >= 2 for p, z in pro[b]) for b in C.BETRIEBE}
    assert [round(vl[L], 1), round(vl[S], 1)] == [28.5, 2.5] and n == {L: 6, S: 0}
    kleinste = math.floor(round(10 * min(z for _, z in pro[L]), 6)) / 10
    umst = {"L_S": mittel(alle_werte(d, L, "L", "umst_je_aus_S")), "L_L": mittel(alle_werte(d, L, "L", "umst_je_aus_L")), "S_L": mittel(alle_werte(d, S, "L", "umst_je_aus_L"))}
    assert alle_werte(d, S, "L", "umst_je_aus_S") == []                                     # das Schiff löscht ohne Umstapeln
    sek = [mittel(zeile(d, b, e, "G2", "umst_s_je_umst_" + kl)) for b in C.BETRIEBE for e in E6 for kl in "SLB" if None not in zeile(d, b, e, "G2", "umst_s_je_umst_" + kl)]
    vl_je = {b: [verlust(d, b, e, "L") for e in E6] for b in C.BETRIEBE}
    se_s = bis([z for _, z in pro[S]], 1)
    erwartet = ("Das Lager kostet das Schiff bei vorhandenen Lkw: Der Verlust von „Lager mit Lkw“ (L) gegen den Bezug R0 (Lkw, kein Lager, kein Zug, derselbe Zufalls-Seed)",
                "beträgt im Mittel der sechs Einstellungen im Laden %s Pp von U₀ (Spanne %s) und im Löschen %s Pp (%s); „kostet“ heißt hier nur dieser Verlust bei gleichem Zufalls-Seed, keine Aussage über die Ursache"
                % (k(vl[L]), bis(vl_je[L]), k(vl[S]), bis(vl_je[S])),
                "gilt in diesen Messungen nur für das Laden, bei der Schwelle von 10 %%; im Löschen ist der Anstieg klein (%s Standardfehler über null), aber unter der Schwelle" % se_s,
                "Je Auslagerung gibt es im Laden %s Umstapelungen beim Schiff und %s beim Lkw, im Löschen %s beim Lkw (das Schiff löscht ohne Umstapeln); eine Umstapelung kostet %s s Kranzeit"
                % (k(umst["L_S"], 2), k(umst["L_L"], 2), k(umst["S_L"], 2), bis(sek, 0)),
                "**G2 ist verfehlt:** Die Kranwartezeit der Lkw steigt gegen den Bezug im Laden um %s %% (6 von 6 Einstellungen mit mindestens 10 %% und 2 Standardfehlern; jede Differenz mindestens %s Standardfehler), im Löschen nur um %s %% (0 von 6)"
                % (bis([p for p, _ in pro[L]], 1, pm), k(kleinste), bis([p for p, _ in pro[S]], 1, pm)))
    for t in erwartet:
        da(seite, t.replace("**", ""))
        da(text, t.replace("**", ""))
    assert [k(umst["L_S"], 2), k(umst["L_L"], 2), k(umst["S_L"], 2)] == ["0,85", "0,86", "0,71"] and bis(sek, 0) == "66 bis 69"
    assert [bis([p for p, _ in pro[L]], 1, pm), bis([p for p, _ in pro[S]], 1, pm), k(kleinste)] == ["+58,4 bis +66,2", "+4,4 bis +5,4", "39,6"]
    assert se_s == "3,9 bis 6,8" and [bis(vl_je[L]), bis(vl_je[S])] == ["28,0 bis 28,9", "2,3 bis 2,8"]            # klein, aber klar von null verschieden; Spannen der Verluste von L


# ------------------------------------------------------------------ Experiment 2: der Zug und das Lager dazu

def test_zug_und_lager_dazu(d, text, seite):
    v = {b: {n: mittel([verlust(d, b, e, n) for e in E6]) for n in ("L", "Z", "G2")} for b in C.BETRIEBE}
    ha = {b: {n: [halten(d, b, e, n) for e in E6] for n in ("Z", "G2")} for b in C.BETRIEBE}
    dauer = {b: {n: mittel([m(d, b, e, n, "zugdauer_mittel_s") / 3600 for e in E6]) for n in ("Z", "G2")} for b in C.BETRIEBE}
    kran = {b: [m(d, b, e, "G2", "zug_kranarbeit_min") - m(d, b, e, "Z", "zug_kranarbeit_min") for e in E6] for b in C.BETRIEBE}
    je = {b: {n: [verlust(d, b, e, n) for e in E6] for n in ("Z", "G2")} for b in C.BETRIEBE}
    erwartet = ("kostet das Schiff im Mittel der sechs Einstellungen im Laden %s Pp von U₀ (Spanne %s) und im Löschen %s Pp (%s), jeweils als Verlust gegen R0 bei gleichem Zufalls-Seed"
                % (k(v[L]["Z"]), bis(je[L]["Z"]), k(v[S]["Z"]), bis(je[S]["Z"])),
                "ist der Verlust gegen R0 im Laden %s Pp (%s) und im Löschen %s Pp (%s): das Lager kostet bei schon vorhandenem Zug im Laden %s und im Löschen %s Pp, der Zug bei schon vorhandenem Lager im Laden %s und im Löschen %s Pp"
                % (k(v[L]["G2"]), bis(je[L]["G2"]), k(v[S]["G2"]), bis(je[S]["G2"]), pm(v[L]["G2"] - v[L]["Z"]), pm(v[S]["G2"] - v[S]["Z"]), pm(v[L]["G2"] - v[L]["L"]), pm(v[S]["G2"] - v[S]["L"])),
                "hält der Zug unter B2 ohne Lager in %s %% (Laden) und %s %% (Löschen) der Züge und mit Lager in %s %% und %s %%"
                % (bis(ha[L]["Z"], 0), bis(ha[S]["Z"], 0), bis(ha[L]["G2"], 0), bis(ha[S]["G2"], 0)),
                "liegt ohne Lager bei %s h und mit Lager bei %s h (Laden), im Löschen bei %s h und %s h" % (k(dauer[L]["Z"], 2), k(dauer[L]["G2"], 2), k(dauer[S]["Z"], 2), k(dauer[S]["G2"], 2)),
                "ändert sich durch das Lager um %s min (Laden) und %s min (Löschen)" % (bis(kran[L], 1, pm), bis(kran[S], 1, pm)))
    for t in erwartet:
        da(seite, t)
        da(text, t)
    assert [k(v[L]["Z"]), k(v[S]["Z"]), k(v[L]["G2"]), k(v[S]["G2"])] == ["15,6", "19,0", "38,0", "23,5"]            # Bestätigung: Z, G2
    assert [pm(v[L]["G2"] - v[L]["Z"]), pm(v[S]["G2"] - v[S]["Z"]), pm(v[L]["G2"] - v[L]["L"]), pm(v[S]["G2"] - v[S]["L"])] == ["+22,4", "+4,5", "+9,4", "+21,0"]
    assert [bis(je[L]["Z"]), bis(je[S]["Z"]), bis(je[L]["G2"]), bis(je[S]["G2"])] == ["14,6 bis 16,3", "15,9 bis 20,3", "37,3 bis 38,4", "20,6 bis 24,7"]            # Spannen über die sechs Einstellungen


# ------------------------------------------------------------------ Experiment 3: G1

def test_g1_addieren_sich_nicht(d, text, seite):
    w = {b: [] for b in C.BETRIEBE}
    ok = {b: 0 for b in C.BETRIEBE}
    for b in C.BETRIEBE:
        for e in E6:
            v2, vl, vz = ([100 * (1 - x / y) for x, y in zip(zeile(d, b, e, n), zeile(d, b, e, "R0"), strict=True)] for n in ("G2", "L", "Z"))
            wi = [p - (q + r) for p, q, r in zip(v2, vl, vz, strict=True)]
            w[b].append(mittel(wi))
            ok[b] += abs(mittel(wi)) >= 1.0 and abs(mittel(wi)) >= 2 * se(wi)
    mv = {b: {n: mittel([verlust(d, b, e, n) for e in E6]) for n in ("L", "Z", "G2")} for b in C.BETRIEBE}
    assert ok == {L: 6, S: 6} and all(x < 0 for x in w[L]) and all(x > 0 for x in w[S])
    verh = {b: sum(verlust(d, b, e, "G2") for e in E6) / sum(verlust(d, b, e, "L") + verlust(d, b, e, "Z") for e in E6) for b in C.BETRIEBE}
    erwartet = ("**Laden:** V(L) + V(Z) = %s + %s = %s Pp (Mittel der sechs Einstellungen), gemeinsam (G2) %s Pp, also **weniger** als die Summe (W = %s Pp je Einstellung, 6 von 6 Einstellungen mit mindestens 1 Pp und 2 Standardfehlern; gemeinsam %s der Summe)"
                % (k(mv[L]["L"]), k(mv[L]["Z"]), k(mv[L]["L"] + mv[L]["Z"]), k(mv[L]["G2"]), bis(w[L], 1, pm), k(verh[L], 2)),
                "**Löschen:** %s + %s = %s Pp, gemeinsam %s Pp, also **mehr** als die Summe (W = %s Pp, 6 von 6; gemeinsam %s der Summe)"
                % (k(mv[S]["L"]), k(mv[S]["Z"]), k(mv[S]["L"] + mv[S]["Z"]), k(mv[S]["G2"]), bis(w[S], 1, pm), k(verh[S], 2)),
                "Die Verluste addieren sich nicht, und die Richtung hängt vom Betrieb ab.", "Die Richtung ist gemessen; warum sie vom Betrieb abhängt, ist nicht geprüft.")
    for t in erwartet:
        da(seite, t.replace("**", ""))
        da(text, t.replace("**", ""))
    assert [bis(w[L], 1, pm), bis(w[S], 1, pm), k(verh[L], 2), k(verh[S], 2)] == ["−6,7 bis −5,2", "+1,7 bis +2,3", "0,86", "1,09"]            # Bestätigung


# ------------------------------------------------------------------ Experiment 4: G3

def test_g3_b2_haelt_die_frist_mit_lager(d, text, seite):
    b2 = je_betrieb(lambda b, e: halten(d, b, e, "G2"))
    b3 = je_betrieb(lambda b, e: halten(d, b, e, "G3"))
    b1 = je_betrieb(lambda b, e: halten(d, b, e, "G1"))
    groesste = {b: max(m(d, b, e, "G2", "zugdauer_max_s") for e in E6) / 3600 for b in C.BETRIEBE}
    beob = {b: max(max(zeile(d, b, e, "G2", "zugdauer_max_s")) for e in E6) / 3600 for b in C.BETRIEBE}
    mehr = {b: [m(d, b, e, "G2", "zug_kranarbeit_min") - m(d, b, e, "Z", "zug_kranarbeit_min") for e in E6] for b in C.BETRIEBE}
    assert all(x == 100 for b in C.BETRIEBE for x in b2[b])
    unter = {b: sum(x < 90 for x in b3[b]) for b in C.BETRIEBE}
    n_zuege = {b: sum(sum(x or 0 for x in zeile(d, b, e, "G2", "n_zuege")) for e in E6) for b in C.BETRIEBE}
    assert n_zuege == {L: 900, S: 900}                                                          # 6 Einstellungen × 50 Zufalls-Seeds × 3 Züge, keiner entfallen
    erwartet = ("hält die Frist von 3 Stunden auch mit Lager: in %s %% der Züge im Laden und in %s %% im Löschen (6 von 6 bzw. 6 von 6 Einstellungen mindestens 90 %%; je Betrieb %d Züge auf den 50 Zufalls-Seeds der Demo)"
                % (bis(b2[L], 0), bis(b2[S], 0), n_zuege[L]),
                "In der Vormessung auf 30 anderen Zufalls-Seeds (10000 bis 10029) hielt 1 von 1 080 Zügen die Frist nicht (3,13 h; nicht in precomputed.json und nicht im Test). "
                "Die Aussage gilt für 54 Container auf 2 Blöcken, Spiel 120 s, Frist 3 Stunden und feste Füllgrade.",
                "liegt im Mittel über die Zufalls-Seeds höchstens bei %s h (Laden) und %s h (Löschen), die längste beobachtete bei %s h und %s h" % (k(groesste[L], 2), k(groesste[S], 2), k(beob[L], 2), k(beob[S], 2)),
                "Die Zugarbeit je Block ändert sich durch das Lager um %s min (Laden) und %s min (Löschen)" % (bis(mehr[L], 0, pm), bis(mehr[S], 0, pm)),
                "hält mit Lager nur %s %% (Laden) und %s %% (Löschen) der Züge (%d von 6 bzw. %d von 6 Einstellungen unter 90 %%)" % (bis(b3[L], 0), bis(b3[S], 0), unter[L], unter[S]),
                "B3 ohne Lager ist in diesem Raster nicht gemessen, ein Vergleich steht aus", "hält mit Lager höchstens %s %%" % k(max(x for b in C.BETRIEBE for x in b1[b])), "G3 lautet auf diesen 50 Zufalls-Seeds: hält weiter.")
    for t in erwartet:
        da(seite, t)
        da(text, t)
    assert [k(groesste[L], 2), k(groesste[S], 2), bis(b3[L], 0), bis(b3[S], 0), unter[L], unter[S]] == ["2,52", "2,10", "67 bis 80", "55 bis 93", 6, 5]        # Bestätigung
    assert C.NEBEN_VOR_FRIST == (1, 1_080, 3.13)                                                # Nebenmessung der Vormessung (nicht in precomputed.json)


# ------------------------------------------------------------------ Experiment 5: G5

def test_g5_rangfolge(d, text, seite):
    v = {b: {r: mittel([verlust(d, b, e, n) for e in E6]) for r, n in (("B1", "G1"), ("B3", "G3"), ("B2", "G2"))} for b in C.BETRIEBE}
    ok = {b: sum(verlust(d, b, e, "G1") < verlust(d, b, e, "G3") < verlust(d, b, e, "G2") for e in E6) for b in C.BETRIEBE}
    assert ok == {L: 6, S: 6}

    def wartet(b, n):
        return [mittel([m(d, b, e, n, "see_warten_s") for e in E6]), mittel([m(d, b, e, n, "lkw_kran_s") for e in E6]),
                mittel([m(d, b, e, n, "zub_platz_s") + m(d, b, e, n, "zub_kran_s") for e in E6])]

    z = lambda xs: " / ".join(tausend(x) for x in xs)         # noqa: E731
    erwartet = ("Mittel der sechs Einstellungen: Laden %s / %s / %s Pp, Löschen %s / %s / %s Pp von U₀ unter B1 / B3 / B2; V(G1) < V(G3) < V(G2) in 6 von 6 bzw. 6 von 6 Einstellungen"
                % (k(v[L]["B1"]), k(v[L]["B3"]), k(v[L]["B2"]), k(v[S]["B1"]), k(v[S]["B3"]), k(v[S]["B2"])),
                "im Laden unter B1 %s s und unter B2 %s s, im Löschen unter B1 %s s und unter B2 %s s" % (z(wartet(L, "G1")), z(wartet(L, "G2")), z(wartet(S, "G1")), z(wartet(S, "G2"))),
                "verschieden gerechnet: Schiff ab Bereitschaft, Lkw ab Landplatz ohne die Wartezeit davor, Zubringer ab Ankunft einschließlich der Wartezeit vor dem Landplatz, jeweils bis zum Kranbeginn")
    for t in erwartet:
        da(seite, t)
        da(text, t)
    assert [k(v[L][r]) for r in ("B1", "B3", "B2")] == ["30,6", "35,9", "38,0"] and [k(v[S][r]) for r in ("B1", "B3", "B2")] == ["2,9", "20,7", "23,5"]       # Bestätigung


# ------------------------------------------------------------------ Experiment 6: hängt es an den Lkw? V(Lo)

def test_lkw_haengt_und_v_lo(d, text, seite):
    v = {b: {n: mittel([verlust(d, b, e, n) for e in E6]) for n in ("Lo", "L", "G2o", "G2")} for b in C.BETRIEBE}
    dauer = {b: {n: mittel([m(d, b, e, n, "zugdauer_mittel_s") / 3600 for e in E6]) for n in ("G2o", "G2")} for b in C.BETRIEBE}
    ha = {b: {n: mittel([halten(d, b, e, n) for e in E6]) for n in ("G2o", "G2")} for b in C.BETRIEBE}
    neg = sum(verlust(d, S, e, "Lo") < 0 for e in E6)
    erwartet = ("Die Lkw kosten das Schiff bei vorhandenem Lager mit Zug im Laden %s Pp (G2 gegen G2o: %s gegen %s Pp von U₀) und im Löschen %s Pp (%s gegen %s Pp)" % (pm(v[L]["G2"] - v[L]["G2o"]), k(v[L]["G2"]), k(v[L]["G2o"]), pm(v[S]["G2"] - v[S]["G2o"]), k(v[S]["G2"]), k(v[S]["G2o"])),
                "(Laden %s h gegen %s h, Löschen %s h gegen %s h; G2o gegen G2)" % (k(dauer[L]["G2o"], 2), k(dauer[L]["G2"], 2), k(dauer[S]["G2o"], 2), k(dauer[S]["G2"], 2)),
                "die Frist halten beide in %s %% bzw. %s %% (G2o: %s %% bzw. %s %%)" % (k(ha[L]["G2"], 0), k(ha[S]["G2"], 0), k(ha[L]["G2o"], 0), k(ha[S]["G2o"], 0)),
                "Ohne Zug kosten sie bei vorhandenem Lager (L gegen Lo) im Laden %s und im Löschen %s Pp; ob sie ohne Lager ähnlich viel kosten, ist nicht gemessen." % (pm(v[L]["L"] - v[L]["Lo"]), pm(v[S]["L"] - v[S]["Lo"])),
                "Darum ist V(Lo) im Löschen negativ (%s Pp von U₀, in %d von 6 Einstellungen unter null)" % (k(v[S]["Lo"]), neg),
                "und V(Lo) ist nicht der Lagerverlust allein; der Lagerverlust mit Lkw ist V(L)", "Ein Bezug auf „kein Lkw, kein Lager“ wurde nicht gemessen.")
    for t in erwartet:
        da(seite, t)
        da(text, t)
    assert k(v[S]["Lo"]) == "−7,8" and neg == 6                                                   # Bestätigung: V(Lo) beim Löschen −7,8 Pp


# ------------------------------------------------------------------ G4 und Experiment 7

def test_g4_kein_stillstand(d, text, seite):
    z = list(d["zellen"].values())
    assert sum(len(x["status"]) for x in z) == 4_800 and all(s == 0 for x in z for s in x["status"])
    assert all(f == 0 for x in z for f in x["funde"]) and all(f == 0 for x in z for f in x["regel_funde"]) and all(f == 0 for x in z for f in x["zub_fehlend"]) and all(b == 1 for x in z for b in x["bilanz"])
    laengster = max(h for x in z for h in x["dauer_h"])
    assert k(laengster) == "40,0" and sum(x or 0 for c in z for x in c["n_zuege"]) == 9_000 and sum(x or 0 for c in z for x in c["n_zub"]) == 486_000
    da(text, "In den vorgerechneten 4 800 Läufen kam keine vor (längster Lauf 40,0 h)", "In den 4 800 Läufen kein Stillstand, kein verlorener Zug (Fenster W = 4)")
    da(seite, "In den vorgerechneten 4 800 Läufen kam keine vor (längster Lauf 40,0 h)", "In den 4 800 Läufen kein Stillstand, kein verlorener Zug (Fenster W = 4)")


def test_alle_einstellungen(d, seite):
    for b in C.BETRIEBE:
        for e in E6:
            teile = ["%s Pp" % k(verlust(d, b, e, n)) + (", %s %%" % k(halten(d, b, e, n), 0) if n in ("Z", "G1", "G2", "G3", "G2o") else "") for n in ("Lo", "L", "Z", "G1", "G2", "G3", "G2o")]
            da(seite, "| %s | %s |" % (k(m(d, b, e, "R0")), " | ".join(teile)))
    assert len(d["zellen"]) == 96


# ------------------------------------------------------------------ Tabellen: Seite = README

def zeilen_ab(quelle, ueberschrift_ende):
    """Die Zeilen der Tabelle, die vor `ueberschrift_ende` endet (letzte zusammenhängende Gruppe von „| …“-Zeilen davor), ohne Kopf und Trennzeile."""
    teil = quelle.split(ueberschrift_ende)[0].rstrip().splitlines()
    zs = []
    for zl in reversed(teil):
        if not zl.startswith("|"):
            break
        zs.append(zl)
    zs.reverse()
    return [" ".join(z.split()) for z in zs[2:]]


def test_grenzen_stehen_wort_fuer_wort_auf_seite_und_in_readme(d, seite):
    import ges_urteile as u

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    r = zeilen_ab(readme, "\n\n**Nicht validiert.**")
    assert len(r) == 7 == len(u.grenzen(d))
    for zl in r:
        assert zl.replace("**", "") in seite, zl[:60]
    for kopf in ("Ein Schiffsanlauf, kein Terminal über eine Woche", "Kein Bestandsbuch", "Alle Annahmen ohne Beleg", "G2 ist verfehlt und steht so da", "V(Lo) ist beim Löschen negativ",
                 "Die Richtung von G1 ist gemessen, ihre Erklärung nicht geprüft", "Keine Verklemmung in den Läufen der Demo gefunden, bewiesen ist nichts"):
        assert any(kopf in zl for zl in r), kopf
    fließ = " ".join(readme.split())
    eingeschraenkt = ("691 von 2 592 Läufen mit Lager und Zug", "mit Fenster verklemmte keiner der 2 592 Läufe", "Der Anschluss eigener Verfahren (Stück 8b) ist nicht gebaut",
                      "Derselbe Fehler trat ohne Fenster auch ohne Lager und Zug auf (52 von 216 Läufen) und nur beim Laden",
                      "In der Zufallsprüfung der Zweitumsetzung mit beliebigen Parametern (6 012 Läufe) verklemmten 207, in beiden Umsetzungen gleich",
                      "Der Fahrplan hat einen Zug alle 4 Stunden, jeder auf seinem eigenen Paar von Blöcken; unter B1 dauern die Züge im Mittel länger als 4 Stunden und überlappen sich",
                      "mehrere Züge am selben Block gibt es nicht", "bei der Auslagerung gleichverteilt unter den belegten Plätzen des Blocks, bei der Einlagerung gleichverteilt unter den Stapeln mit freiem Platz",
                      "ob sich dabei das Vorzeichen ändert, ist nicht gemessen")
    da(fließ, *eingeschraenkt)
    da(seite, *eingeschraenkt)
    assert "nur ein Zug zur Zeit" not in fließ and "nur ein Zug zur Zeit" not in seite and "mehrere Züge gleichzeitig" not in fließ
    # die Nebenmessungen vor dem Bau stehen als Konstanten im Code und tragen den Hinweis, dass sie nicht im Test stehen
    assert (C.NEBEN_OHNE_FENSTER, C.NEBEN_FENSTER_LAEUFE, C.NEBEN_ABSCHALTUNG) == ((691, 2_592), 2_592, 1_500)
    assert (C.NEBEN_OHNE_FENSTER_KERN, C.NEBEN_ZWEIT) == ((52, 216), (6_012, 207))
    da(fließ, "nicht in precomputed.json und nicht im Test")


def test_verfehlte_erwartungen_stehen_auf_seite_und_in_readme(d, seite):
    import ges_urteile as u

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    r = zeilen_ab(readme, "\n\n## Modell")
    assert len(r) == 4 == len(u.verfehlt(d)) and [zl.rsplit("|", 2)[1].strip() for zl in r] == ["G2", "G1", "G3 (B3)", "V(Lo)"]
    for zl in r:
        assert zl.replace("**", "") in seite, zl[:60]
    assert r[0].split("|")[1].lstrip().startswith("Lkw verlieren im Lager Zeit durch das Umstapeln") and "**Verfehlt.**" in r[0].split("|")[2]


def test_g2_wird_als_verfehlt_ausgewiesen_und_nicht_umgedeutet(d, text, seite):
    import ges_urteile as u

    assert u.erfuellt(d) == {"G1": True, "G2": False, "G3": True, "G4": True, "G5": True}
    for q in (text, seite):
        da(q, "G2 ist verfehlt", "gilt in diesen Messungen nur für das Laden, bei der Schwelle von 10 %", "aber unter der Schwelle",
           "Nicht erfüllt: G2 Lkw verlieren im Lager Zeit durch das Umstapeln (bei der Schwelle von 10 % nur beim Laden).")
        assert "im Löschen verlieren Lkw keine Zeit" not in q
        assert "G2 ist erfüllt" not in q and "G2 bestätigt" not in q
    art, t = u.verdict_lager_lkw(u.lager_lkw(d))
    assert art == "warning" and "verfehlt" in t
    assert u.verdict_alle(u.erfuellt(d))[0] == "warning"


def test_befunde_der_readme_sind_die_texte_der_seite(d, text, seite):
    """Die Zeilen „Befunde“ der README tragen die Urteile der Seite (ohne Fettdruck): Was die Seite sagt, sagt die README."""
    import ges_urteile as u

    def ohne(s):
        return " ".join(s.replace("**", "").split())

    urteile = [u.verdict_lager_lkw(u.lager_lkw(d)), u.verdict_zug(u.zug(d)), u.verdict_addieren(u.addieren(d)), u.verdict_frist(u.frist(d)), u.verdict_regeln(u.regeln(d)),
               u.verdict_lkw_haengt(u.lkw_haengt(d)), u.verdict_alle(u.erfuellt(d))]
    for art, t in urteile:
        assert ohne(t) in ohne(text), t[:60]
        assert ohne(t) in ohne(seite), t[:60]


def test_zweitumsetzung_und_abschaltungen_stehen_in_den_berichten(text):
    """Die Zahlen der Prüfleiter aus den Berichten vor dem Bau (nur mit den Berichten neben dem Demo-Ordner; sonst übersprungen)."""
    s1, pruefen, verkl = STUECK8 / "ERGEBNIS-S1.md", STUECK8 / "pruefen_ausgabe.txt", STUECK8 / "verklemmung_gesamt_ausgabe.txt"
    if not (s1.exists() and pruefen.exists() and verkl.exists()):
        pytest.skip("die Berichte liegen nicht neben dem Demo-Ordner")
    t1 = s1.read_text(encoding="utf-8").replace(" ", " ").replace("\xa0", " ")
    assert "6 012 Läufe, 0 abweichend" in t1 and "207 verklemmt, in beiden Umsetzungen gleich" in t1
    assert "1500 Konfigurationen" in pruefen.read_text(encoding="utf-8") and "0 abweichend" in pruefen.read_text(encoding="utf-8")
    tv = verkl.read_text(encoding="utf-8")
    assert "Mit Auftragsfenster W = 4: 2592 Läufe, 0 verklemmt" in tv and "Fenster None  :   2592 |     0 |     0 |   691" in tv
    kern = [z for z in tv.splitlines() if "Befunde nach Art (Läufe ohne Lager und Zug)" in z][0]
    assert "Läufe ohne Lager und Zug mit Auftragsfenster: 216" in tv and sum(int(x) for x in re.findall(r"\)\)?\": (\d+)", kern)) == 52       # 52 von 216 Läufen ohne Fenster
    da(text, "6 012 Läufe, keiner wich ab; 207 davon verklemmten, in beiden Umsetzungen gleich", "1 500 Konfigurationen je Abschaltung, keine abweichend")


# ------------------------------------------------------------------ Texte, die eingeschränkt sind

def test_readme_nennt_das_repository_ohne_link_und_ohne_live_adresse(text):
    da(text, "`github.com/sebastianhanisch-net/kai-gesamt-demo` ist noch nicht angelegt", "die App ist noch nicht deployt")
    assert "https://github.com/sebastianhanisch-net/kai-gesamt-demo" not in text
    assert "sebastianhanisch-kai-gesamt-demo.streamlit.app" not in text and "Live ausprobieren" not in text
    for name in ("entkopplung", "zuteilung", "vorab", "ladefolge", "schiff-lkw", "lager", "zug"):
        assert "https://sebastianhanisch-kai-%s-demo.streamlit.app/" % name in text, name


def test_readme_behauptet_nichts_ueber_nicht_gelaufene_pruefungen(text):
    """Keine Prüfung durch einen Menschen, kein Linux-Lauf, kein `/demo-check`: Das steht als offen da; die unabhängige Aussagenprüfung steht mit ihrem Ergebnis da."""
    da(text, "Noch nicht gelaufen", "Linux (Docker)", "`/demo-check`", "unabhängige Aussagenprüfung", "48 Aussagen", "29 belegt", "16 mit Einschränkung", "1 übertrieben", "2 nicht prüfbar")
    for falsch in ("unter Linux geprüft", "Aussagenprüfung (2026", "bestätigt die Wirklichkeit", "an einem Terminal gemessen und bestätigt"):
        assert falsch not in text, falsch


def test_aussagen_ueber_den_zufall_gepaart_und_pruefer(text, seite):
    da(text, "Die Vergleiche sind gepaart", "dieselben Dauern der Brücke, dieselben Zufallszahlen von Lager und Lkw und dieselben Container des Zuges",
       "Jeder der 4 800 Läufe wurde mit Protokoll gerechnet und vom Protokollprüfer mit den Sätzen von Lager, Landseite und Zug geprüft (0 Funde)", "unabhängig im Vorgehen, nicht im Urheber", "die Rohdaten liegen nicht in diesem Repo")
    da(seite, "derselbe Zufalls-Seed", "Der Zufalls-Seed legt die Dauern der Brücke, das Lager, die Lkw und die Container des Zuges fest und ist für A, B und den Bezug derselbe")


def test_pdf_hinweis_nennt_lager_lkw_und_zug():
    import ges_pdf_export as pdf

    assert "Lager" in pdf.HINWEIS and "nicht validiert" in pdf.HINWEIS and "Schiffsanlauf, kein Terminal über eine Woche" in pdf.HINWEIS and "Nicht validiert" not in pdf.HINWEIS.replace("nicht validiert", "")


def test_abgrenzung_nennt_die_nachbarn(text):
    da(text, "## Abgrenzung zu anderen Demos des Portfolios", "kai-lager-demo", "kai-schiff-lkw-demo", "kai-zug-demo")


def test_tabelle_zahl_und_test_nennt_nur_vorhandene_tests(text):
    """Jede in der README genannte Prüfung (`test_…`) gibt es, und die Tabelle steht in der README."""
    assert "@@" not in text
    tabelle = text.split("## Tests", 1)[1].split("## Dateistruktur", 1)[0]
    namen = set(re.findall(r"`(test_[a-z0-9_]+)`", tabelle))
    assert len(namen) >= 12
    quelle = " ".join(p_.read_text(encoding="utf-8") for p_ in (ROOT / "tests").glob("test_*.py"))
    for n in namen:
        assert "def %s(" % n in quelle, n
    da(tabelle, "Messung dieser README, nicht im Test")
