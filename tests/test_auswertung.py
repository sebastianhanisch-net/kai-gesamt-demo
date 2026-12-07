"""Kennzahlen, Schlüssel und Zahlenformate an von Hand nachrechenbaren Fällen; die Abschaltungen sind die Bausteine und der Kern (Stufe 1 der Prüfleiter, in der Demo)."""

import math

import pytest

import ges_constants as C
import ges_evaluation as ev
import tk_anlage as an
import ts_bahn
import ts_lager
import ts_land
import ts_sim


def test_anlage_zaehlt_den_pool_aus_drei_bruecken():
    a = ev.anlage(an.ATT, 6, "loeschen")
    assert (a.n_bruecken, a.n_fahrzeuge, a.plaetze_block, a.n_container, a.betrieb, a.variante) == (3, 18, 4, 500, "loeschen", an.ATT)


def test_feste_anlage_der_konstanten():
    assert (C.N_BRUECKEN, C.N_BLOECKE, C.N_CONTAINER, C.PLAETZE, C.FENSTER, C.STAPEL_JE_BLOCK, C.N_LAGE) == (3, 6, 500, 4, 4, 400, 4)
    a = ev.anlage(an.RAHMEN, 6, "laden")
    assert (a.n_bloecke, a.n_container, a.plaetze_block) == (C.N_BLOECKE, C.N_CONTAINER, C.PLAETZE)


def test_land_bahn_und_lager_der_einstellung():
    assert ev.land("laden").last == 4.0 and ev.land("loeschen").last == 2.0 and ev.land("laden", lkw=False).last == 0.0
    b = ev.bahn("B3")
    assert (b.zuege, b.container, b.bloecke_je_zug, b.abholung, b.fahrt_min, b.spiel_s, b.frist_h, b.reserve_min, b.regel) == ((2.0, 6.0, 10.0), 54, 2, 0.5, 4, 120, 3.0, 90, "B3")
    assert ev.bahn(C.KEIN_ZUG).zuege == ()
    assert ev.lager("laden").phi0 == 0.5 and ev.lager("loeschen").phi0 == 0.3 and ev.lager("laden", mit=False) is None


def test_untergrenze():
    assert C.untergrenze_min() == 110.0 and C.untergrenze_min(60) == 57.0


def test_fall_der_seite():
    """Die acht Fälle in der Schreibweise der Seite (Lager, Lkw, Regel); alles andere ist nicht vorgerechnet."""
    assert ev.fall("ohne", "last", C.KEIN_ZUG) == "R0" and ev.fall("mit", "keine", C.KEIN_ZUG) == "Lo" and ev.fall("mit", "last", C.KEIN_ZUG) == "L"
    assert ev.fall("ohne", "last", "B2") == "Z" and ev.fall("mit", "last", "B1") == "G1" and ev.fall("mit", "last", "B2") == "G2" and ev.fall("mit", "last", "B3") == "G3"
    assert ev.fall("mit", "keine", "B2") == "G2o"
    assert ev.fall("ohne", "keine", C.KEIN_ZUG) is None and ev.fall("ohne", "last", "B1") is None and ev.fall("ohne", "last", "B3") is None
    assert ev.fall("mit", "keine", "B1") is None and ev.fall("mit", "keine", "B3") is None and ev.fall("ohne", "keine", "B2") is None
    namen = [ev.fall(lager, lkw, regel) for lager in C.LAGER for lkw in C.LKW for regel in (C.KEIN_ZUG, *C.REGELN)]
    assert sorted(n for n in namen if n) == sorted(C.FAELLE)


def test_konfig_der_zellen():
    land, bahn, lager = ev.konfig("laden", "R0")
    assert land.last == 4.0 and bahn.zuege == () and lager is None
    land, bahn, lager = ev.konfig("loeschen", "Lo")
    assert land.last == 0.0 and bahn.zuege == () and lager.phi0 == 0.3
    land, bahn, lager = ev.konfig("laden", "G3")
    assert land.last == 4.0 and bahn.regel == "B3" and bahn.zuege == (2.0, 6.0, 10.0) and lager.phi0 == 0.5
    land, bahn, lager = ev.konfig("loeschen", "G2o")
    assert land.last == 0.0 and bahn.regel == "B2" and lager is not None
    land, bahn, lager = ev.konfig("laden", "Z")
    assert land.last == 4.0 and bahn.regel == "B2" and lager is None


def test_schluessel_und_zugriff():
    assert ev.schluessel_fall("laden", "RAHMEN", 6, "G2") == "laden|RAHMEN|6|G2"
    daten = {"zellen": {"laden|RAHMEN|6|G2": {"ganz": [1.0, None]}}}
    assert ev.zelle(daten, "laden", "RAHMEN", 6, "G2") == [1.0, None]
    assert ev.beendet([1.0, None, 3.0]) == [1.0, 3.0] and ev.mittel([1.0, 3.0]) == 2.0


def test_mittel_und_standardfehler():
    assert ev.standardfehler([1.0, 3.0]) == pytest.approx(1.0)                  # s = √2, durch √2
    assert ev.standardfehler([5.0, 5.0, 5.0]) == 0.0


def test_differenz_gepaart():
    v = ev.differenz([11.0, 13.0], [10.0, 10.0])
    assert (v.mittel, v.n) == (2.0, 2) and v.prozent == pytest.approx(20.0) and v.se == pytest.approx(math.sqrt(2) / math.sqrt(2) * 1.0)
    assert ev.differenz([11.0, 12.0, None], [10.0, 10.0, 10.0]).n == 2                                # ein verklemmter Lauf fällt aus beiden Seiten weg


