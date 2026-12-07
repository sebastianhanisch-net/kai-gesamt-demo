"""Mini-Instanz-Tests je Einheit des Bausteins Gesamt (ts_gesamt.py, GESAMT.md). Aufruf: python -B -m pytest -p no:cacheprovider test_ts_gesamt.py
Die Tests stehen in der Quelle (kern_simpy/tests)."""

import itertools
import math
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HIER.parent))

import pytest  # noqa: E402
import ts_bahn as vb  # noqa: E402
import ts_bahn_maass as bm  # noqa: E402
import ts_bahn_pruefer as bp  # noqa: E402
import ts_gesamt as tg  # noqa: E402
import ts_gesamt_maass as gm  # noqa: E402
import ts_gesamt_pruefer as gp  # noqa: E402
import ts_lager as lg  # noqa: E402
import ts_sim  # noqa: E402

import tk_anlage as an  # noqa: E402

VARIANTEN = ("ATT", "RAHMEN", "STRADDLE")
NAMEN = ("fertig", "zuteilungen", "kranstarts", "eingelagert", "saetze", "ende", "verklemmt")
N_STAPEL = lg.N_STAPEL


def anlage(variante="RAHMEN", betrieb="laden", fz=3, nc=60, **kw):
    return an.Anlage(n_fahrzeuge=3 * fz, variante=variante, betrieb=betrieb, n_container=nc, **kw)


def mini(betrieb="loeschen", **kw):
    return an.Anlage(n_fahrzeuge=1, variante="RAHMEN", betrieb=betrieb, n_bruecken=1, n_bloecke=1, n_container=1, **kw)


def einer(bay, reihe, hoehe):
    """Anfangsbestand eines Blocks mit nur einem Stapel."""
    h = [0] * N_STAPEL
    h[lg.stapel_index(bay, reihe)] = hoehe
    return tuple(h)


# ------------------------------------------------------------------ Handrechnung mit eigenen Formeln

def strecke(d, v, a):
    return 0.0 if d <= 0 else (d / v + v / a if d >= v * v / a else 2.0 * math.sqrt(d / a))


def ms(s):
    return int(math.floor(s * 1000.0 + 0.5))


def kfahrt(p, q):
    return ms(max(strecke(6.5 * abs(p[0] - q[0]), 4.0, 0.4), strecke(2.8 * abs(p[1] - q[1]), 1.0, 0.3)))


def greif(h):
    d = 13.0 - h
    return ms(strecke(d, 1.2, 0.5) + 2.0 + strecke(d, 0.6, 0.35))


ZONE = (41, 0)


def saetze(erg, art):
    return [s for s in erg.saetze if s[0] == art]


# ------------------------------------------------------------------ G0: die Abschaltungen sind bitgleich

def _gleich(x, y):
    return all(getattr(x, n) == getattr(y, n) for n in NAMEN) and x.kopf == y.kopf


@pytest.mark.parametrize("variante, betrieb", list(itertools.product(VARIANTEN, ("laden", "loeschen"))))
def test_g0_ohne_lager_ist_bahn(variante, betrieb):
    a = anlage(variante, betrieb)
    land = vb.Land(last=4.0 if betrieb == "laden" else 2.0)
    bahn = vb.Bahn(zuege=(0.2, 0.6), container=20, regel="B2")
    e1, t1 = tg.laufe(a, 3, land, bahn, None, protokoll=True)
    e2, t2 = vb.laufe(a, 3, land, bahn, protokoll=True)
    assert _gleich(e1, e2) and (t1.lkw, t1.zub, t1.zug, t1.kranlog) == (t2.lkw, t2.zub, t2.zug, t2.kranlog)


@pytest.mark.parametrize("variante, betrieb", list(itertools.product(VARIANTEN, ("laden", "loeschen"))))
def test_g0_ohne_lkw_und_zug_ist_lager(variante, betrieb):
    a = anlage(variante, betrieb)
    L = lg.Lager(phi0=0.5)
    e1, t1 = tg.laufe(a, 3, vb.Land(), vb.Bahn(), L, protokoll=True)
    e2, t2 = lg.laufe(a, 3, L, protokoll=True)
    assert all(getattr(e1, n) == getattr(e2, n) for n in NAMEN)
    assert (t1.hoehe, t1.verlauf, t1.n_ein, t1.n_aus) == (t2.hoehe, t2.verlauf, t2.n_ein, t2.n_aus)
    assert [[(x[0], x[1], x[3], x[4], x[5], x[6], x[7]) for x in b] for b in t1.lagerlog] == [[(x[0], x[1], x[3], x[4], x[5], x[6], x[7]) for x in b] for b in t2.kranlog]


