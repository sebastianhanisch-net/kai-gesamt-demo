"""Orakel: Stapelhöhen, Zahl der Umstapelungen, Umstapelziel und -dauer, Einlagerregel (Lage = Höhe + 1) und Bilanz, auf einem zweiten Rechenweg, für Schiff, Lkw und Zubringer des Zuges zugleich.

Alles hier ist aus KERN.md (Zeit und Geometrie), LAGER.md und GESAMT.md neu hingeschrieben: eigene Fahr- und Greifformeln, ein eigener Zähler für die Höhe jedes der 400 Stapel je Block (Anfangsbestand aus dem
Kopf des Protokolls, danach nur Sätze des Ablaufprotokolls: Seeseite `kran_zone`/`kran_e`, Lkw `land_t1`/`land_e`, Zubringer `bahn_t1`/`bahn_e`), die Wahl des Umstapelziels und der Einlagerregel als eigene
Entscheidung. Aus der Demo wird nur gelesen, was geprüft werden soll. Dazu Gegenproben: Wird der Baustein absichtlich falsch gemacht (Gleichstand beim Ziel, eine Millisekunde zu viel Fahrzeit, „flach“ auf den
höchsten Stapel, ein Container aus einem leeren Stapel), muss dieser Orakeltest anschlagen.
"""

import math
import types

import pytest

import ges_constants as C
import ges_evaluation as ev
import tk_anlage as an
import ts_gesamt as tg
import ts_lager as lg

N_STAPEL = 400
N_REIHE = 10


# ------------------------------------------------------------------ eigene Formeln (KERN.md, Abschnitt 2)

def _runde(sekunden):
    return int(math.floor(sekunden * 1000.0 + 0.5))


def _zeit(d, v, a):
    """Sekunden für d Meter bei Höchsttempo v und Beschleunigung a, aus Halbzeit und Dreieck hingeschrieben."""
    if d <= 0:
        return 0.0
    if d >= v * v / a:
        return d / v + v / a
    return 2.0 * math.sqrt(d / a)


def kranfahrt(von, nach):
    """Beide Achsen gleichzeitig: Längs (Bay, 6,5 m) mit 4 m/s und 0,4 m/s², quer (Reihe, 2,8 m) mit 1 m/s und 0,3 m/s²; die langsamere Achse bestimmt die Zeit."""
    return _runde(max(_zeit(abs(von[0] - nach[0]) * 6.5, 4.0, 0.4), _zeit(abs(von[1] - nach[1]) * 2.8, 1.0, 0.3)))


def greifen(hoehe):
    """Aufnehmen oder Absetzen in der Höhe: leer hinunter (1,2 m/s, 0,5 m/s²), 2 s Greifen, beladen hinauf (0,6 m/s, 0,35 m/s²); Hubweg von 13 m herab."""
    d = 13.0 - hoehe
    return _runde(_zeit(d, 1.2, 0.5) + 2.0 + _zeit(d, 0.6, 0.35))


def stapel(lage):
    return (lage - 1) * 2.6


def xy(i):
    """Stapelindex → (Bay ab 1, Reihe ab 0)."""
    return i // N_REIHE + 1, i % N_REIHE


def umstapeldauer(q, hq, z, hz):
    """LAGER.md: Greifen am obersten Container von q (Lage hq), Fahrt nach z, Absetzen auf Lage hz + 1, Fahrt zurück."""
    return greifen(stapel(hq)) + kranfahrt(xy(q), xy(z)) + greifen(stapel(hz + 1)) + kranfahrt(xy(z), xy(q))


def test_formeln_von_hand():
    """Längs 65 m (≥ 40 m: Höchsttempo wird erreicht): 65/4 + 4/0,4 = 26,25 s, quer 8,4 m: 8,4/1 + 1/0,3 = 11,73 s; die längere gilt."""
    assert kranfahrt((0, 0), (10, 3)) == 26_250
    assert kranfahrt((5, 2), (5, 2)) == 0
    assert kranfahrt((0, 0), (1, 0)) == _runde(2.0 * math.sqrt(6.5 / 0.4))            # kurzer Weg: nur Dreieck, 8,06 s
    assert kranfahrt((5, 3), (5, 4)) == 6_110                                           # quer 2,8 m < 3,33 m: Dreieck 2·√(2,8/0,3) = 6,11 s
    assert greifen(0.0) == 38_614                                                       # Hub 13 m: leer 13,233 s, 2 s Greifen, beladen 23,381 s
    assert greifen(stapel(2)) == 32_114 and greifen(stapel(3)) == 25_614
    assert stapel(3) == pytest.approx(5.2)


