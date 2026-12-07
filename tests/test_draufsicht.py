"""Jede Bauart, jeder Betrieb, jede Bahnregel, mit und ohne Lager: Der Protokollprüfer (mit den Sätzen von Lager, Landseite und Zug) findet nichts, und die Draufsicht baut aus dem Protokoll eine Seite mit
Stapelhöhen, Lkw, Zubringern und Zug, deren Skript sich abspielen lässt. Die Draufsicht ist die Kernvorlage, zur Laufzeit um Lager, Land und Zug ergänzt (`ges_szene`); der Kern bleibt unverändert."""

import shutil
import subprocess
from pathlib import Path

import pytest
import streamlit

import ges_constants as C
import ges_evaluation as ev
import ges_szene as gs
import tk_anlage as an
import tk_szene

NODE = shutil.which("node")
NACHRICHT = "streamlit:iframe:setSize"
AB_MS, DAUER_S = 1_800_000, 600


@pytest.mark.parametrize("regel", [C.KEIN_ZUG, *C.REGELN])
@pytest.mark.parametrize("mit_lager", [False, True])
@pytest.mark.parametrize("bauart", C.BAUARTEN)
@pytest.mark.parametrize("betrieb", C.BETRIEBE)
def test_protokoll_ohne_befund(betrieb, bauart, mit_lager, regel):
    a = an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=6, n_container=250)
    lauf = ev.einzellauf(a, ev.land(betrieb), ev.bahn(regel), ev.lager(betrieb, mit_lager), 31, pruefen=True)
    assert not lauf.verklemmt and lauf.funde == 0 and lauf.regel_funde == 0 and lauf.werte["bilanz"] == 1


def test_draufsicht_sendet_die_nachricht_die_streamlit_versteht():
    assert NACHRICHT in tk_szene.VORLAGE.read_text(encoding="utf-8")
    assert NACHRICHT in gs.seite([("x", _szene())], False)
    dateien = list((Path(streamlit.__file__).parent / "static" / "static" / "js").glob("IFrame*.js"))
    assert dateien and any(NACHRICHT in d.read_text(encoding="utf-8") for d in dateien)


def _kleiner_lauf(betrieb="laden", regel="B2", lkw=True, lager=True, von=AB_MS, dauer=DAUER_S, vollstaendig=False):
    a = ev.anlage(an.RAHMEN, 6, betrieb)
    lauf = ev.einzellauf(a, ev.land(betrieb, lkw=lkw), ev.bahn(regel), ev.lager(betrieb, lager), 23)
    return (lauf.kopf, lauf.saetze, 0 if vollstaendig else von, 10 ** 6 if vollstaendig else dauer), lauf


def _szene(*args, **kw):
    return gs.szene(*_kleiner_lauf(*args, **kw)[0])


def _belegungen(sz):
    return [p for g in sz["plaetze_l"] for platz in g for p in platz]


def test_szene_hat_den_stapelzustand_und_land_plaetze():
    sz = _szene()
    lg = sz["lager"]
    assert lg["n_lage"] == 4 and len(lg["h0"]) == 6 and all(len(b) == 400 for b in lg["h0"]) and len(lg["umst"]) == 6 and sz["dauer"] == 600
    assert all(0 <= h <= 4 for b in lg["h0"] for h in b) and lg["aend"] == sorted(lg["aend"], key=lambda x: x[0])
    assert any(lg["umst"]) and any(p[2] == 7 for a in sz["asc"] for p in a)               # Umstapelungen im Ausschnitt, der Kran hat die Phase 7
    assert sz["land"]["plaetze"] == C.PLAETZE and len(sz["plaetze_l"]) == 6 and len(sz["schlange"]) == 6 and all(len(g) == C.PLAETZE for g in sz["plaetze_l"])


def test_szene_mit_allen_klassen_auf_den_landplaetzen():
    sz = _szene(vollstaendig=True)
    assert {p[5] for p in _belegungen(sz)} == {0, 1}                                     # Lkw und Zubringer des Zuges
    assert all(p[2] in (1, 2) for p in _belegungen(sz))
    assert all(q[2] in (0, 1) for liste in sz["schlange"] for q in liste)


def test_lkw_und_zubringer_setzen_die_kranphasen_der_landklassen():
    """Lkw-Aufträge tragen als Brücke n_bruecken, Zubringer n_bruecken + 1."""
    sz = _szene(vollstaendig=True)
    nb = sz["anlage"]["n_bruecken"]
    assert {p[7] for a in sz["asc"] for p in a if p[2] >= 2 and p[7] >= nb} == {nb, nb + 1}
    ohne_lkw = _szene(lkw=False, vollstaendig=True)
    assert {p[7] for a in ohne_lkw["asc"] for p in a if p[2] >= 2 and p[7] >= nb} == {nb + 1}


