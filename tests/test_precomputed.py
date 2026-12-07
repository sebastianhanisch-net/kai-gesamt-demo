"""Vorgerechnete Werte: vollständig, in sich stimmig, und eine Auswahl wird neu gerechnet."""

import math

import pytest

import generate_precomputed as gen
import ges_constants as C
import ges_evaluation as ev

OHNE_ZUG = ("R0", "Lo", "L")


def test_raster_ist_vollstaendig(vorgerechnet):
    erwartet = {ev.schluessel_fall(*a) for a in gen.auftraege()}
    assert len(erwartet) == len(gen.auftraege()) == 96
    assert set(vorgerechnet["zellen"]) == erwartet
    assert vorgerechnet["seeds"] == list(C.MESS_SEEDS) and len(C.MESS_SEEDS) == 50 and (C.MESS_SEEDS[0], C.MESS_SEEDS[-1]) == (11000, 11049)
    assert len(erwartet) * len(C.MESS_SEEDS) == C.SOLL_LAEUFE == 4_800
    assert {b: sum(a[0] == b for a in gen.auftraege()) for b in C.BETRIEBE} == {"laden": 48, "loeschen": 48}
    assert len(C.EINST) == 6 and len(C.FAELLE) == 8 and 2 * 6 * 8 == 96


def test_jede_einstellung_der_seite_mit_gemessenem_fall_hat_eine_zelle(vorgerechnet):
    """Jede Auswahl der Seitenleiste, die einem der acht gemessenen Fälle entspricht, ist für alle Betriebe, Bauarten und Fahrzeuge vorgerechnet; alle übrigen sagen `fall` None."""
    gemessen = 0
    for lager in C.LAGER:
        for lkw in C.LKW:
            for regel in (C.KEIN_ZUG, *C.REGELN):
                name = ev.fall(lager, lkw, regel)
                if name is None:
                    continue
                gemessen += 1
                assert C.FAELLE[name] == (lkw, regel, lager)
                for betrieb in C.BETRIEBE:
                    for bauart, fz in C.EINST:
                        assert ev.schluessel_fall(betrieb, bauart, fz, name) in vorgerechnet["zellen"], (betrieb, bauart, fz, name)
    assert gemessen == 8 and len(C.LAGER) * len(C.LKW) * 4 == 16


def test_felder_und_plausibilitaet(vorgerechnet):
    for name, z in vorgerechnet["zellen"].items():
        assert set(z) == set(ev.ALLE_FELDER) | {"fehler"}, name
        assert all(len(z[f]) == 50 for f in ev.ALLE_FELDER), name
        assert z["fehler"] == [], name
        assert all(s == ev.STATUS_OK for s in z["status"]), name                       # kein Lauf verklemmt, keiner mit Fehler
        assert all(f == 0 for f in z["funde"]) and all(f == 0 for f in z["regel_funde"]), name       # Protokollprüfer und Regelzähler finden nichts
        assert all(x == 1 for x in z["bilanz"]), name                                   # Höhen und Landplätze stimmen am Ende
        assert all(0 < x < C.LAUFLAENGE_H for x in z["dauer_h"]), name                 # unter der Schranke der Lauflänge
        assert all(0 < x < 100 for x in z["ganz"]), name
        assert all(x == 0 for x in z["zub_fehlend"]), name                              # jeder Zubringer ist bedient
        betrieb, bauart, fz, fall = name.split("|")
        lkw, regel, lager = C.FAELLE[fall]
        if regel == C.KEIN_ZUG:
            assert all(x == 0 for x in z["n_zuege"]) and all(x is None for x in z["frist_gehalten"]) and all(x == 0 for x in z["n_zub"]), name
        else:
            assert all(x == 3 for x in z["n_zuege"]) and all(x == 0 for x in z["n_zuege_entfallen"]), name
            assert all(x == 3 * C.ZUG_CONTAINER for x in z["n_zub"]), name
            assert all(0 <= x <= 1 for x in z["frist_gehalten"]), name
            untergrenze_s = C.untergrenze_min() * 60
            assert all(untergrenze_s <= mittel <= maximum for mittel, maximum in zip(z["zugdauer_mittel_s"], z["zugdauer_max_s"], strict=True)), name     # keine Zugdauer unter der Untergrenze
            assert all(0 < x <= 1 for x in z["ausl_bahn"]), name
        if lkw == "keine":
            assert all(x is None for x in z["lkw_kran_s"]) and all(x is None for x in z["lkw_platz_s"]), name
        else:
            assert all(x is not None and x >= 0 for x in z["lkw_kran_s"]), name
        if lager == "mit":
            if (betrieb, lkw, regel) == ("loeschen", "keine", C.KEIN_ZUG):
                assert all(x is None for x in z["umst_je_aus"]), name                   # Löschen ohne Lkw und ohne Zug: niemand holt einen Container aus dem Lager
            else:
                assert all(x is not None and x >= 0 for x in z["umst_je_aus"]), name
            assert all(0 < x < 1 for x in z["phi_anfang"]) and all(0 < x < 1 for x in z["phi_ende"]), name
            assert all(abs(x - C.PHI0[betrieb]) < 0.01 for x in z["phi_anfang"]), name
        else:
            assert all(not x for x in z["umst_je_aus"]), name                          # ohne Lager: keine Umstapelungen


