"""Gesamtbaustein (GESAMT.md): Land, Bahn und Lager zugleich, als Unterklasse des Bahn-Bausteins ``ts_bahn.BahnTerminal`` (der Kern und die Bausteine ``ts_land``, ``ts_lager``, ``ts_bahn`` bleiben unverändert).

Die Seeseite arbeitet mit dem Lager wie in ``ts_lager``. Neu ist die Kopplung der Landseite: Lkw und Zubringer des Zuges nehmen ihren Container aus dem wirklichen Stapelzustand (Abholung: gleichverteilt unter den
belegten Plätzen des Blocks, Zufallszweck 21; die Container darüber werden umgestapelt) und lagern in den wirklichen Zustand ein (Anlieferung: Stapel mit freiem Platz, Zufallszweck 22, Regel des Lagers).
Die gezogene Position und Lage aus den Strömen 9 bis 13 (Lkw) und 17 bis 20 (Zug) ist mit Lager ohne Wirkung. Ohne Lager (``lager=None``) ist der Lauf bitgleich dem von ``ts_bahn``; mit Lager ohne Lkw und ohne Zug
bitgleich dem von ``ts_lager``; ohne alles dem Kern.

Zufallsströme 21 und 22: Schlüssel (Seed, Zweck, Nummer). Lkw: Nummer = Block, Index = laufende Nummer der Ankunft in diesem Block. Zubringer: Nummer = 1000 + Zugnummer, Index = Nummer des Containers im Zug.
Neue Protokollsätze gibt es nicht: die Lagersätze ``lager_wahl``, ``umst_a``, ``umst_e``, ``lager_platz`` tragen für Lkw die Pseudo-Brücke ``n_bruecken`` und die Lkw-Nummer, für Zubringer die Pseudo-Brücke
``n_bruecken + 1`` und die Zubringernummer (``kran_an`` kommt nur bei der Seeseite).
"""

from dataclasses import dataclass

import ts_sim  # noqa: E402  (zuerst: Suchpfad der tk_-Module)
import ts_land as tl  # noqa: E402
import ts_bahn as tb  # noqa: E402
import ts_lager as lg  # noqa: E402
from ts_takt import Ablauffehler, STAPELKRAN  # noqa: E402

import tk_anlage as an  # noqa: E402
import tk_protokoll as tp  # noqa: E402

Land, Bahn, Lager, Lagerfehler = tl.Land, tb.Bahn, lg.Lager, lg.Lagerfehler
ZWECK_WAHL_LAND, ZWECK_PLATZ_LAND = 21, 22
ZUG_NUMMER = 1000                                   # Strom-Nummer der Zubringer eines Zuges: 1000 + Zugnummer
ZONE = ts_sim.ZONE