def test_ohne_alles_bleibt_es_die_szene_des_kerns():
    a = ev.anlage(an.RAHMEN, 6, "laden")
    lauf = ev.einzellauf(a, ev.land("laden", lkw=False), ev.bahn(C.KEIN_ZUG), None, 23)
    sz = gs.szene(lauf.kopf, lauf.saetze, AB_MS, DAUER_S)
    assert "land" not in sz and "plaetze_l" not in sz and "schlange" not in sz and "lager" not in sz
    assert sz == tk_szene.szene(lauf.kopf, lauf.saetze, AB_MS, DAUER_S)                  # Zug um Zug dieselbe Szene wie im Kern


def test_ohne_lager_mit_lkw_und_zug_hat_land_aber_kein_lager():
    sz = _szene(lager=False, vollstaendig=True)
    assert "lager" not in sz and {p[5] for p in _belegungen(sz)} == {0, 1}


def test_nur_lager_hat_den_stapelzustand_aber_kein_land():
    sz = _szene(regel=C.KEIN_ZUG, lkw=False, vollstaendig=True)
    assert "lager" in sz and "land" not in sz and "plaetze_l" not in sz


def test_ohne_zug_mit_lkw_hat_nur_lkw_auf_den_landplaetzen():
    sz = _szene(regel=C.KEIN_ZUG, vollstaendig=True)
    assert {p[5] for p in _belegungen(sz)} == {0}
    assert all(q[2] == 0 for liste in sz["schlange"] for q in liste)


def test_zug_ohne_lkw_hat_nur_zubringer_auf_den_landplaetzen():
    sz = _szene(lkw=False, vollstaendig=True)
    assert {p[5] for p in _belegungen(sz)} == {1}


def test_belegungen_der_szene_sind_die_des_protokolls():
    """Je Fahrzeug eine Nummer: so viele verschiedene wie `zub_platz`- und `lkw_platz`-Sätze des Protokolls (das ganze Protokoll als Ausschnitt)."""
    (kopf, saetze, von, dauer), _ = _kleiner_lauf(vollstaendig=True)
    sz = gs.szene(kopf, saetze, von, dauer)
    zub = sum(s[0] == "zub_platz" for s in saetze)
    lkw = sum(s[0] == "lkw_platz" for s in saetze)
    assert zub == len({p[4] for p in _belegungen(sz) if p[5] == 1}) == 162
    assert lkw == len({p[4] for p in _belegungen(sz) if p[5] == 0}) > 0


@pytest.mark.parametrize("betrieb", C.BETRIEBE)
def test_hoehen_der_szene_aus_dem_protokoll_gleich_dem_endzustand_des_laufs(betrieb):
    """Anfangshöhen plus alle Änderungen der Szene (das ganze Protokoll als Ausschnitt) ergeben, Stapel für Stapel, den Endzustand, den das Terminal meldet (auch für Lkw und Zubringer)."""
    a = ev.anlage(an.RAHMEN, 6, betrieb)
    import ts_gesamt as tg
    erg, t = tg.laufe(a, 23, ev.land(betrieb), ev.bahn("B2"), ev.lager(betrieb), protokoll=True)
    sz = gs.szene(erg.kopf, erg.saetze, 0, 10 ** 6)
    h = [list(b) for b in sz["lager"]["h0"]]
    assert h == [list(b) for b in erg.kopf["lager"]["anfang"]]
    for _, j, i, d in sz["lager"]["aend"]:
        h[j][i] += d
        assert 0 <= h[j][i] <= 4
    assert h == [list(b) for b in t.hoehe]


def test_umstapelphasen_haben_die_dauer_der_umstapelungen():
    """Die Kranphasen 7 füllen die Dauer jeder Umstapelung (auf Zehntelsekunden), die Zahl der Umstapelungen der Szene ist die der Sätze."""
    (kopf, saetze, von, dauer), _ = _kleiner_lauf(vollstaendig=True)
    sz = gs.szene(kopf, saetze, von, dauer)
    t0, dauern = {}, []
    for s in saetze:
        if s[0] == "umst_a":
            t0[s[2]] = s[1]
        elif s[0] == "umst_e":
            dauern.append((s[1] - t0.pop(s[2])) / 1000)
    phasen = sum(p[1] - p[0] for a in sz["asc"] for p in a if p[2] == 7)
    assert sum(len(x) for x in sz["lager"]["umst"]) == len(dauern) > 0
    assert phasen == pytest.approx(sum(dauern), abs=0.1 * 4 * len(dauern))


