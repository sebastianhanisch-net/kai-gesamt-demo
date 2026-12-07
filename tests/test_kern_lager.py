"""Mini-Instanz-Tests je Einheit des Bausteins Lager (ts_lager.py, LAGER.md). Aufruf: python -B -m pytest -p no:cacheprovider test_ts_lager.py
Die Tests stehen in der Quelle (kern_simpy/tests) und in jeder Demo, die den Baustein benutzt."""

import itertools
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HIER.parent))

import pytest  # noqa: E402
import ts_lager as vl  # noqa: E402
import ts_lager_maass as vm  # noqa: E402
import ts_lager_pruefer as vp  # noqa: E402

import tk_anlage as an  # noqa: E402
import tk_regeln as rg  # noqa: E402
import tk_zufall as zf  # noqa: E402
import ts_sim  # noqa: E402

VARIANTEN = ("ATT", "RAHMEN", "STRADDLE")
NAMEN = ("fertig", "zuteilungen", "kranstarts", "eingelagert", "saetze", "ende", "verklemmt", "kopf")


def anlage(variante="RAHMEN", betrieb="laden", fz=3, nc=60, **kw):
    return an.Anlage(n_fahrzeuge=3 * fz, variante=variante, betrieb=betrieb, n_container=nc, **kw)


def klein(variante="RAHMEN", betrieb="laden"):
    """Eine Brücke, ein Block, ein Fahrzeug, ein Container: der Handfall."""
    return an.Anlage(n_fahrzeuge=1, variante=variante, betrieb=betrieb, n_bruecken=1, n_bloecke=1, n_container=1)


def hoehen(**stapel):
    """{(bay, reihe): höhe} → 400 Höhen."""
    h = [0] * vl.N_STAPEL
    for (bay, reihe), x in stapel.items():
        h[vl.stapel_index(bay, reihe)] = x
    return tuple(h)


def seed_fuer(h, bay, reihe, lage, block=0):
    """Der kleinste Seed, bei dem Strom 14 den Platz (bay, reihe, lage) wählt."""
    for seed in range(1000):
        i, l = vl.waehle_container(h, vl._strom(seed, 0, vl.ZWECK_WAHL, 1)[0])
        if vl.stapel_xy(i) == (bay, reihe) and l == lage:
            return seed
    raise AssertionError("kein Seed gefunden")


# ------------------------------------------------------------------ Abschaltung = Kern

@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("betrieb", ("laden", "loeschen"))
def test_lager_aus_ist_der_kern(variante, betrieb):
    a = anlage(variante, betrieb)
    for seed in (5000, 5001):
        alt = ts_sim.laufe(a, seed, rg.Einfach(), protokoll=True)
        neu, t = vl.laufe(a, seed, None, protokoll=True)
        for name in NAMEN:
            assert getattr(neu, name) == getattr(alt, name), name


# ------------------------------------------------------------------ Handfall (Prüfung 5)

def test_handfall_zwei_umstapelungen():
    """Stapel (5,3) Höhe 4, Nachbar (5,2) voll; gesucht Lage 2: zwei Umstapelungen auf (5,4); Dauern von Hand aus den Formeln des Prüfers."""
    h = list(hoehen())
    h[vl.stapel_index(5, 3)] = 4
    h[vl.stapel_index(5, 2)] = 4
    h = tuple(h)
    seed = seed_fuer(h, 5, 3, 2)
    erg, t = vl.laufe(klein(), seed, vl.Lager(anfang=(h,)), protokoll=True)
    wahl = [s for s in erg.saetze if s[0] == "lager_wahl"]
    assert wahl == [("lager_wahl", wahl[0][1], 0, 0, 0, 5, 3, 2, 2)]
    umst = [s for s in erg.saetze if s[0] in ("umst_a", "umst_e")]
    assert [s[0] for s in umst] == ["umst_a", "umst_e", "umst_a", "umst_e"]
    assert all(s[5:] == (5, 3, 5, 4) for s in umst)                               # beide Male auf (5,4)
    t_a = [s[1] for s in umst if s[0] == "umst_a"]
    t_e = [s[1] for s in umst if s[0] == "umst_e"]
    assert [e - a_ for a_, e in zip(t_a, t_e)] == [69_948, 69_948]               # Aufnehmen + Fahren + Absetzen + Zurück, von Hand
    beginn = next(s[1] for s in erg.saetze if s[0] == "kran_a")
    an_ = next(s[1] for s in erg.saetze if s[0] == "kran_an")
    assert an_ - beginn == 18_028 and t_a[0] == an_                              # Anfahrt Zone → (5,3)
    zone = next(s[1] for s in erg.saetze if s[0] == "kran_zone")
    assert zone - t_e[1] == 32_114 + 18_028                                       # Greifen Lage 2, zurück zur Zone
    e = next(s[1] for s in erg.saetze if s[0] == "kran_e")
    assert e - zone == 38_614                                                     # Rahmen: Absetzen auf dem Boden
    assert e - beginn == 18_028 + 2 * 69_948 + 50_142 + 38_614 == 246_680
    assert t.kranlog[0][0][5:] == (2, 2 * 69_948, 0)
    assert vp.pruefe(erg.kopf, erg.saetze) == []
    assert t.hoehe[0][vl.stapel_index(5, 3)] == 1 and t.hoehe[0][vl.stapel_index(5, 4)] == 2 and t.hoehe[0][vl.stapel_index(5, 2)] == 4