class GesamtTerminal(tb.BahnTerminal):
    def __init__(self, anlage, daten, verfahren, protokoll, land=Land(), bahn=Bahn(), lager=None, seed=0, log=True):
        self.lager = lager
        self.lagerlog = [[] for _ in range(anlage.n_bloecke)]   # je Block: (Beginn, Ende, Klasse S/L/B, Brücke, Nummer, n_umst, umst_ms, teil2_ms)
        self.verlauf = []                                       # (Zeit, belegte Plätze insgesamt) nach jedem Kranauftrag
        self.n_ein = [0] * anlage.n_bloecke                     # alle Einlagerungen je Block (Schiff, Lkw, Zubringer)
        self.n_aus = [0] * anlage.n_bloecke
        self.n_ein_see = [0] * anlage.n_bloecke                 # nur Seeseite (Index in den Strom 16)
        self.zaehl = {"see_aus": 0, "see_ein": 0, "lkw_aus": 0, "lkw_ein": 0, "zub_aus": 0, "zub_ein": 0}
        self.lkw_ord = {}                                       # Lkw-Nummer → laufende Nummer der Ankunft im Block
        self.ord_zaehler = [0] * anlage.n_bloecke
        if lager is not None:
            if lager.anfang is not None:
                self.anfang = tuple(tuple(b) for b in lager.anfang)
            else:
                self.anfang = tuple(lg.anfangsbestand(seed, j, lager.phi0, lager.aufbau, lager.n_lage) for j in range(anlage.n_bloecke))
            if len(self.anfang) != anlage.n_bloecke or any(len(b) != lg.N_STAPEL or max(b, default=0) > lager.n_lage for b in self.anfang):
                raise ValueError("ungültiger Anfangsbestand")
            self.hoehe = [list(b) for b in self.anfang]
            self.n_belegt = sum(sum(b) for b in self.anfang)
            self.verlauf.append((0, self.n_belegt))
            self.wahl_u = [lg._strom(seed, b, lg.ZWECK_WAHL, anlage.n_container) for b in range(anlage.n_bruecken)] if anlage.laden else None
            self.platz_u = [lg._strom(seed, j, lg.ZWECK_PLATZ, lg.N_PLATZ_ZIEHUNGEN) for j in range(anlage.n_bloecke)] if not anlage.laden else None
        super().__init__(anlage, daten, verfahren, protokoll, land, bahn, seed, log)

    # ------------------------------------------------------------ Zufall der Landseite (Zwecke 21 und 22)

    def _n_strom(self, j):
        fest = self.land.fest
        return max(1, len(fest[j]) if fest is not None and j < len(fest) else (0 if fest is not None else self.land.n_ankuenfte))

    def lkw_ablauf(self, j, n):
        self.lkw_ord[n] = self.ord_zaehler[j]
        self.ord_zaehler[j] += 1
        return super().lkw_ablauf(j, n)

    def _u_lkw(self, zweck, j, n):
        return lg._strom(self.seed, j, zweck, self._n_strom(j))[self.lkw_ord[n]]

    def _u_zub(self, zweck, m):
        z, k = self.zub[m][8], self.zub[m][9]
        return lg._strom(self.seed, ZUG_NUMMER + z, zweck, self.bahn.container)[k]

    # ------------------------------------------------------------ gemeinsame Bausteine der Abholung

    def _teil1(self, j, b, k, i, lage, n_umst, stand, ziel_pos, see):
        """Anfahrt, Umstapelungen, Greifen, Fahrt zu ``ziel_pos`` wie die Seeseite in ``ts_lager``. Liefert die Dauer der Umstapelungen (Kernformeln)."""
        takt, L = self.takt, self.lager
        h = self.hoehe[j]
        bay, reihe = lg.stapel_xy(i)
        quelle = (bay, reihe)
        umst_ms = 0
        if n_umst == 0:
            teil1 = an.kran_fahrt(stand, quelle) + an.greifzeit(an.stapelhoehe(lage)) + an.kran_fahrt(quelle, ziel_pos)
            yield takt.nach(self.kranzeit(teil1), STAPELKRAN, j)
        else:
            yield takt.nach(self.kranzeit(an.kran_fahrt(stand, quelle)), STAPELKRAN, j)
            if see:
                self.satz("kran_an", j, b, k)
            for _ in range(n_umst):
                z = lg.ziel_stapel(h, i, L.n_lage, L.ziel == "bay")
                if z is None:
                    raise Lagerfehler("kein freier Stapel zum Umstapeln (Block %d)" % j)
                ziel = lg.stapel_xy(z)
                dauer = (an.greifzeit(an.stapelhoehe(h[i])) + an.kran_fahrt(quelle, ziel)
                         + an.greifzeit(an.stapelhoehe(h[z] + 1)) + an.kran_fahrt(ziel, quelle))
                self.satz("umst_a", j, b, k, bay, reihe, *ziel)
                yield takt.nach(0 if L.kostenlos else self.kranzeit(dauer), STAPELKRAN, j)
                h[i] -= 1
                h[z] += 1
                umst_ms += dauer
                self.satz("umst_e", j, b, k, bay, reihe, *ziel)
            assert h[i] == lage, (h[i], lage)
            rest = an.greifzeit(an.stapelhoehe(lage)) + an.kran_fahrt(quelle, ziel_pos)
            yield takt.nach(self.kranzeit(rest), STAPELKRAN, j)
        return umst_ms

    # ------------------------------------------------------------ Seeseite (wie ts_lager)

    def kran_auslagern(self, j, auftrag, stand):
        if self.lager is None:
            return (yield from super().kran_auslagern(j, auftrag, stand))
        a, takt = self.a, self.takt
        b, k = auftrag.b, auftrag.k
        h = self.hoehe[j]
        t0 = takt.jetzt
        i, lage = lg.waehle_container(h, self.wahl_u[b][k])
        bay, reihe = lg.stapel_xy(i)
        n_umst = h[i] - lage
        self.satz("kran_a", j, b, k, *stand)
        self.satz("lager_wahl", j, b, k, bay, reihe, lage, n_umst)
        if self.att_block and a.reservierung and not auftrag.auf_platz.triggered:
            self.uebergabeplaetze[j].belegen()
            auftrag.vorgemerkt = True
            self.satz("vormerk", j, auftrag.fahrzeug)
        umst_ms = yield from self._teil1(j, b, k, i, lage, n_umst, stand, ZONE, True)
        h[i] -= 1
        self.n_aus[j] += 1
        self.zaehl["see_aus"] += 1
        self.n_belegt -= 1
        self.satz("kran_zone", j, b, k)
        if self.att_block:
            yield auftrag.auf_platz
            absetzen = a.positionieren_ms + an.greifzeit(an.HOEHE_ATT)
        else:
            self.uebergabeplaetze[j].belegen()
            self.satz("platz_ein", j, b, k)
            absetzen = an.greifzeit(an.HOEHE_BODEN)
        self.satz("kran_setz", j, b, k)
        yield takt.nach(self.kranzeit(absetzen), STAPELKRAN, j)
        self.satz("kran_e", j, b, k)
        if self.att_block:
            auftrag.umgesetzt.succeed()
        else:
            self.liegt_am_block[j][(b, k)] = auftrag
        self.lagerlog[j].append((t0, takt.jetzt, "S", b, k, n_umst, umst_ms, 0, (bay, reihe, lage)))
        self.verlauf.append((takt.jetzt, self.n_belegt))
        return ZONE

    def kran_einlagern(self, j, auftrag, stand):
        if self.lager is None:
            return (yield from super().kran_einlagern(j, auftrag, stand))
        a, takt, L = self.a, self.takt, self.lager
        b, k = auftrag.b, auftrag.k
        h = self.hoehe[j]
        t0 = takt.jetzt
        self.satz("kran_a", j, b, k, *stand)
        teil1 = an.kran_fahrt(stand, ZONE) + (a.positionieren_ms if self.att_block else 0) \
            + an.greifzeit(an.HOEHE_ATT if self.att_block else an.HOEHE_BODEN)
        yield takt.nach(self.kranzeit(teil1), STAPELKRAN, j)
        self.satz("kran_auf", j, b, k)
        if self.att_block:
            auftrag.umgesetzt.succeed()
        else:
            self.uebergabeplaetze[j].raeumen()
            self.satz("platz_aus", j, b, k)
        i = lg.waehle_platz(h, self.platz_u[j][self.n_ein_see[j]], L.einlagern, L.n_lage)
        lage = h[i] + 1
        ziel = lg.stapel_xy(i)
        self.satz("lager_platz", j, b, k, *ziel, lage)
        teil2 = an.kran_fahrt(ZONE, ziel) + an.greifzeit(an.stapelhoehe(lage))
        yield takt.nach(self.kranzeit(teil2), STAPELKRAN, j)
        h[i] += 1
        self.n_ein_see[j] += 1
        self.n_ein[j] += 1
        self.zaehl["see_ein"] += 1
        self.n_belegt += 1
        self.satz("kran_e", j, b, k)
        self.eingelagert.append((takt.jetzt, j, b, k))
        self.lagerlog[j].append((t0, takt.jetzt, "S", b, k, 0, 0, self.kranzeit(teil2), None))
        self.verlauf.append((takt.jetzt, self.n_belegt))
        return ziel

    # ------------------------------------------------------------ Landseite (Lkw) und Zubringer mit Lager

    def _abholung(self, j, b, n, x, stand, vor, klasse, auftrag, schluessel):
        takt, l = self.takt, self.land
        t0 = takt.jetzt
        h = self.hoehe[j]
        i, lage = lg.waehle_container(h, x)
        bay, reihe = lg.stapel_xy(i)
        n_umst = h[i] - lage
        self.satz(vor + "_a", j, n, *stand)
        self.satz("lager_wahl", j, b, n, bay, reihe, lage, n_umst)
        umst_ms = yield from self._teil1(j, b, n, i, lage, n_umst, stand, l.zone, False)
        h[i] -= 1
        self.n_aus[j] += 1
        self.zaehl[schluessel + "_aus"] += 1
        self.n_belegt -= 1
        self.satz(vor + "_t1", j, n)
        yield takt.nach(self.kranzeit(l.positionieren_ms + an.greifzeit(an.HOEHE_ATT)), STAPELKRAN, j)
        self.satz(vor + "_e", j, n)
        auftrag.umgesetzt.succeed()
        self.lagerlog[j].append((t0, takt.jetzt, klasse, b, n, n_umst, umst_ms, 0, (bay, reihe, lage)))
        self.verlauf.append((takt.jetzt, self.n_belegt))
        return l.zone

    def _anlieferung(self, j, b, n, x, stand, vor, klasse, auftrag, schluessel):
        takt, l, L = self.takt, self.land, self.lager
        t0 = takt.jetzt
        h = self.hoehe[j]
        self.satz(vor + "_a", j, n, *stand)
        teil1 = an.kran_fahrt(stand, l.zone) + l.positionieren_ms + an.greifzeit(an.HOEHE_ATT)
        yield takt.nach(self.kranzeit(teil1), STAPELKRAN, j)
        self.satz(vor + "_t1", j, n)
        auftrag.umgesetzt.succeed()
        i = lg.waehle_platz(h, x, L.einlagern, L.n_lage)
        lage = h[i] + 1
        ziel = lg.stapel_xy(i)
        self.satz("lager_platz", j, b, n, *ziel, lage)
        teil2 = an.kran_fahrt(l.zone, ziel) + an.greifzeit(an.stapelhoehe(lage))
        yield takt.nach(self.kranzeit(teil2), STAPELKRAN, j)
        h[i] += 1
        self.n_ein[j] += 1
        self.zaehl[schluessel + "_ein"] += 1
        self.n_belegt += 1
        self.satz(vor + "_e", j, n)
        self.lagerlog[j].append((t0, takt.jetzt, klasse, b, n, 0, 0, self.kranzeit(teil2), None))
        self.verlauf.append((takt.jetzt, self.n_belegt))
        return ziel

    def kran_abholung(self, j, auftrag, stand):
        if self.lager is None:
            return (yield from super().kran_abholung(j, auftrag, stand))
        n = auftrag.k
        return (yield from self._abholung(j, self.nb, n, self._u_lkw(ZWECK_WAHL_LAND, j, n), stand, "land", "L", auftrag, "lkw"))

    def kran_anlieferung(self, j, auftrag, stand):
        if self.lager is None:
            return (yield from super().kran_anlieferung(j, auftrag, stand))
        n = auftrag.k
        return (yield from self._anlieferung(j, self.nb, n, self._u_lkw(ZWECK_PLATZ_LAND, j, n), stand, "land", "L", auftrag, "lkw"))

    def kran_bahn_abholung(self, j, auftrag, stand):
        if self.lager is None:
            return (yield from super().kran_bahn_abholung(j, auftrag, stand))
        m = auftrag.k
        return (yield from self._abholung(j, self.nb + 1, m, self._u_zub(ZWECK_WAHL_LAND, m), stand, "bahn", "B", auftrag, "zub"))

    def kran_bahn_anlieferung(self, j, auftrag, stand):
        if self.lager is None:
            return (yield from super().kran_bahn_anlieferung(j, auftrag, stand))
        m = auftrag.k
        return (yield from self._anlieferung(j, self.nb + 1, m, self._u_zub(ZWECK_PLATZ_LAND, m), stand, "bahn", "B", auftrag, "zub"))

    # ------------------------------------------------------------ Endzustand

    def pruefe_endzustand(self):
        super().pruefe_endzustand()
        if self.lager is None:
            return
        for j, h in enumerate(self.hoehe):
            if sum(h) != sum(self.anfang[j]) + self.n_ein[j] - self.n_aus[j]:
                raise Lagerfehler("Lagerbilanz stimmt nicht (Block %d)" % j)
            if min(h) < 0 or max(h) > self.lager.n_lage:
                raise Lagerfehler("Stapelhöhe außerhalb 0 … n_lage (Block %d)" % j)
        if self.n_belegt != sum(sum(h) for h in self.hoehe):
            raise Lagerfehler("Zähler der belegten Plätze stimmt nicht")
        z = self.zaehl
        if sum(self.n_ein) != z["see_ein"] + z["lkw_ein"] + z["zub_ein"] or sum(self.n_aus) != z["see_aus"] + z["lkw_aus"] + z["zub_aus"]:
            raise Lagerfehler("Containerbilanz nach Klassen stimmt nicht")
        if z["lkw_aus"] != sum(1 for v in self.lkw.values() if v[1]) or z["lkw_ein"] != sum(1 for v in self.lkw.values() if not v[1]):
            raise Lagerfehler("Lkw-Bilanz stimmt nicht")
        if z["zub_aus"] != sum(1 for v in self.zub.values() if v[1]) or z["zub_ein"] != sum(1 for v in self.zub.values() if not v[1]):
            raise Lagerfehler("Zubringer-Bilanz stimmt nicht")