def test_umstapeldauer_von_hand():
    """Stapel (5, 3) mit Höhe 3 auf (5, 4) mit Höhe 1: Greifen in Lage 3 (25,614 s) + quer 6,11 s + Absetzen in Lage 2 (32,114 s) + 6,11 s = 69,948 s."""
    assert umstapeldauer(4 * N_REIHE + 3, 3, 4 * N_REIHE + 4, 1) == 69_948
    assert (4 * N_REIHE + 3) == 43 and xy(43) == (5, 3)


def test_formeln_gleich_kern():
    for a in range(0, 42, 3):
        for b in range(0, 42, 5):
            for r0, r1 in ((0, 0), (0, 9), (4, 7)):
                assert an.kran_fahrt((a, r0), (b, r1)) == kranfahrt((a, r0), (b, r1))
    for lage in range(1, 5):
        assert an.greifzeit(an.stapelhoehe(lage)) == greifen(stapel(lage))


# ------------------------------------------------------------------ der Zähler: Stapelhöhen und alle Regeln des Lagers aus dem Protokoll

def befunde(kopf, saetze):
    """Geht das Protokoll Satz für Satz durch, führt die Höhe jedes Stapels selbst und meldet jede Abweichung von LAGER.md und GESAMT.md. Liefert (Funde, Höhen am Ende, Zählwerk)."""
    nb = kopf["n_bruecken"]
    L = kopf["lager"]
    n_lage, kostenlos, einlagern, ziel_regel = L["n_lage"], L["kostenlos"], L["einlagern"], L["ziel"]
    h = [list(b) for b in L["anfang"]]
    funde = []
    wahl, umst, ein, lauf = {}, {}, {}, {}
    z = {"wahl": 0, "platz": 0, "umst": 0, "erwartet": 0.0, "varianz": 0.0, "beobachtet": 0, "klasse": {"S": 0, "L": 0, "B": 0}}
    for s in saetze:
        art, t = s[0], s[1]
        if art == "lager_wahl":
            j, b, k, bay, reihe, lage, n = s[2:9]
            i = (bay - 1) * N_REIHE + reihe
            if not 1 <= lage <= h[j][i]:
                funde.append(("Lage außerhalb des Stapels", t, s))
            if n != h[j][i] - lage:
                funde.append(("Umstapelungen ≠ Höhe − Lage", t, s, h[j][i]))
            if (b, k) in wahl:
                funde.append(("zweimal gewählt", t, s))
            wahl[(b, k)] = (i, lage, n)
            umst[(b, k)] = 0
            z["wahl"] += 1
            z["klasse"]["S" if b < nb else "L" if b == nb else "B"] += 1
            # Erwartung bei gleichverteilter Wahl unter den belegten Plätzen: je Platz die Zahl der Container darüber
            belegt = sum(h[j])
            ew = sum(x * (x - 1) / 2 for x in h[j]) / belegt
            e2 = sum((x - 1) * x * (2 * x - 1) / 6 for x in h[j]) / belegt
            z["erwartet"] += ew
            z["varianz"] += e2 - ew * ew
            z["beobachtet"] += n
        elif art == "umst_a":
            j, b, k, b0, r0, b1, r1 = s[2:9]
            q, zi = (b0 - 1) * N_REIHE + r0, (b1 - 1) * N_REIHE + r1
            if (b, k) not in wahl:
                funde.append(("Umstapeln ohne Wahl", t, s))
                continue
            i, lage, n = wahl[(b, k)]
            if q != i or h[j][q] <= lage:
                funde.append(("Umstapeln vom falschen Stapel oder ohne Container darüber", t, s))
            frei = [x for x in range(N_STAPEL) if x != q and h[j][x] < n_lage]
            kandidaten = [x for x in frei if xy(x)[0] == xy(q)[0]] if ziel_regel == "bay" else []
            kandidaten = kandidaten or frei
            soll = min(kandidaten, key=lambda x: (kranfahrt(xy(q), xy(x)), x))            # nächster freier Stapel; Gleichstand: kleinster Index (kleinste Bay, dann Reihe)
            if zi != soll:
                funde.append(("Umstapelziel", t, s, soll))
            umst[(b, k)] += 1
            z["umst"] += 1
            lauf[j] = (t, q, zi, umstapeldauer(q, h[j][q], zi, h[j][zi]))
        elif art == "umst_e":
            j = s[2]
            t0, q, zi, soll_dauer = lauf.pop(j)
            if t - t0 != (0 if kostenlos else soll_dauer):
                funde.append(("Dauer der Umstapelung", t, s, t - t0, soll_dauer))
            h[j][q] -= 1
            h[j][zi] += 1
        elif art in ("kran_zone", "land_t1", "bahn_t1"):
            # Auslagern: Schiff (Laden) mit Brücke und Container, Lkw und Zubringer mit ihrer Nummer
            j = s[2]
            schluessel = (s[3], s[4]) if art == "kran_zone" else (nb if art == "land_t1" else nb + 1, s[3])
            if schluessel in wahl:
                i, lage, n = wahl.pop(schluessel)
                if umst.pop(schluessel) != n or h[j][i] != lage:
                    funde.append(("Zahl der Umstapelungen oder Stand des Stapels beim Auslagern", t, s, h[j][i], lage, n))
                h[j][i] -= 1
        elif art == "lager_platz":
            j, b, k, bay, reihe, lage = s[2:8]
            i = (bay - 1) * N_REIHE + reihe
            offen = [x for x in range(N_STAPEL) if h[j][x] < n_lage]
            if h[j][i] >= n_lage or lage != h[j][i] + 1:
                funde.append(("Lage beim Einlagern ≠ Höhe + 1 oder Stapel voll", t, s))
            if einlagern == "flach" and h[j][i] != min(h[j][x] for x in offen):
                funde.append(("flach: nicht der niedrigste Stapel", t, s))
            ein[(b, k)] = i
            z["platz"] += 1
        elif art in ("kran_e", "land_e", "bahn_e"):
            j = s[2]
            schluessel = (s[3], s[4]) if art == "kran_e" else (nb if art == "land_e" else nb + 1, s[3])
            if schluessel in ein:
                h[j][ein.pop(schluessel)] += 1
        if art in ("umst_e", "kran_zone", "kran_e", "land_t1", "land_e", "bahn_t1", "bahn_e"):
            if any(min(b) < 0 or max(b) > n_lage for b in h):
                funde.append(("Höhe außerhalb 0 … n_lage", t, s))
    if wahl or umst or ein or lauf:
        funde.append(("offene Aufträge am Ende", len(wahl), len(ein)))
    return funde, h, z