def test_handfall_stapel_der_hoehe_eins_ohne_umstapeln():
    h = list(hoehen())
    h[vl.stapel_index(5, 3)] = 1
    h[vl.stapel_index(5, 2)] = 1
    h = tuple(h)
    seed = seed_fuer(h, 5, 3, 1)
    erg, t = vl.laufe(klein(), seed, vl.Lager(anfang=(h,)), protokoll=True)
    assert not any(s[0] in ("umst_a", "umst_e", "kran_an") for s in erg.saetze)
    beginn = next(s[1] for s in erg.saetze if s[0] == "kran_a")
    e = next(s[1] for s in erg.saetze if s[0] == "kran_e")
    assert e - beginn == 18_028 + 38_614 + 18_028 + 38_614                        # wie im Kern mit Lage 1
    assert t.kranlog[0][0][5] == 0 and vp.pruefe(erg.kopf, erg.saetze) == []


def test_kostenlos_zerlegt_nur_die_zeit():
    h = list(hoehen())
    h[vl.stapel_index(5, 3)] = 4
    h[vl.stapel_index(5, 2)] = 4
    h = tuple(h)
    seed = seed_fuer(h, 5, 3, 2)
    erg, t = vl.laufe(klein(), seed, vl.Lager(anfang=(h,), kostenlos=True), protokoll=True)
    beginn = next(s[1] for s in erg.saetze if s[0] == "kran_a")
    e = next(s[1] for s in erg.saetze if s[0] == "kran_e")
    assert e - beginn == 18_028 + 50_142 + 38_614                                 # nur das Auslagern; die Umstapelungen werden gezählt, kosten nichts
    assert sum(1 for s in erg.saetze if s[0] == "umst_e") == 2
    assert t.hoehe[0][vl.stapel_index(5, 4)] == 2
    assert vp.pruefe(erg.kopf, erg.saetze) == []


def test_ziel_nur_dieselbe_bay():
    h = list(hoehen())
    h[vl.stapel_index(5, 3)] = 2
    for r in (2, 4):
        h[vl.stapel_index(5, r)] = 4                     # beide nächsten Nachbarn voll
    i = vl.stapel_index(5, 3)
    assert vl.stapel_xy(vl.ziel_stapel(h, i, 4, False)) == (4, 2)                 # nächster im Block: eine Bay weiter (8,06 s; (4,2), (4,3), (4,4) gleich weit, kleinste Reihe)
    assert vl.stapel_xy(vl.ziel_stapel(h, i, 4, True)) == (5, 1)                  # E1: nur dieselbe Bay, bei Gleichstand die kleinere Reihe


def test_ziel_gleichstand_kleinste_bay_dann_reihe():
    h = list(hoehen())
    i = vl.stapel_index(5, 3)
    h[i] = 1
    assert vl.stapel_xy(vl.ziel_stapel(h, i, 4, False)) == (5, 2)                 # (5,2) und (5,4) gleich weit: kleinere Reihe
    h[vl.stapel_index(5, 2)] = 4
    assert vl.stapel_xy(vl.ziel_stapel(h, i, 4, False)) == (5, 4)


def test_block_voll_kein_ziel():
    h = [2] * vl.N_STAPEL
    assert vl.ziel_stapel(h, 0, 2, False) is None


# ------------------------------------------------------------------ Eine Lage: kein Umstapeln, Kern mit den gewählten Orten (Prüfung 6a)

