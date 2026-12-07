"""Kontrolle gegen die Rohdaten der Bestätigungsmessung (derselbe Baustein, dieselben Zufalls-Seeds 11000 bis 11049, vor dem Bau der Demo gerechnet).

Die Demo hat die 4 800 Läufe der Bestätigung ein zweites Mal gerechnet (`generate_precomputed.py`, mit dem Kern der Demo statt des Messskripts `bestaetigung_messen.py`). Hier werden die Rohdaten Lauf für Lauf
mit den vorgerechneten Werten verglichen (Umschlag und Dauer auf 1e-9, die übrigen Felder auf ihre Rundung) und die Aussagen G1 bis G5 aus den Rohdaten mit eigenem Code neu berechnet (ohne `ges_urteile`);
jeder Unterschied ist ein Fehler im Bau. Die Rohdaten liegen außerhalb dieses Ordners (`terminalsimulation-planung/stueck8/ergebnisse/`); fehlen sie, wird übersprungen."""

import json
import math
from pathlib import Path

import pytest

import ges_constants as C
import ges_evaluation as ev
import ges_urteile as u

ROH = Path(__file__).resolve().parents[2] / "terminalsimulation-planung" / "stueck8" / "ergebnisse" / "roh_bestaetigung.json"
pytestmark = pytest.mark.skipif(not ROH.exists(), reason="die Rohdaten liegen nicht neben dem Demo-Ordner")
TOL = 1e-9
EINST = list(C.EINST)


@pytest.fixture(scope="module")
def roh():
    return json.loads(ROH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def index(roh):
    """(Betrieb, Bauart, Fahrzeuge, Name) → {Seed: Lauf}."""
    aus = {}
    for x in roh:
        betrieb, bauart, fz, name, seed = x["fall"]
        aus.setdefault((betrieb, bauart, fz, name), {})[seed] = x
    return aus


def _stellen(feld):
    """Genauigkeit, mit der die Demo ein Feld speichert."""
    if feld in ev.ZUSATZ:
        return 6
    return ev.FELDER[feld][1] if feld in ev.FELDER else None


def test_jeder_lauf_gleich(roh, index, vorgerechnet):
    """Alle 4 800 Zellenläufe: Umschlag und Dauer auf 1e-9, die übrigen Felder auf die Rundung, Status, Funde und Bilanz."""
    zahl = 0
    for key, z in vorgerechnet["zellen"].items():
        betrieb, bauart, fz, name = key.split("|")
        zeilen = index[(betrieb, bauart, int(fz), name)]
        assert sorted(zeilen) == list(vorgerechnet["seeds"]), key
        assert z["fehler"] == [], key
        for i, seed in enumerate(vorgerechnet["seeds"]):
            x = zeilen[seed]
            assert not x["verklemmt"] and z["status"][i] == ev.STATUS_OK, (key, seed)
            assert z["funde"][i] == x["funde"] == 0 and z["regel_funde"][i] == x["regel_funde"] == 0, (key, seed)
            assert z["bilanz"][i] == int(bool(x["hoehen_aus_protokoll"] and x["landplaetze_frei"])) == 1, (key, seed)
            assert abs(z["dauer_h"][i] - x["dauer_h"]) <= TOL, (key, seed)
            for feld in (*ev.FELDER, *ev.ZUSATZ):
                quelle = ev.FELDER[feld][0] if feld in ev.FELDER else feld
                q = x.get(quelle)
                if q is None:
                    assert z[feld][i] is None, (key, seed, feld)
                    continue
                st = _stellen(feld)
                tol = TOL if st is None else 0.5 * 10 ** (-st) + TOL
                assert z[feld][i] is not None and abs(z[feld][i] - q) <= tol, (key, seed, feld, z[feld][i], q)
            zahl += 1
    assert zahl == C.SOLL_LAEUFE == 4_800 == len(roh)


def _mittel(xs):
    return sum(xs) / len(xs)


def _se(xs):
    m = _mittel(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1)) / math.sqrt(len(xs))


def _w(index, betrieb, e, name, feld="ganz"):
    zeilen = index[(betrieb, e[0], e[1], name)]
    return [zeilen[s][feld] for s in sorted(zeilen)]


def _v(index, betrieb, e, name):
    """Verlust je Zufalls-Seed in Prozent gegen R0."""
    return [100 * (1 - a / b) for a, b in zip(_w(index, betrieb, e, name), _w(index, betrieb, e, "R0"), strict=True)]