def test_brueckengrenze_ist_obergrenze(vorgerechnet):
    """Kein Lauf ist schneller als die Brückengrenze desselben Zufalls-Seeds."""
    for name, z in vorgerechnet["zellen"].items():
        assert all(x <= g + 1e-5 for x, g in zip(z["ganz"], z["g"], strict=True)), name


def test_grenze_haengt_nicht_am_fall(vorgerechnet):
    """G folgt allein aus den gezogenen Dauern der Brücke: gleich für alle Fälle einer Anlage (Betrieb, Bauart, Fahrzeuge)."""
    je = {}
    for name, z in vorgerechnet["zellen"].items():
        betrieb, bauart, fz, fall = name.split("|")
        je.setdefault((betrieb, bauart, fz), []).append((fall, z["g"]))
    assert len(je) == 12
    for schluessel, listen in je.items():
        assert len(listen) == 8 and all(g == listen[0][1] for _, g in listen), schluessel


def test_zug_hat_in_allen_zugfaellen_gleich_viele_zubringer(vorgerechnet):
    for betrieb in C.BETRIEBE:
        for bauart, fz in C.EINST:
            for fall in ("Z", "G1", "G2", "G3", "G2o"):
                assert all(x == 162 for x in vorgerechnet["zellen"][ev.schluessel_fall(betrieb, bauart, fz, fall)]["n_zub"])


def test_ohne_lager_ist_der_fuellgrad_leer_und_mit_lager_nicht(vorgerechnet):
    for key, z in vorgerechnet["zellen"].items():
        lager = C.FAELLE[key.split("|")[3]][2]
        assert all((x is None) == (lager == "ohne") for x in z["phi_anfang"]), key


def _pruefe(auftrag, erwartet: dict, index):
    seeds = list(C.MESS_SEEDS)
    neu = gen.rechne(auftrag, seeds=[seeds[i] for i in index])
    for feld in ev.ALLE_FELDER:
        for i, x in zip(index, neu[feld], strict=True):
            e = erwartet[feld][i]
            assert (x is None) == (e is None), (auftrag, feld, i)
            if x is not None:
                assert math.isclose(x, e, rel_tol=1e-9, abs_tol=2e-6), (auftrag, feld, i)


@pytest.mark.parametrize("auftrag", [
    ("laden", "RAHMEN", 6, "R0"), ("laden", "ATT", 3, "Lo"), ("loeschen", "STRADDLE", 6, "L"), ("laden", "STRADDLE", 6, "Z"), ("loeschen", "ATT", 3, "G1"),
    ("laden", "RAHMEN", 6, "G2"), ("loeschen", "RAHMEN", 3, "G2"), ("laden", "ATT", 6, "G3"), ("loeschen", "STRADDLE", 3, "G2o"),
])
def test_stichprobe_neu_gerechnet(vorgerechnet, auftrag):
    _pruefe(auftrag, vorgerechnet["zellen"][ev.schluessel_fall(*auftrag)], (0, 49))