@pytest.mark.parametrize("variante", VARIANTEN)
def test_eine_lage_laden_ist_der_kern_mit_gewaehlten_orten(variante):
    a = anlage(variante, "laden", nc=60)
    for seed in (5000, 5001):
        erg, t = vl.laufe(a, seed, vl.Lager(phi0=0.9, n_lage=1), protokoll=True)
        assert not any(s[0] in ("umst_a", "umst_e") for s in erg.saetze)
        d = an.zieh_daten(a, seed)
        bay = [list(x) for x in d.bay]
        reihe = [list(x) for x in d.reihe]
        lage = [list(x) for x in d.lage]
        for s in erg.saetze:
            if s[0] == "lager_wahl":
                _, _, j, b, k, ba, re, la, n = s
                bay[b][k], reihe[b][k], lage[b][k] = ba, re, la
        daten = an.Daten(d.block, tuple(map(tuple, bay)), tuple(map(tuple, reihe)), tuple(map(tuple, lage)), d.schiff_ms, d.stillstand_ms)
        alt = ts_sim.laufe(a, seed, rg.Einfach(), daten=daten)
        for name in ("fertig", "zuteilungen", "kranstarts", "eingelagert", "ende", "verklemmt"):
            assert getattr(erg, name) == getattr(alt, name), name


@pytest.mark.parametrize("variante", VARIANTEN)
def test_eine_lage_loeschen_ist_der_kern_mit_gewaehlten_orten(variante):
    a = anlage(variante, "loeschen", nc=60)
    for seed in (5000, 5001):
        erg, t = vl.laufe(a, seed, vl.Lager(phi0=0.1, n_lage=1), protokoll=True)
        d = an.zieh_daten(a, seed)
        bay = [list(x) for x in d.bay]
        reihe = [list(x) for x in d.reihe]
        lage = [list(x) for x in d.lage]
        for s in erg.saetze:
            if s[0] == "lager_platz":
                _, _, j, b, k, ba, re, la = s
                bay[b][k], reihe[b][k], lage[b][k] = ba, re, la
        daten = an.Daten(d.block, tuple(map(tuple, bay)), tuple(map(tuple, reihe)), tuple(map(tuple, lage)), d.schiff_ms, d.stillstand_ms)
        alt = ts_sim.laufe(a, seed, rg.Einfach(), daten=daten)
        for name in ("fertig", "zuteilungen", "kranstarts", "eingelagert", "ende", "verklemmt"):
            assert getattr(erg, name) == getattr(alt, name), name


# ------------------------------------------------------------------ Zustand und Zufall

@pytest.mark.parametrize("aufbau", ("zufaellig", "flach"))
@pytest.mark.parametrize("n_lage", (1, 3, 4))
def test_anfangsbestand_summe_und_grenzen(aufbau, n_lage):
    for phi in (0.3, 0.5, 0.9):
        for j in range(6):
            h = vl.anfangsbestand(5000, j, phi, aufbau, n_lage)
            assert len(h) == 400 and sum(h) == round(phi * 400 * n_lage) and 0 <= min(h) and max(h) <= n_lage
            if aufbau == "flach":
                assert max(h) - min(h) <= 1                                  # flach aufgebaut: höchstens eine Lage Unterschied


def test_anfangsbestand_nur_von_seed_block_phi_aufbau_abhaengig():
    ref = [vl.anfangsbestand(5003, j, 0.5, "zufaellig", 4) for j in range(6)]
    for var, betrieb, fz in itertools.product(VARIANTEN, ("laden", "loeschen"), (3, 6)):
        _, t = vl.laufe(anlage(var, betrieb, fz, nc=20), 5003, vl.Lager(phi0=0.5))
        assert list(t.anfang) == ref
    assert vl.anfangsbestand(5003, 0, 0.5, "zufaellig", 4) != vl.anfangsbestand(5003, 1, 0.5, "zufaellig", 4)
    assert vl.anfangsbestand(5003, 0, 0.5, "zufaellig", 4) != vl.anfangsbestand(5004, 0, 0.5, "zufaellig", 4)


def test_strome_14_bis_16_ueberschneiden_keinen_kernstrom():
    kern = {zf.strom_zustand(s, z, b) for s in (5000, 5001, 6000) for z in range(1, 14) for b in range(6)}
    neu = {zf.strom_zustand(s, z, b) for s in (5000, 5001, 6000) for z in (14, 15, 16) for b in range(6)}
    assert not kern & neu and len(neu) == 3 * 3 * 6
    a = anlage("RAHMEN", "laden", nc=60)
    assert an.zieh_daten(a, 5000) == an.zieh_daten(a, 5000)


def test_wahl_ist_gleichverteilt_unter_den_belegten_plaetzen():
    h = list(hoehen())
    h[0], h[1], h[7] = 2, 1, 3                          # 6 Plätze: (1,0) L1 L2, (1,1) L1, (1,7) L1 L2 L3
    erwartet = [(0, 1), (0, 2), (1, 1), (7, 1), (7, 2), (7, 3)]
    for m, soll in enumerate(erwartet):
        assert vl.waehle_container(h, (m + 0.5) / 6) == soll
    assert vl.waehle_container(h, 0.0) == (0, 1) and vl.waehle_container(h, 0.9999999999999999) == (7, 3)
    with pytest.raises(vl.Lagerfehler):
        vl.waehle_container([0] * 400, 0.3)