def test_g1_aus_den_rohdaten(index, vorgerechnet):
    """G1: W = V(G2) − (V(L) + V(Z)) je Zufalls-Seed; deutlich: |W| mindestens 1 Pp und 2 Standardfehler; erfüllt, wenn in mindestens 4 von 6 Einstellungen je Betrieb."""
    g1 = u.g1(vorgerechnet)
    zahlen, mittel_w = {}, {}
    for b in C.BETRIEBE:
        n = 0
        mittel_w[b] = []
        for i, e in enumerate(EINST):
            v2, vl, vz = _v(index, b, e, "G2"), _v(index, b, e, "L"), _v(index, b, e, "Z")
            w = [p - (q + r) for p, q, r in zip(v2, vl, vz, strict=True)]
            x = g1[b][i]
            assert abs(x["w"] - _mittel(w)) <= 1e-7 and abs(x["se"] - _se(w)) <= 1e-7
            assert abs(x["v_l"] - _mittel(vl)) <= 1e-7 and abs(x["v_z"] - _mittel(vz)) <= 1e-7 and abs(x["v_g2"] - _mittel(v2)) <= 1e-7
            n += abs(_mittel(w)) >= 1.0 and abs(_mittel(w)) >= 2 * _se(w)
            mittel_w[b].append(_mittel(w))
            assert x["ok"] == (abs(_mittel(w)) >= 1.0 and abs(_mittel(w)) >= 2 * _se(w))
        zahlen[b] = n
    assert zahlen == {C.LADEN: 6, C.LOESCHEN: 6}
    assert all(w < 0 for w in mittel_w[C.LADEN]) and all(w > 0 for w in mittel_w[C.LOESCHEN])              # die Richtung hängt vom Betrieb ab
    # die Zahlen der Bestätigung (Mittel der sechs Einstellungen, Pp von U₀)
    mv = {b: {n: _mittel([_mittel(_v(index, b, e, n)) for e in EINST]) for n in ("L", "Z", "G2")} for b in C.BETRIEBE}
    assert [round(mv[C.LADEN][n], 1) for n in ("L", "Z", "G2")] == [28.5, 15.6, 38.0] and [round(mv[C.LOESCHEN][n], 1) for n in ("L", "Z", "G2")] == [2.5, 19.0, 23.5]
    assert round(min(mittel_w[C.LADEN]), 1) == -6.7 and round(max(mittel_w[C.LADEN]), 1) == -5.2 and round(min(mittel_w[C.LOESCHEN]), 1) == 1.7 and round(max(mittel_w[C.LOESCHEN]), 1) == 2.3
    assert round(mv[C.LADEN]["G2"] / (mv[C.LADEN]["L"] + mv[C.LADEN]["Z"]), 2) == 0.86 and round(mv[C.LOESCHEN]["G2"] / (mv[C.LOESCHEN]["L"] + mv[C.LOESCHEN]["Z"]), 2) == 1.09
    assert u.erfuellt(vorgerechnet)["G1"] is True


def test_g2_verfehlt_aus_den_rohdaten(index, vorgerechnet):
    """G2: Kranwartezeit der Lkw im Fall L gegen R0 mindestens 10 % länger und 2 Standardfehler, in mindestens 5 von 6 Einstellungen je Betrieb: im Laden 6 von 6, im Löschen 0 von 6 (+4,4 bis +5,4 %): verfehlt."""
    g2 = u.g2(vorgerechnet)
    n, prozent = {}, {}
    for b in C.BETRIEBE:
        n[b], prozent[b] = 0, []
        for i, e in enumerate(EINST):
            k0, k1 = _w(index, b, e, "R0", "lkw_kran_s"), _w(index, b, e, "L", "lkw_kran_s")
            d = [q - p for p, q in zip(k0, k1, strict=True)]
            assert abs(g2[b][i]["diff"] - _mittel(d)) <= 1e-3 and abs(g2[b][i]["prozent"] - 100 * _mittel(d) / _mittel(k0)) <= 1e-4
            n[b] += _mittel(d) >= 0.1 * _mittel(k0) and _mittel(d) >= 2 * _se(d)
            prozent[b].append(100 * _mittel(d) / _mittel(k0))
    assert n == {C.LADEN: 6, C.LOESCHEN: 0}
    assert [round(min(prozent[C.LADEN]), 1), round(max(prozent[C.LADEN]), 1)] == [58.4, 66.2] and [round(min(prozent[C.LOESCHEN]), 1), round(max(prozent[C.LOESCHEN]), 1)] == [4.4, 5.4]
    assert u.erfuellt(vorgerechnet)["G2"] is False