@pytest.mark.parametrize("variante, betrieb", list(itertools.product(VARIANTEN, ("laden", "loeschen"))))
def test_g0_ohne_alles_ist_der_kern(variante, betrieb):
    a = anlage(variante, betrieb)
    e1, _ = tg.laufe(a, 3, vb.Land(), vb.Bahn(), None, protokoll=True)
    e2 = ts_sim.laufe(a, 3, protokoll=True)
    assert all(getattr(e1, n) == getattr(e2, n) for n in NAMEN)


# ------------------------------------------------------------------ Handfälle: Abholung eines Lkw aus einem Stapel von drei Containern

def _abholung(seed, hoehe=3, kostenlos=False, **lager):
    L = lg.Lager(anfang=(einer(20, 4, hoehe),), kostenlos=kostenlos, **lager)
    land = vb.Land(last=1.0, fest=(((0, True, 1, 0, 1),),), ende=3_000_000)
    erg, t = tg.laufe(mini(), seed, land, vb.Bahn(), L, protokoll=True)
    return erg, t


def _erwartet_teil1(lage, n_umst, hoehe=3, kostenlos=False):
    """Anfahrt, n Umstapelungen auf den Stapel (20, 3) (seitlich, bei Gleichstand der niedrigere Index), Greifen, Fahrt zur Zone."""
    quelle, ziel = (20, 4), (20, 3)
    t = kfahrt((0, 0), quelle)
    for k in range(n_umst):
        hi, hz = hoehe - k, k
        t += 0 if kostenlos else greif((hi - 1) * 2.6) + kfahrt(quelle, ziel) + greif(hz * 2.6) + kfahrt(ziel, quelle)
    return t + greif((lage - 1) * 2.6) + kfahrt(quelle, ZONE)


@pytest.mark.parametrize("kostenlos", (False, True))
def test_handfall_abholung_mit_umstapeln(kostenlos):
    gesehen = set()
    for seed in range(40):
        erg, t = _abholung(seed, kostenlos=kostenlos)
        assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze)
        wahl = saetze(erg, "lager_wahl")[0]
        _, _, j, b, n, bay, reihe, lage, n_umst = wahl
        assert (b, n, bay, reihe) == (1, 0, 20, 4) and n_umst == 3 - lage
        gesehen.add(lage)
        a_ = saetze(erg, "land_a")[0][1]
        t1 = saetze(erg, "land_t1")[0][1]
        e = saetze(erg, "land_e")[0][1]
        assert t1 - a_ == _erwartet_teil1(lage, n_umst, kostenlos=kostenlos)
        assert e - t1 == 30_000 + greif(1.5)
        assert sum(t.hoehe[0]) == t.n_belegt == 3                                           # ein Container ging mit dem Lkw, der Schiffscontainer kam hinzu
        assert t.hoehe[0][lg.stapel_index(20, 4)] + t.hoehe[0][lg.stapel_index(20, 3)] >= 2 - 1 + 0
        assert t.zaehl["lkw_aus"] == 1 and t.zaehl["see_ein"] == 1
    assert gesehen == {1, 2, 3}


def test_handfall_anlieferung_auf_gewaehlten_stapel():
    gesehen = set()
    for seed in range(40):
        L = lg.Lager(anfang=(einer(20, 4, 3),))
        land = vb.Land(last=1.0, fest=(((0, False, 1, 0, 1),),), ende=3_000_000)
        erg, t = tg.laufe(mini(), seed, land, vb.Bahn(), L, protokoll=True)
        assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze)
        _, _, j, b, n, bay, reihe, lage = saetze(erg, "lager_platz")[0]
        assert b == 1 and n == 0 and 1 <= bay <= 40 and 0 <= reihe <= 9
        assert lage == (4 if (bay, reihe) == (20, 4) else 1)
        gesehen.add(lage)
        t1 = saetze(erg, "land_t1")[0][1]
        e = saetze(erg, "land_e")[0][1]
        assert e - t1 == kfahrt(ZONE, (bay, reihe)) + greif((lage - 1) * 2.6)
        assert t.zaehl["lkw_ein"] == 1 and t.n_belegt == 5
    assert gesehen == {1, 4}                                                               # 399 leere Stapel (Lage 1) und der Stapel mit drei Containern (Lage 4); beide kommen in 40 Versuchen vor