def kopf_gesamt(anlage, daten, land, bahn, lager, anfang):
    k = tb.kopf_bahn(anlage, daten, land, bahn)
    if lager is not None:
        k["lager"] = {"n_lage": lager.n_lage, "kostenlos": lager.kostenlos, "ziel": lager.ziel, "einlagern": lager.einlagern,
                      "anfang": [list(b) for b in anfang]}
    return k


def laufe(anlage, seed, land=Land(), bahn=Bahn(), lager=None, protokoll=False, daten=None, log=True):
    """Ein Lauf mit F1, der Regel Ä zwischen Schiff und Lkw und der Bahnregel ``bahn.regel``, mit dem Lager ``lager`` (``None`` = ohne Lager). Ergebnis wie ``ts_sim.laufe``, dazu das Terminal."""
    if daten is None:
        daten = an.zieh_daten(anlage, seed)
    verfahren = tb.BahnVerfahren(bahn)
    verfahren.start(anlage)
    t = GesamtTerminal(anlage, daten, verfahren, protokoll, land, bahn, lager, seed, log)
    verklemmt, grund = t.laufe()
    erg = ts_sim.Ergebnis(anlage, seed, t.fertig, t.zuteilungen, t.kranstarts, t.eingelagert, t.takt.jetzt, verklemmt, grund,
                          kopf_gesamt(anlage, daten, land, bahn, lager, getattr(t, "anfang", None)) if protokoll else None, t.saetze)
    return erg, t