def test_platzwahl_zufaellig_und_flach():
    h = [4] * 400
    h[10], h[11] = 3, 1
    assert vl.waehle_platz(h, 0.2, "zufaellig", 4) == 10 and vl.waehle_platz(h, 0.7, "zufaellig", 4) == 11
    assert vl.waehle_platz(h, 0.0, "flach", 4) == 11 and vl.waehle_platz(h, 0.99, "flach", 4) == 11      # nur (11) ist niedrigster
    with pytest.raises(vl.Lagerfehler):
        vl.waehle_platz([4] * 400, 0.5, "zufaellig", 4)


def test_erwartete_umstapelungen_exakt():
    assert vl.erwartete_umstapelungen([[4] + [0] * 399]) == 1.5                      # ein voller Stapel: (0+1+2+3)/4
    assert vl.erwartete_umstapelungen([[1] * 400]) == 0.0
    assert vl.erwartete_umstapelungen([[2, 0], [4, 0]]) == (1 + 6) / 6


# ------------------------------------------------------------------ Läufe: Zähler, Bilanz, Prüfer

@pytest.mark.parametrize("variante", VARIANTEN)
@pytest.mark.parametrize("betrieb", ("laden", "loeschen"))
def test_lauf_bilanz_und_pruefer(variante, betrieb):
    a = anlage(variante, betrieb, nc=80)
    for lager in (vl.Lager(phi0=0.6), vl.Lager(phi0=0.6, kostenlos=True), vl.Lager(phi0=0.6, ziel="bay", einlagern="flach", aufbau="flach")):
        erg, t = vl.laufe(a, 5002, lager, protokoll=True)
        assert not erg.verklemmt
        assert vp.pruefe(erg.kopf, erg.saetze) == []
        assert vp.endzustand(erg.kopf, erg.saetze) == [list(b) for b in t.hoehe]
        for j in range(6):
            assert sum(t.hoehe[j]) == sum(t.anfang[j]) + t.n_ein[j] - t.n_aus[j]
        if betrieb == "laden":
            n_umst = sum(s[8] for s in erg.saetze if s[0] == "lager_wahl")
            assert n_umst == sum(1 for s in erg.saetze if s[0] == "umst_e") == sum(x[5] for j in range(6) for x in t.kranlog[j])
            assert sum(t.n_aus) == a.n_bruecken * a.n_container


def test_pruefer_findet_ein_falsches_umstapelziel():
    erg, t = vl.laufe(anlage("RAHMEN", "laden", nc=60), 5000, vl.Lager(phi0=0.8), protokoll=True)
    assert vp.pruefe(erg.kopf, erg.saetze) == []
    saetze = list(erg.saetze)
    i = next(n for n, s in enumerate(saetze) if s[0] == "umst_a")
    s = saetze[i]
    saetze[i] = s[:7] + ((s[7] % 40) + 1, s[8])                                      # anderes Ziel
    assert vp.pruefe(erg.kopf, saetze)


def test_pruefer_findet_eine_falsche_dauer():
    erg, t = vl.laufe(anlage("RAHMEN", "laden", nc=60), 5000, vl.Lager(phi0=0.8), protokoll=True)
    saetze = list(erg.saetze)
    i = next(n for n, s in enumerate(saetze) if s[0] == "umst_e")
    saetze = [(s[0], s[1] + (1 if n >= i else 0)) + s[2:] for n, s in enumerate(saetze)]          # ab hier eine Millisekunde später
    assert vp.pruefe(erg.kopf, saetze)


def test_lager_voll_ist_ein_befund():
    with pytest.raises(vl.Lagerfehler):
        vl.laufe(anlage("RAHMEN", "loeschen", nc=60), 5000, vl.Lager(phi0=1.0))


def test_kennzahlen_laden_und_loeschen():
    erg, t = vl.laufe(anlage("RAHMEN", "laden", nc=500), 5000, vl.Lager(phi0=0.7))
    z = vm.kennzahlen(t, erg)
    assert z["n_auftraege"] == 1500 and z["umst_gesamt"] == round(z["umst_je_auftrag"] * 1500)
    assert 0 < z["umst_anteil_kranzeit"] < 1 and z["phi_anfang"] == 0.7 and z["phi_ende"] < z["phi_anfang"]
    erg, t = vl.laufe(anlage("RAHMEN", "loeschen", nc=500), 5000, vl.Lager(phi0=0.5))
    z = vm.kennzahlen(t, erg)
    assert z["n_ein"] == 1500 and z["phi_ende"] > z["phi_anfang"] and z["teil2_s"] > 0