def test_handfall_zubringer_abholung_wie_lkw(monkeypatch):
    monkeypatch.setattr(vb, "zug_strom", lambda seed, zug, n, abholung: ((True, 1, 0, 1),))
    for seed in range(10):
        L = lg.Lager(anfang=(einer(20, 4, 3),))
        bahn = vb.Bahn(zuege=(0.0,), container=1, bloecke_je_zug=1, fahrt_min=0.5)
        erg, t = tg.laufe(mini(), seed, vb.Land(last=0.0), bahn, L, protokoll=True)
        assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze)
        _, _, j, b, m, bay, reihe, lage, n_umst = saetze(erg, "lager_wahl")[0]
        assert b == 2 and m == 0 and (bay, reihe) == (20, 4) and n_umst == 3 - lage
        assert saetze(erg, "bahn_t1")[0][1] - saetze(erg, "bahn_a")[0][1] == _erwartet_teil1(lage, n_umst)
        assert t.zaehl["zub_aus"] == 1 and t.zaehl["lkw_aus"] == 0


# ------------------------------------------------------------------ Bilanzen als Zähler

@pytest.mark.parametrize("variante, betrieb", list(itertools.product(VARIANTEN, ("laden", "loeschen"))))
def test_bilanzen_und_prueferbilanz_stimmen(variante, betrieb):
    a = anlage(variante, betrieb, fz=3)
    land = vb.Land(last=4.0 if betrieb == "laden" else 2.0)
    bahn = vb.Bahn(zuege=(0.3, 0.8), container=20, regel="B2")
    erg, t = tg.laufe(a, 5, land, bahn, lg.Lager(phi0=0.5), protokoll=True)
    assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze)
    z = t.zaehl
    assert z["lkw_aus"] + z["lkw_ein"] == len(t.lkw) and z["zub_aus"] + z["zub_ein"] == len(t.zub)
    assert sum(t.n_ein) == z["see_ein"] + z["lkw_ein"] + z["zub_ein"] and sum(t.n_aus) == z["see_aus"] + z["lkw_aus"] + z["zub_aus"]
    # die Höhen am Ende allein aus Anfangsbestand und Sätzen: gleich dem Zustand des Terminals
    assert gp.endzustand(erg.kopf, erg.saetze) == t.hoehe
    assert t.n_belegt == sum(sum(h) for h in t.hoehe) == sum(sum(b) for b in t.anfang) + sum(t.n_ein) - sum(t.n_aus)


@pytest.mark.parametrize("feld, wert", [("lkw_aus", 1), ("zub_ein", 1), ("see_ein", -1)])
def test_bilanz_erkennt_falschen_zaehler(feld, wert):
    a = anlage("RAHMEN", "loeschen")
    erg, t = tg.laufe(a, 5, vb.Land(last=2.0), vb.Bahn(zuege=(0.3,), container=20), lg.Lager(phi0=0.5), protokoll=False)
    t.zaehl[feld] += wert
    with pytest.raises(lg.Lagerfehler):
        t.pruefe_endzustand()


def test_hoehenbilanz_erkennt_falsche_hoehe():
    a = anlage("RAHMEN", "loeschen")
    erg, t = tg.laufe(a, 5, vb.Land(last=2.0), vb.Bahn(zuege=(0.3,), container=20), lg.Lager(phi0=0.5), protokoll=False)
    t.hoehe[0][0] = (t.hoehe[0][0] + 1) % 4
    with pytest.raises(lg.Lagerfehler):
        t.pruefe_endzustand()


# ------------------------------------------------------------------ Grenzfälle

def test_leeres_lager_bei_abholung_ist_befund():
    land = vb.Land(last=1.0, fest=(((0, True, 1, 0, 1),),), ende=3_000_000)
    with pytest.raises(lg.Lagerfehler):
        tg.laufe(mini(), 1, land, vb.Bahn(), lg.Lager(phi0=0.0))


def test_volles_lager_bei_anlieferung_ist_befund():
    land = vb.Land(last=1.0, fest=(((0, False, 1, 0, 1),),), ende=3_000_000)
    with pytest.raises(lg.Lagerfehler):
        tg.laufe(mini(), 1, land, vb.Bahn(), lg.Lager(phi0=1.0))


def test_kein_umstapelziel_ist_befund():
    # alle Stapel voll bis auf den, aus dem ausgelagert wird: der Container oben, die darunter haben kein Ziel
    h = [4] * N_STAPEL
    land = vb.Land(last=1.0, fest=(((0, True, 1, 0, 1),),), ende=3_000_000)
    befunde = 0
    for seed in range(20):
        try:
            tg.laufe(mini(), seed, land, vb.Bahn(), lg.Lager(anfang=(tuple(h),)))
        except lg.Lagerfehler:
            befunde += 1
    assert befunde > 0