def umschlag_aus_saetzen(saetze, n_bruecken, n_container) -> float:
    """„ganz“: n_container geteilt durch die Stunden, bis die letzte Brücke ihren letzten Container fertig hat (Sätze „fertig“)."""
    letzte = {}
    for s in saetze:
        if s[0] == "fertig":
            letzte[s[2]] = s[1]
    assert len(letzte) == n_bruecken
    return n_container / (max(letzte.values()) / 3_600_000)


def _lauf(bauart, betrieb, lager, regel, lkw=True, seed=11000, n_container=150):
    """Ein Lauf mit Protokoll (150 Container je Brücke: kurz genug für den Test, lang genug für zwei Züge)."""
    a = an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=9, n_container=n_container)
    erg, t = tg.laufe(a, seed, ev.land(betrieb, lkw), ev.bahn(regel), lager, protokoll=True)
    return a, types.SimpleNamespace(kopf=erg.kopf, saetze=erg.saetze, verklemmt=erg.verklemmt, hoehe_ende=[list(b) for b in t.hoehe], t=t)


FAELLE = [("laden", ev.lager("laden"), "B2", True), ("laden", ev.lager("laden"), "B1", True), ("laden", tg.Lager(phi0=0.9), "B3", True), ("laden", ev.lager("laden"), C.KEIN_ZUG, True),
          ("laden", ev.lager("laden"), "B2", False), ("loeschen", ev.lager("loeschen"), "B2", True), ("loeschen", tg.Lager(phi0=0.7), "B1", True), ("loeschen", ev.lager("loeschen"), C.KEIN_ZUG, True),
          ("loeschen", tg.Lager(phi0=0.5, einlagern="flach"), "B3", True), ("loeschen", ev.lager("loeschen"), "B2", False)]