def test_formate():
    assert ev.vorzeichen(5.25) == "+5,2" and ev.vorzeichen(-0.31) == "−0,3" and ev.vorzeichen(0.04) == "±0,0" and ev.vorzeichen(-0.04) == "±0,0"
    assert ev.komma(12.345) == "12,3" and ev.komma(0.987, 0) == "1"
    assert ev.tausend(3303.4) == "3 303" and ev.tausend(4800) == "4 800" and ev.tausend(999) == "999" and ev.tausend(-1234.56, 1) == "−1 234,6" and ev.tausend(1234567) == "1 234 567"


@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
def test_ohne_alles_ist_der_kern(betrieb):
    """Kein Lager, kein Zug, keine Lkw: derselbe Lauf wie im Kern, Satz für Satz."""
    a = an.Anlage(variante=an.RAHMEN, betrieb=betrieb, n_fahrzeuge=6, n_container=250)
    kern = ts_sim.laufe(a, 7, protokoll=True)
    neu = ev.einzellauf(a, ev.land(betrieb, lkw=False), ev.bahn(C.KEIN_ZUG), None, 7)
    assert neu.saetze == kern.saetze and not neu.verklemmt and neu.zuege == []


@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
def test_ohne_lager_ist_der_bahn_baustein(betrieb):
    """Ohne Lager (mit Lkw und Zug): derselbe Lauf wie im Bahn-Baustein."""
    a = an.Anlage(variante=an.ATT, betrieb=betrieb, n_fahrzeuge=6, n_container=250)
    erg, _ = ts_bahn.laufe(a, 7, ev.land(betrieb), ev.bahn("B2"), protokoll=True)
    neu = ev.einzellauf(a, ev.land(betrieb), ev.bahn("B2"), None, 7)
    assert neu.saetze == erg.saetze and not neu.verklemmt


@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
def test_ohne_zug_und_lkw_ist_der_lager_baustein(betrieb):
    """Mit Lager, ohne Lkw und ohne Zug: derselbe Lauf wie im Lager-Baustein."""
    a = an.Anlage(variante=an.RAHMEN, betrieb=betrieb, n_fahrzeuge=6, n_container=250)
    erg, _ = ts_lager.laufe(a, 7, ev.lager(betrieb), protokoll=True)
    neu = ev.einzellauf(a, ev.land(betrieb, lkw=False), ev.bahn(C.KEIN_ZUG), ev.lager(betrieb), 7)
    assert neu.saetze == erg.saetze and not neu.verklemmt


@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
def test_ohne_zug_und_lager_ist_der_land_baustein(betrieb):
    """Lkw bei Last*, kein Zug, kein Lager: derselbe Lauf wie im Land-Baustein mit der Landregel Ä."""
    a = an.Anlage(variante=an.ATT, betrieb=betrieb, n_fahrzeuge=6, n_container=250)
    land = ev.land(betrieb)
    erg, _ = ts_land.laufe(a, 7, ts_land.Land(last=land.last), "A", protokoll=True)
    neu = ev.einzellauf(a, land, ev.bahn(C.KEIN_ZUG), None, 7)
    assert neu.saetze == erg.saetze and not neu.verklemmt


def test_einzellauf_felder_mit_allem():
    a = ev.anlage(an.RAHMEN, 6, "laden")
    lauf = ev.einzellauf(a, ev.land("laden"), ev.bahn("B2"), ev.lager("laden"), 11000, pruefen=True)
    assert set(lauf.werte) >= set(ev.ALLE_FELDER) and lauf.funde == 0 and lauf.regel_funde == 0 and lauf.werte["status"] == ev.STATUS_OK and lauf.werte["bilanz"] == 1
    w = lauf.werte
    assert 0 < w["ganz"] <= w["g"] and w["n_zuege"] == 3 and w["n_zuege_entfallen"] == 0 and w["n_zub"] == 162 and w["zub_fehlend"] == 0
    assert len(lauf.zuege) == 3 and [round(x[0]) for x in lauf.zuege] == [2, 6, 10] and all(x[1] >= C.untergrenze_min() for x in lauf.zuege)
    assert w["frist_gehalten"] == pytest.approx(sum(x[2] for x in lauf.zuege) / 3)
    assert w["zugdauer_max_s"] == pytest.approx(max(x[1] for x in lauf.zuege) * 60)
    assert w["umst_je_aus"] > 0 and abs(w["phi_anfang"] - 0.5) < 0.01 and w["phi_ende"] < w["phi_anfang"]            # Laden leert das Lager
    assert 0 < w["ausl_bahn"] < 1 and 0 < w["bruecke_warten"] < 1


def test_laufe_ohne_zug_haben_keine_zuege():
    lauf = ev.lauf("laden", an.ATT, 3, "mit", "last", C.KEIN_ZUG, 11002)
    assert lauf.zuege == [] and lauf.werte["n_zuege"] == 0 and lauf.werte["frist_gehalten"] is None


def test_lauf_ist_bei_gleichem_zufalls_seed_gleich():
    a = ev.lauf("loeschen", an.STRADDLE, 3, "mit", "last", "B2", 11003)
    b = ev.lauf("loeschen", an.STRADDLE, 3, "mit", "last", "B2", 11003)
    assert a.werte == b.werte and a.saetze == b.saetze