@pytest.mark.parametrize("variante, betrieb", list(itertools.product(VARIANTEN, ("laden", "loeschen"))))
def test_kranzeit_null_prueft_und_bilanziert(variante, betrieb):
    a = anlage(variante, betrieb, kranzeit_null=True)
    erg, t = tg.laufe(a, 4, vb.Land(last=2.0), vb.Bahn(zuege=(0.2,), container=10), lg.Lager(phi0=0.5), protokoll=True)
    assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze)
    assert all(x[1] - x[0] == 0 for b in t.lagerlog for x in b if x[2] != "S")           # Landseite ohne Kranzeit: jeder Auftrag dauert 0
    assert t.zaehl["lkw_aus"] + t.zaehl["lkw_ein"] == len(t.lkw)


def test_zug_nach_dem_schiffsende_entfaellt_mit_lager():
    a = anlage("RAHMEN", "loeschen", nc=30)
    bahn = vb.Bahn(zuege=(500.0,), container=10, regel="B2")
    erg, t = tg.laufe(a, 2, vb.Land(last=1.0), bahn, lg.Lager(phi0=0.3), protokoll=True)
    assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze)
    assert len(t.zug) == 0 and len(t.zug_entfallen) == 1 and not t.zub


@pytest.mark.parametrize("spiel", (0, 120))
def test_spiel_null_und_normal(spiel):
    a = anlage("RAHMEN", "laden", fz=3)
    bahn = vb.Bahn(zuege=(0.2, 0.4), container=20, spiel_s=spiel, regel="B1")
    erg, t = tg.laufe(a, 6, vb.Land(last=4.0), bahn, lg.Lager(phi0=0.5), protokoll=True)
    assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze)
    assert len(t.zub) == 40 and t.zaehl["zub_aus"] + t.zaehl["zub_ein"] == 40


# ------------------------------------------------------------------ Zufallsströme 21 und 22

def test_zwecke_21_und_22_sind_neu_und_unabhaengig():
    assert (tg.ZWECK_WAHL_LAND, tg.ZWECK_PLATZ_LAND) == (21, 22)
    for index in (0, 1, 1000):
        folgen = {z: lg._strom(7, index, z, 50)[:8] for z in range(1, 23)}
        assert len(set(folgen.values())) == len(folgen)
    assert 21 not in range(1, 21) and 22 not in range(1, 21)


@pytest.mark.parametrize("variante, fz", [("ATT", 1), ("STRADDLE", 6)])
def test_strom_schluessel_der_landseite_unabhaengig_von_bauart_und_fahrzeugen(variante, fz):
    # die Lkw-Ordinale je Block und die Ordinal-Nummer der Zubringer hängen nur von Ankunft und Zug ab
    def lauf(var, f):
        a = anlage(var, "loeschen", fz=f, nc=40)
        erg, t = tg.laufe(a, 9, vb.Land(last=2.0), vb.Bahn(zuege=(0.2,), container=10), lg.Lager(phi0=0.3), protokoll=True)
        return t
    t0, t1 = lauf("RAHMEN", 3), lauf(variante, fz)
    for t in (t0, t1):
        for j in range(t.a.n_bloecke):
            ords = sorted(t.lkw_ord[n] for n, v in t.lkw.items() if v[0] == j)
            assert ords == list(range(len(ords)))
    # gleiche Ankünfte (Zeit, Art, Block) in der Reihenfolge der Nummern
    f0, f1 = [(v[0], v[2]) for _, v in sorted(t0.lkw.items())], [(v[0], v[2]) for _, v in sorted(t1.lkw.items())]
    n = min(len(f0), len(f1))
    assert n >= 10 and f0[:n] == f1[:n]


# ------------------------------------------------------------------ Prüfer

@pytest.fixture(scope="module")
def beispiel():
    a = an.Anlage(n_fahrzeuge=12, variante="RAHMEN", betrieb="laden", n_container=60, n_bruecken=2, n_bloecke=3)
    return a, tg.laufe(a, 5, vb.Land(last=4.0, abholung=0.5), vb.Bahn(zuege=(0.2, 0.5), container=20, regel="B2"), lg.Lager(phi0=0.5), protokoll=True)[0]


def _mutiere(erg, art, feld, delta, bedingung):
    s = [list(x) for x in erg.saetze]
    for x in s:
        if x[0] == art and bedingung(x):
            x[feld] += delta
            break
    else:
        raise AssertionError("kein Satz zum Verändern")
    return gp.pruefe(erg.kopf, [tuple(x) for x in s])