@pytest.mark.parametrize("bauart", C.BAUARTEN)
@pytest.mark.parametrize("fall", FAELLE, ids=lambda f: "%s-%s-%s-%s" % (f[0], f[2], f[1].phi0, "lkw" if f[3] else "ohne"))
def test_alle_regeln_des_lagers_am_protokoll(bauart, fall):
    """Jede Umstapelung, jede Wahl, jedes Einlagern und jede Höhe stimmt mit dem eigenen Zähler überein (Schiff, Lkw und Zubringer), und der Endzustand ist der des Terminals."""
    betrieb, lager, regel, lkw = fall
    a, lauf = _lauf(bauart, betrieb, lager, regel, lkw)
    assert not lauf.verklemmt
    funde, h, z = befunde(lauf.kopf, lauf.saetze)
    assert funde == [], (fall, funde[:3])
    assert h == lauf.hoehe_ende                                                  # Stapel für Stapel der Endzustand, den das Terminal meldet
    # Bilanz: jeder Auftrag, der einen Container holt, nimmt einen aus dem Lager, jeder, der einen bringt, legt einen hinein
    holt = {"laden": a.n_bruecken * a.n_container}.get(betrieb, 0)
    holt += sum(1 for s in lauf.saetze if s[0] in ("lkw_an", "zub_an") and "abholung" in s)
    bringt = (a.n_bruecken * a.n_container if betrieb == "loeschen" else 0) + sum(1 for s in lauf.saetze if s[0] in ("lkw_an", "zub_an") and "anlieferung" in s)
    assert z["wahl"] == holt and z["platz"] == bringt
    anfang = sum(map(sum, lauf.kopf["lager"]["anfang"]))
    assert sum(map(sum, h)) == anfang - holt + bringt                            # Höhenbilanz über alle Blöcke
    assert sum(s[0] == "umst_a" for s in lauf.saetze) == sum(s[0] == "umst_e" for s in lauf.saetze) == z["umst"]
    assert z["umst"] == z["beobachtet"]                                           # die Umstapelungen sind genau die Container über den gewählten
    if regel != C.KEIN_ZUG:
        assert z["klasse"]["B"] == sum(1 for s in lauf.saetze if s[0] == "zub_an" and "abholung" in s)
    if lkw:
        assert z["klasse"]["L"] == sum(1 for s in lauf.saetze if s[0] == "lkw_an" and "abholung" in s)


def _abweichung_der_wahl() -> float:
    """Abstand der beobachteten Zahl der Umstapelungen von der Erwartung einer gleichverteilten Wahl, in Standardabweichungen (eigene Erwartung aus dem eigenen Höhenzähler)."""
    abw, erw, var, n_wahl = 0.0, 0.0, 0.0, 0
    for betrieb in ("laden", "loeschen"):
        for seed in range(11000, 11006):
            _, lauf = _lauf("RAHMEN", betrieb, ev.lager(betrieb), "B2", seed=seed)
            funde, _, z = befunde(lauf.kopf, lauf.saetze)
            assert funde == []
            abw += z["beobachtet"] - z["erwartet"]
            erw += z["erwartet"]
            var += z["varianz"]
            n_wahl += z["wahl"]
    assert n_wahl > 1500 and erw > 100
    return abs(abw) / math.sqrt(var)


def test_wahl_ist_gleichverteilt_unter_den_belegten_plaetzen():
    """Die Zahl der Container über dem gewählten, summiert über viele Wahlen, liegt bei der Erwartung einer gleichverteilten Wahl unter den belegten Plätzen: weniger als 4 Standardabweichungen daneben."""
    assert _abweichung_der_wahl() < 4.0


def test_gegenprobe_nur_der_oberste_container(monkeypatch):
    """Ein Baustein, der immer den obersten Container eines gleichverteilt gewählten Stapels nimmt (nie umstapelt), verletzt keine Regel des Zählers, aber die Gleichverteilung: der Test schlägt an."""
    echt = lg.waehle_container
    monkeypatch.setattr(lg, "waehle_container", lambda h, x: (echt(h, x)[0], h[echt(h, x)[0]]))
    assert _abweichung_der_wahl() > 10.0


@pytest.mark.parametrize("betrieb", ["laden", "loeschen"])
def test_umschlag_ganz_aus_den_saetzen(betrieb):
    a = an.Anlage(variante=an.RAHMEN, betrieb=betrieb, n_fahrzeuge=9, n_container=210)           # das Messfenster der Demo braucht mehr als 200 Container je Brücke
    lauf = ev.einzellauf(a, ev.land(betrieb), ev.bahn("B2"), ev.lager(betrieb), 11000)
    assert lauf.werte["ganz"] == pytest.approx(umschlag_aus_saetzen(lauf.saetze, a.n_bruecken, a.n_container), rel=1e-12)
    assert lauf.werte["umst_je_aus"] >= 0 and 0 < lauf.werte["phi_anfang"] < 1