def test_g3_aus_den_rohdaten(index, vorgerechnet):
    """G3: B2 mit Lager (G2) hält die Frist in mindestens 90 % der Züge: in allen 12 Einstellungen 100 %; B3 mit Lager nur 55 bis 93 %; Zugarbeit je Block +11 bis +13 min."""
    g3 = u.g3(vorgerechnet)
    b2, b3, mehr, groesste = {}, {}, [], {}
    for b in C.BETRIEBE:
        b2[b] = [_mittel(_w(index, b, e, "G2", "frist_gehalten")) for e in EINST]
        b3[b] = [_mittel(_w(index, b, e, "G3", "frist_gehalten")) for e in EINST]
        for i, e in enumerate(EINST):
            assert abs(g3["je"][b][i]["b2"] - b2[b][i]) <= 1e-6 and abs(g3["je"][b][i]["b3"] - b3[b][i]) <= 1e-6
            mehr.append(_mittel(_w(index, b, e, "G2", "zug_kranarbeit_min")) - _mittel(_w(index, b, e, "Z", "zug_kranarbeit_min")))
        groesste[b] = max(_mittel(_w(index, b, e, "G2", "zugdauer_max_s")) for e in EINST) / 3600
    assert all(x == 1.0 for b in C.BETRIEBE for x in b2[b]) and g3["urteil"] == "hält weiter"
    assert round(groesste[C.LADEN], 2) == 2.52 and round(groesste[C.LOESCHEN], 2) == 2.10
    assert round(min(mehr)) == 11 and round(max(mehr)) == 13
    assert round(100 * min(b3[C.LOESCHEN])) == 55 and round(100 * max(b3[C.LOESCHEN])) == 93 and all(x < 0.9 for x in b3[C.LADEN])
    assert u.erfuellt(vorgerechnet)["G3"] is True


def test_g5_aus_den_rohdaten(index, vorgerechnet):
    """G5: Verlust B1 < B3 < B2 (G1 < G3 < G2 mit Lager) in 12 von 12 Einstellungen; Mittel Laden 30,6 / 35,9 / 38,0, Löschen 2,9 / 20,7 / 23,5 Pp."""
    g5 = u.g5(vorgerechnet)
    mittel = {}
    for b in C.BETRIEBE:
        je = []
        for i, e in enumerate(EINST):
            v1, v3, v2 = (_mittel(_v(index, b, e, n)) for n in ("G1", "G3", "G2"))
            assert abs(g5[b][i]["v1"] - v1) <= 1e-7 and g5[b][i]["ok"] == (v1 < v3 < v2) is True
            je.append((v1, v3, v2))
        mittel[b] = [round(_mittel([x[k] for x in je]), 1) for k in range(3)]
    assert mittel == {C.LADEN: [30.6, 35.9, 38.0], C.LOESCHEN: [2.9, 20.7, 23.5]}
    assert u.erfuellt(vorgerechnet)["G5"] is True


def test_g4_aus_den_rohdaten(roh, vorgerechnet):
    """G4: 4 800 Läufe, keiner verklemmt, keine Funde, jeder Zubringer bedient, kein Lauf ohne Bilanz, längster Lauf 40,0 Stunden."""
    r = u.g4(vorgerechnet)
    assert r["laeufe"] == len(roh) == 4_800 and r["verklemmt"] == sum(x["verklemmt"] for x in roh) == 0
    assert r["funde"] == sum(x["funde"] for x in roh) == 0 and r["regel_funde"] == sum(x["regel_funde"] for x in roh) == 0
    assert r["zub_fehlend"] == sum(x["zub_fehlend"] for x in roh) == 0 and r["ueber"] == 0 and r["bilanz"] == sum(not (x["hoehen_aus_protokoll"] and x["landplaetze_frei"]) for x in roh) == 0
    assert abs(r["laengster"] - max(x["dauer_h"] for x in roh)) <= TOL and round(r["laengster"], 1) == 40.0
    assert r["ok"] is True


def test_v_lo_im_loeschen_ist_negativ_aus_den_rohdaten(index, vorgerechnet):
    """V(Lo) beim Löschen: Mittel der sechs Einstellungen −7,8 Pp von U₀ (in allen sechs negativ), weil der Bezug R0 Lkw hat und Lo nicht."""
    je = [_mittel(_v(index, C.LOESCHEN, e, "Lo")) for e in EINST]
    assert all(x < 0 for x in je) and round(_mittel(je), 1) == -7.8
    assert round(u.lkw_haengt(vorgerechnet)["v"][C.LOESCHEN]["Lo"], 1) == -7.8 and u.lkw_haengt(vorgerechnet)["lo_negativ"][C.LOESCHEN] == 6