def test_pruefer_ohne_lager_ist_bahnpruefer():
    a = anlage("RAHMEN", "laden")
    erg, _ = tg.laufe(a, 3, vb.Land(last=4.0), vb.Bahn(zuege=(0.2,), container=10), None, protokoll=True)
    assert gp.pruefe(erg.kopf, erg.saetze) == bp.pruefe(erg.kopf, erg.saetze) == []
    s = [list(x) for x in erg.saetze]
    for x in s:
        if x[0] == "land_t1":
            x[1] += 1
            break
    assert gp.pruefe(erg.kopf, [tuple(x) for x in s]) == bp.pruefe(erg.kopf, [tuple(x) for x in s]) != []


@pytest.mark.parametrize("art, feld, delta, klasse", [
    ("lager_wahl", 8, 1, "Lkw"),         # Zahl der Umstapelungen
    ("lager_wahl", 8, 1, "Zubringer"),
    ("lager_platz", 7, 1, "Lkw"),        # falsche Lage
    ("umst_e", 1, 1000, "Lkw"),          # falsche Dauer
    ("umst_e", 1, 1000, "Zubringer"),
    ("lager_wahl", 7, 5, "Lkw"),         # Lage über der Höhe
])
def test_pruefer_erkennt_veraenderte_lagersaetze_der_landseite(beispiel, art, feld, delta, klasse):
    a, erg = beispiel
    pseudo = a.n_bruecken if klasse == "Lkw" else a.n_bruecken + 1
    assert _mutiere(erg, art, feld, delta, lambda x: x[3] == pseudo)


def test_pruefer_erkennt_veraenderte_zeit_der_umstapelung_bei_see(beispiel):
    a, erg = beispiel
    assert _mutiere(erg, "umst_e", 1, 1000, lambda x: x[3] < a.n_bruecken)


def test_pruefer_ohne_veraenderung_ist_still(beispiel):
    assert gp.pruefe(*[beispiel[1].kopf, beispiel[1].saetze]) == []


def test_pruefer_ueber_alle_drei_satzfamilien_zufaellig():
    n = 0
    for variante, betrieb, regel in itertools.product(VARIANTEN, ("laden", "loeschen"), ("B1", "B2", "B3")):
        a = anlage(variante, betrieb, fz=2, nc=40)
        bahn = vb.Bahn(zuege=(0.1, 0.3), container=12, regel=regel)
        try:
            erg, _ = tg.laufe(a, 11, vb.Land(last=4.0 if betrieb == "laden" else 2.0), bahn, lg.Lager(phi0=0.5), protokoll=True)
        except lg.Lagerfehler:
            continue
        assert not erg.verklemmt and not gp.pruefe(erg.kopf, erg.saetze) and not gp.regelzaehler(erg.kopf, erg.saetze)[1]
        n += 1
    assert n >= 12


# ------------------------------------------------------------------ Messgrößen

def test_kennzahlen_ohne_lager_wie_bahn():
    a = anlage("RAHMEN", "laden")
    land, bahn = vb.Land(last=4.0), vb.Bahn(zuege=(0.2,), container=10)
    e1, t1 = tg.laufe(a, 3, land, bahn, None)
    e2, t2 = vb.laufe(a, 3, land, bahn)
    assert gm.kennzahlen(t1, e1) == bm.kennzahlen(t2, e2)


@pytest.mark.parametrize("variante, betrieb", list(itertools.product(VARIANTEN, ("laden", "loeschen"))))
def test_kennzahlen_mit_lager_summen(variante, betrieb):
    a = anlage(variante, betrieb)
    erg, t = tg.laufe(a, 3, vb.Land(last=4.0 if betrieb == "laden" else 2.0), vb.Bahn(zuege=(0.2, 0.7), container=20), lg.Lager(phi0=0.5))
    z = gm.kennzahlen(t, erg)
    assert z["umst_gesamt"] == z["umst_n_S"] + z["umst_n_L"] + z["umst_n_B"] == sum(x[5] for b in t.lagerlog for x in b)
    assert z["aus_n_S"] + z["aus_n_L"] + z["aus_n_B"] == sum(t.n_aus)
    assert z["ein_n_S"] + z["ein_n_L"] + z["ein_n_B"] == sum(t.n_ein)
    assert z["zaehl"] == t.zaehl and 0.0 <= z["phi_ende"] <= 1.0
    assert z["n_lkw"] == len(t.lkw) and z["n_zub"] == len(t.zub)