def test_umstapelungen_je_auslagerung_aus_den_saetzen():
    """`umst_je_aus` der Demo gleich der eigenen Zählung: Zahl der Umstapelungen durch Zahl der Auslagerungen, aus den Sätzen."""
    a = an.Anlage(variante=an.ATT, betrieb="laden", n_fahrzeuge=9, n_container=210)
    lauf = ev.einzellauf(a, ev.land("laden"), ev.bahn("B2"), ev.lager("laden"), 11001)
    funde, _, z = befunde(lauf.kopf, lauf.saetze)
    assert funde == [] and lauf.werte["umst_je_aus"] == pytest.approx(z["umst"] / z["wahl"], rel=1e-9)


# ------------------------------------------------------------------ Gegenproben: ein absichtlich falscher Baustein muss auffallen

def _hat_funde(betrieb, lager, regel="B2"):
    _, lauf = _lauf("RAHMEN", betrieb, lager, regel)
    funde, _, _ = befunde(lauf.kopf, lauf.saetze)
    return funde


def test_gegenprobe_kein_fund_beim_unveraenderten_baustein():
    assert _hat_funde("laden", tg.Lager(phi0=0.7)) == [] and _hat_funde("loeschen", tg.Lager(phi0=0.5, einlagern="flach")) == []


def test_gegenprobe_gleichstand_beim_ziel(monkeypatch):
    """Bei gleicher Fahrzeit nimmt der Baustein den Stapel mit dem GRÖSSTEN Index: Der Orakeltest meldet das Umstapelziel."""
    def falsch(i, nur_bay):
        von = lg.stapel_xy(i)
        k = [j for j in range(lg.N_STAPEL) if j != i and (not nur_bay or lg.stapel_xy(j)[0] == von[0])]
        k.sort(key=lambda j: (an.kran_fahrt(von, lg.stapel_xy(j)), -j))
        return tuple(k)

    monkeypatch.setattr(lg, "nachbarn", falsch)
    assert any(f[0] == "Umstapelziel" for f in _hat_funde("laden", tg.Lager(phi0=0.7)))


def test_gegenprobe_eine_millisekunde_zu_viel(monkeypatch):
    """Die Fahrzeit des Krans ist im Baustein um 1 ms zu lang: Die Dauer der Umstapelung stimmt nicht mehr mit der eigenen Formel."""
    echt = tg.an
    schein = types.SimpleNamespace(**{n: getattr(echt, n) for n in dir(echt) if not n.startswith("__")})
    schein.kran_fahrt = lambda a, b: echt.kran_fahrt(a, b) + 1
    monkeypatch.setattr(tg, "an", schein)
    assert any(f[0] == "Dauer der Umstapelung" for f in _hat_funde("laden", tg.Lager(phi0=0.7)))


def test_gegenprobe_flach_auf_den_hoechsten_stapel(monkeypatch):
    """„Flach“ lagert auf den höchsten statt den niedrigsten Stapel mit freiem Platz ein: Der Orakeltest meldet die Einlagerregel."""
    echt = lg.waehle_platz

    def falsch(h, x, regel, n_lage):
        if regel != "flach":
            return echt(h, x, regel, n_lage)
        offen = [i for i in range(lg.N_STAPEL) if h[i] < n_lage]
        m = max(h[i] for i in offen)
        return [i for i in offen if h[i] == m][0]

    monkeypatch.setattr(lg, "waehle_platz", falsch)
    assert any(f[0] == "flach: nicht der niedrigste Stapel" for f in _hat_funde("loeschen", tg.Lager(phi0=0.5, einlagern="flach")))


def test_gegenprobe_kostenlos_wird_erkannt(monkeypatch):
    """Ein Baustein, der das Umstapeln trotz „kostet“ nichts kosten lässt, fällt bei der Dauer auf."""
    monkeypatch.setattr(tg.GesamtTerminal, "kranzeit", lambda self, ticks: 0)
    assert any(f[0] == "Dauer der Umstapelung" for f in _hat_funde("laden", tg.Lager(phi0=0.7)))