def test_seite_hat_die_ergaenzungen_fuer_lager_land_und_zug():
    html = gs.seite([("Test", _szene())], False)
    for stelle in ("Draufsicht der Anlage mit Lager, Landseite und Zug", "pal.lage", "z.lh", "pal.bahn", "z.zq", "Stapelkran stapelt um (rosa)", "Stapelhöhe 1 bis 4 Lagen",
                   "Stapelkran bedient einen Zubringer des Zuges (gelb)", "Auf Landplätzen"):
        assert stelle in html, stelle
    assert "Draufsicht der Seeseite" not in html


def test_vorlage_aendert_sich_nicht_unbemerkt():
    """`ges_szene` ersetzt Stellen der Kernvorlage und prüft, dass jede genau einmal vorkommt; hier die Gegenprobe: eine geänderte Vorlage bricht den Import."""
    with pytest.raises(AssertionError):
        gs._ersetze("abc abc", "abc", "x")
    with pytest.raises(AssertionError):
        gs._ersetze("abc", "xyz", "x")


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("betrieb,regel,lkw,lager", [("laden", "B2", True, True), ("laden", "B1", True, False), ("loeschen", "B3", True, True), ("loeschen", "B1", False, True), ("laden", C.KEIN_ZUG, True, True),
                                                      ("laden", C.KEIN_ZUG, False, True), ("loeschen", C.KEIN_ZUG, True, False)])
def test_skript_der_draufsicht(tmp_path, betrieb, regel, lkw, lager):
    seite = tmp_path / "seite.html"
    seite.write_text(gs.seite([("Test", _szene(betrieb, regel, lkw, lager))], False), encoding="utf-8")
    lauf = subprocess.run([NODE, str(Path(__file__).with_name("draufsicht_pruefen.js")), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


@pytest.mark.skipif(NODE is None, reason="Node ist nicht installiert")
def test_skript_zeichnet_stapel_umstapelung_landplaetze_mit_lkw_und_zubringern(tmp_path):
    """Das Skript der Seite gegen einen Ersatz-Zeichenkontext: Die Stapel werden gezeichnet, beim Umstapeln sind zwei umrandet, die Landplätze der Lkw türkis und die der Zubringer gelb."""
    seite = tmp_path / "seite.html"
    seite.write_text(gs.seite([("Test", _szene(von=7_500_000))], False), encoding="utf-8")       # kurz nach der Ankunft des ersten Zuges (2 h)
    skript = tmp_path / "zeichnen.js"
    skript.write_text(r"""
var fs = require("fs"), vm = require("vm");
var html = fs.readFileSync(process.argv[2], "utf-8");
function block(id) { return html.match(new RegExp('<script id="' + id + '"[^>]*>([\\s\\S]*?)</script>'))[1]; }
var daten = JSON.parse(block("daten")), modul = { exports: {} };
vm.runInNewContext(block("kern"), { module: modul, Math: Math });
var Kern = modul.exports, sz = daten.felder[0].szene;
var pal = Kern.palette(false), farben = {};
pal.lage.forEach(function (f, i) { farben[f] = i + 1; });
var gesehen = { lkw: 0, zub: 0, umrandet: 0, stapel: 0 };
function kontext() {
  var c = {};
  ["save", "restore", "beginPath", "rect", "clip", "moveTo", "lineTo", "stroke", "setLineDash", "setTransform", "fillText"].forEach(function (n) { c[n] = function () {}; });
  c.strokeRect = function () {
    if (c.strokeStyle === pal.land) { gesehen.lkw++; }
    if (c.strokeStyle === pal.bahn) { gesehen.zub++; }
    if (c.strokeStyle === pal.umst) { gesehen.umrandet++; }
  };
  c.fillRect = function () { if (farben[c.fillStyle]) { gesehen.stapel++; } };
  c.measureText = function (t) { return { width: 6 * String(t).length }; };
  return c;
}
for (var t = 0; t < sz.dauer; t += 20) {
  Kern.zeichneFeld(kontext(), 560, Kern.hoehe(560, sz), sz, Kern.auswerten(sz, t), pal);
}
if (gesehen.stapel === 0) { throw new Error("keine Stapel gezeichnet"); }
if (gesehen.umrandet < 2) { throw new Error("die beiden Stapel einer Umstapelung sind nicht umrandet: " + gesehen.umrandet); }
if (gesehen.lkw === 0) { throw new Error("kein Landplatz mit Lkw gezeichnet"); }
if (gesehen.zub === 0) { throw new Error("kein Landplatz mit Zubringer gezeichnet"); }
console.log("Stapel", gesehen.stapel, "umrandet", gesehen.umrandet, "Landplätze: Lkw", gesehen.lkw, "Zubringer", gesehen.zub);
""", encoding="utf-8")
    lauf = subprocess.run([NODE, str(skript), str(seite)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
