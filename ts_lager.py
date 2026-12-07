"""Lager mit Gedächtnis (LAGER.md): Stapelzustand und Umstapeln als Unterklasse des SimPy-Terminals (der Kern bleibt unverändert).

Jeder Block hat 40 Bays × 10 Reihen = 400 Stapel mit höchstens ``n_lage`` (Standard 4) Lagen. Ein Stapel hat keine Lücken: Höhe h heißt, dass die Lagen 1 bis h belegt sind.
Ein Container ist ein Platz; es gibt keine Größen, Gewichte oder Klassen.

* **Laden (Auslagern):** Beim Beginn des Kranauftrags wird der Container gleichverteilt unter den belegten Plätzen des Blocks gezogen (Strom 14). Liegen k Container über
  ihm, besteht der Auftrag aus der Anfahrt, k Umstapelungen und dem Auslagern. Eine Umstapelung nimmt den obersten Container des Stapels, setzt ihn auf den nächstgelegenen
  anderen Stapel mit freiem Platz (kleinste Fahrzeit des Krans, Gleichstand: kleinste Bay, dann kleinste Reihe; Empfindlichkeit ``ziel="bay"``: zuerst nur dieselbe Bay)
  und fährt zum Stapel zurück. Alle Dauern sind die Kernformeln (``an.kran_fahrt``, ``an.greifzeit``).
* **Löschen (Einlagern):** Beim Beginn von Teil 2 wird der Stapel gewählt: zufällig unter den Stapeln mit freiem Platz (Strom 16; ``einlagern="zufaellig"``) oder
  unter den niedrigsten (``"flach"``). Die Lage ist die Höhe plus 1.
* **Anfangsbestand:** je Block round(phi0 · 400 · n_lage) Container nacheinander auf einen zufälligen Stapel mit freiem Platz (Strom 15; ``aufbau="zufaellig"``) oder auf einen
  der niedrigsten (``"flach"``); oder ausdrücklich als ``anfang`` (Höhen je Block, 400 Zahlen), z. B. der Endzustand eines Löschlaufs.
* **Abschaltung:** ``lager = None`` ist der Kern, Lauf für Lauf bitgleich dem Lauf von ``ts_sim.laufe``.

Neue Zufallszwecke: 14 (Wahl des Containers beim Laden, je Brücke und Container), 15 (Anfangsbestand, je Block), 16 (Einlagerplatz, je Block).

Neue Protokollsätze (nur mit Lager):
``lager_wahl(block, brücke, container, bay, reihe, lage, n_umst)`` direkt nach ``kran_a`` (Laden); ``kran_an(block, brücke, container)`` am Stapel angekommen (nur bei n_umst > 0);
``umst_a`` und ``umst_e (block, brücke, container, von_bay, von_reihe, nach_bay, nach_reihe)``; ``lager_platz(block, brücke, container, bay, reihe, lage)`` nach ``kran_auf`` (Löschen).
Der Container verlässt das Lager mit ``kran_zone``; er kommt mit ``kran_e`` auf seinen Platz.
"""

import math
from dataclasses import dataclass
from functools import lru_cache

import ts_sim  # noqa: E402  (zuerst: Suchpfad der tk_-Module)
from ts_takt import Ablauffehler, STAPELKRAN  # noqa: E402

import tk_anlage as an  # noqa: E402
import tk_protokoll as tp  # noqa: E402
import tk_regeln as rg  # noqa: E402
import tk_zufall as zf  # noqa: E402

ZWECK_WAHL, ZWECK_AUFBAU, ZWECK_PLATZ = 14, 15, 16
N_BAY, N_REIHE = an.N_BAY, an.N_REIHE
N_STAPEL = N_BAY * N_REIHE
N_PLATZ_ZIEHUNGEN = 1600                           # je Block vorab gezogene Einlagerplätze (technische Größe, mehr als je ein Block aufnehmen kann)
ZONE = ts_sim.ZONE


class Lagerfehler(Ablauffehler):
    """Lager voll beim Einlagern oder Umstapeln, oder leer beim Auslagern: ein Befund, kein Messwert."""


@dataclass(frozen=True)
class Lager:
    phi0: float = 0.5                  # Anfangsfüllgrad (Anteil belegter Plätze)
    aufbau: str = "zufaellig"          # Anfangsbestand: "zufaellig" | "flach"
    einlagern: str = "zufaellig"       # Platzwahl beim Löschen: "zufaellig" | "flach"
    kostenlos: bool = False            # Umstapelungen kosten keine Kranzeit (nur zerlegend; sie werden weiter gezählt)
    ziel: str = "block"                # Umstapelziel: "block" (nächster freier Stapel im Block) | "bay" (zuerst nur dieselbe Bay)
    n_lage: int = an.N_LAGE            # höchste Stapelhöhe
    anfang: tuple | None = None        # ausdrücklicher Anfangsbestand: je Block 400 Höhen (Index (bay-1)·10 + reihe)

    def __post_init__(self):
        if not 0.0 <= self.phi0 <= 1.0 or not 1 <= self.n_lage <= an.N_LAGE:
            raise ValueError("ungültiges Lager")
        if self.aufbau not in ("zufaellig", "flach") or self.einlagern not in ("zufaellig", "flach") or self.ziel not in ("block", "bay"):
            raise ValueError("ungültiges Lager")


# ------------------------------------------------------------------ Zufall und Zustand

@lru_cache(maxsize=4096)
def _strom(seed, index, zweck, n):
    return tuple(zf.gleichverteilt(zf.strom_zustand(seed, zweck, index), n).tolist())


def waehle(x, n):
    """Index 0 … n−1 aus einer Gleichverteilten x in [0, 1)."""
    return min(int(math.floor(x * n)), n - 1)


@lru_cache(maxsize=4096)
def anfangsbestand(seed, block, phi0, aufbau, n_lage):
    """Höhen der 400 Stapel eines Blocks. Hängt nur von diesen Größen ab (nicht von Regel, Bauart, Fahrzeugzahl)."""
    n = math.floor(phi0 * N_STAPEL * n_lage + 0.5)          # Halbwerte nach oben (LAGER.md Abschnitt 3)
    h = [0] * N_STAPEL
    if n == 0:
        return tuple(h)
    u = _strom(seed, block, ZWECK_AUFBAU, n)
    if aufbau == "zufaellig":
        frei = list(range(N_STAPEL))               # Stapel mit freiem Platz; Entnahme durch Austauschen mit dem letzten
        for x in u:
            p = waehle(x, len(frei))
            i = frei[p]
            h[i] += 1
            if h[i] == n_lage:
                frei[p] = frei[-1]
                frei.pop()
    else:
        ebenen = [list(range(N_STAPEL))] + [[] for _ in range(n_lage)]        # ebenen[m]: Stapel der Höhe m
        for x in u:
            m = next(m for m in range(n_lage) if ebenen[m])
            p = waehle(x, len(ebenen[m]))
            i = ebenen[m][p]
            ebenen[m][p] = ebenen[m][-1]
            ebenen[m].pop()
            h[i] += 1
            if h[i] < n_lage:
                ebenen[m + 1].append(i)
    return tuple(h)


def stapel_xy(i):
    return i // N_REIHE + 1, i % N_REIHE


def stapel_index(bay, reihe):
    return (bay - 1) * N_REIHE + reihe


def waehle_container(h, x):
    """Der m-te belegte Platz in der Folge (bay, reihe, lage) aufsteigend, m gleichverteilt. Liefert (Stapelindex, Lage)."""
    n = sum(h)
    if n == 0:
        raise Lagerfehler("Lager leer beim Auslagern")
    m = waehle(x, n)
    for i, hi in enumerate(h):
        if m < hi:
            return i, m + 1
        m -= hi
    raise AssertionError("unerreichbar")


@lru_cache(maxsize=None)
def nachbarn(i, nur_bay):
    """Die anderen Stapel nach Fahrzeit des Krans von Stapel i aufsteigend; Gleichstand: kleinste Bay, dann kleinste Reihe."""
    von = stapel_xy(i)
    bay = von[0]
    kandidaten = [j for j in range(N_STAPEL) if j != i and (not nur_bay or stapel_xy(j)[0] == bay)]
    kandidaten.sort(key=lambda j: (an.kran_fahrt(von, stapel_xy(j)), j))
    return tuple(kandidaten)


def ziel_stapel(h, i, n_lage, nur_bay):
    """Nächstgelegener anderer Stapel mit freiem Platz; None, wenn der Block sonst voll ist."""
    if nur_bay:
        for j in nachbarn(i, True):
            if h[j] < n_lage:
                return j
    for j in nachbarn(i, False):
        if h[j] < n_lage:
            return j
    return None


def waehle_platz(h, x, regel, n_lage):
    """Stapel für das Einlagern: zufällig unter denen mit freiem Platz (Folge nach Index), oder unter den niedrigsten."""
    offen = [i for i in range(N_STAPEL) if h[i] < n_lage]
    if not offen:
        raise Lagerfehler("Lager voll beim Einlagern")
    if regel == "flach":
        m = min(h[i] for i in offen)
        offen = [i for i in offen if h[i] == m]
    return offen[waehle(x, len(offen))]


def erwartete_umstapelungen(hoehen):
    """Exakt für einen gleichverteilt gezogenen Container: Summe h(h−1)/2 über alle Stapel geteilt durch die Zahl der Container. ``hoehen``: Liste von Höhenlisten."""
    z = sum(h * (h - 1) / 2 for block in hoehen for h in block)
    n = sum(h for block in hoehen for h in block)
    return z / n if n else 0.0


# ------------------------------------------------------------------ Terminal

class LagerTerminal(ts_sim.Terminal):
    def __init__(self, anlage, daten, verfahren, protokoll, lager=None, seed=0):
        self.lager, self.seed = lager, seed
        self.kranlog = [[] for _ in range(anlage.n_bloecke)]   # je Block: (Beginn, Ende, art, bruecke, container, n_umst, umst_ms, teil2_ms)
        self.verlauf = []                                       # (Zeit, belegte Plätze insgesamt) nach jedem Kranauftrag
        self.n_ein = [0] * anlage.n_bloecke
        self.n_aus = [0] * anlage.n_bloecke
        if lager is not None:
            if lager.anfang is not None:
                self.anfang = tuple(tuple(b) for b in lager.anfang)
            else:
                self.anfang = tuple(anfangsbestand(seed, j, lager.phi0, lager.aufbau, lager.n_lage) for j in range(anlage.n_bloecke))
            if len(self.anfang) != anlage.n_bloecke or any(len(b) != N_STAPEL or max(b, default=0) > lager.n_lage for b in self.anfang):
                raise ValueError("ungültiger Anfangsbestand")
            self.hoehe = [list(b) for b in self.anfang]
            self.n_belegt = sum(sum(b) for b in self.anfang)
            self.verlauf.append((0, self.n_belegt))
            self.wahl_u = [_strom(seed, b, ZWECK_WAHL, anlage.n_container) for b in range(anlage.n_bruecken)] if anlage.laden else None
            self.platz_u = [_strom(seed, j, ZWECK_PLATZ, N_PLATZ_ZIEHUNGEN) for j in range(anlage.n_bloecke)] if not anlage.laden else None
        super().__init__(anlage, daten, verfahren, protokoll)

    # ------------------------------------------------------------ Laden

    def kran_auslagern(self, j, auftrag, stand):
        """Stapelkran beim Laden: Anfahrt, Umstapelungen, aus dem Stapel zur Übergabezone. Liefert den neuen Standort."""
        if self.lager is None:
            return (yield from super().kran_auslagern(j, auftrag, stand))
        a, takt, L = self.a, self.takt, self.lager
        b, k = auftrag.b, auftrag.k
        h = self.hoehe[j]
        t0 = takt.jetzt
        i, lage = waehle_container(h, self.wahl_u[b][k])
        bay, reihe = stapel_xy(i)
        quelle = (bay, reihe)
        n_umst = h[i] - lage
        self.satz("kran_a", j, b, k, *stand)
        self.satz("lager_wahl", j, b, k, bay, reihe, lage, n_umst)
        if self.att_block and a.reservierung and not auftrag.auf_platz.triggered:     # Abschnitt 8 des Kerns
            self.uebergabeplaetze[j].belegen()
            auftrag.vorgemerkt = True
            self.satz("vormerk", j, auftrag.fahrzeug)

        # 2. Teil 1: zum Stapelplatz, (umstapeln,) greifen, zur Übergabezone
        umst_ms = 0
        if n_umst == 0:
            teil1 = an.kran_fahrt(stand, quelle) + an.greifzeit(an.stapelhoehe(lage)) + an.kran_fahrt(quelle, ZONE)
            yield takt.nach(self.kranzeit(teil1), STAPELKRAN, j)
        else:
            yield takt.nach(self.kranzeit(an.kran_fahrt(stand, quelle)), STAPELKRAN, j)
            self.satz("kran_an", j, b, k)
            for _ in range(n_umst):
                z = ziel_stapel(h, i, L.n_lage, L.ziel == "bay")
                if z is None:
                    raise Lagerfehler("kein freier Stapel zum Umstapeln (Block %d)" % j)
                ziel = stapel_xy(z)
                dauer = (an.greifzeit(an.stapelhoehe(h[i])) + an.kran_fahrt(quelle, ziel)
                         + an.greifzeit(an.stapelhoehe(h[z] + 1)) + an.kran_fahrt(ziel, quelle))
                self.satz("umst_a", j, b, k, bay, reihe, *ziel)
                yield takt.nach(0 if L.kostenlos else self.kranzeit(dauer), STAPELKRAN, j)
                h[i] -= 1
                h[z] += 1
                umst_ms += dauer
                self.satz("umst_e", j, b, k, bay, reihe, *ziel)
            assert h[i] == lage, (h[i], lage)
            rest = an.greifzeit(an.stapelhoehe(lage)) + an.kran_fahrt(quelle, ZONE)
            yield takt.nach(self.kranzeit(rest), STAPELKRAN, j)
        h[i] -= 1                                    # der Container verlässt das Lager
        self.n_aus[j] += 1
        self.n_belegt -= 1
        self.satz("kran_zone", j, b, k)

        # 3./4. absetzen (wie im Kern)
        if self.att_block:               # erst wenn das ATT auf einem Platz steht
            yield auftrag.auf_platz
            absetzen = a.positionieren_ms + an.greifzeit(an.HOEHE_ATT)
        else:                            # Übergabeplatz ab jetzt belegt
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
        self.kranlog[j].append((t0, takt.jetzt, "L", b, k, n_umst, umst_ms, 0))
        self.verlauf.append((takt.jetzt, self.n_belegt))
        return ZONE

    # ------------------------------------------------------------ Löschen

    def kran_einlagern(self, j, auftrag, stand):
        """Stapelkran beim Löschen: von der Übergabezone auf einen vom Lager gewählten Stapel. Liefert den neuen Standort."""
        if self.lager is None:
            return (yield from super().kran_einlagern(j, auftrag, stand))
        a, takt, L = self.a, self.takt, self.lager
        b, k = auftrag.b, auftrag.k
        h = self.hoehe[j]
        t0 = takt.jetzt
        self.satz("kran_a", j, b, k, *stand)

        # 5. Teil 1: zur Übergabezone, (positionieren,) greifen (wie im Kern)
        teil1 = an.kran_fahrt(stand, ZONE) + (a.positionieren_ms if self.att_block else 0) \
            + an.greifzeit(an.HOEHE_ATT if self.att_block else an.HOEHE_BODEN)
        yield takt.nach(self.kranzeit(teil1), STAPELKRAN, j)
        self.satz("kran_auf", j, b, k)
        if self.att_block:
            auftrag.umgesetzt.succeed()
        else:
            self.uebergabeplaetze[j].raeumen()
            self.satz("platz_aus", j, b, k)

        # 5. Teil 2: Stapel wählen, dorthin, absetzen
        i = waehle_platz(h, self.platz_u[j][self.n_ein[j]], L.einlagern, L.n_lage)
        lage = h[i] + 1
        ziel = stapel_xy(i)
        self.satz("lager_platz", j, b, k, *ziel, lage)
        teil2 = an.kran_fahrt(ZONE, ziel) + an.greifzeit(an.stapelhoehe(lage))
        yield takt.nach(self.kranzeit(teil2), STAPELKRAN, j)
        h[i] += 1
        self.n_ein[j] += 1
        self.n_belegt += 1
        self.satz("kran_e", j, b, k)
        self.eingelagert.append((takt.jetzt, j, b, k))
        self.kranlog[j].append((t0, takt.jetzt, "E", b, k, 0, 0, self.kranzeit(teil2)))
        self.verlauf.append((takt.jetzt, self.n_belegt))
        return ziel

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


def kopf_lager(anlage, daten, lager, anfang):
    k = tp.kopf(anlage, daten)
    k["lager"] = {"n_lage": lager.n_lage, "kostenlos": lager.kostenlos, "ziel": lager.ziel, "einlagern": lager.einlagern,
                  "anfang": [list(b) for b in anfang]}
    return k


def laufe(anlage, seed, lager=None, protokoll=False, daten=None):
    """Ein Lauf (Kranregel K1, Fahrzeugregel F1 des Kerns); Ergebnis wie ``ts_sim.laufe``, dazu das Terminal. ``lager=None`` ist der Kern."""
    if daten is None:
        daten = an.zieh_daten(anlage, seed)
    verfahren = rg.Einfach()
    verfahren.start(anlage)
    t = LagerTerminal(anlage, daten, verfahren, protokoll, lager, seed)
    verklemmt, grund = t.laufe()
    kopf = None
    if protokoll:
        kopf = tp.kopf(anlage, daten) if lager is None else kopf_lager(anlage, daten, lager, t.anfang)
    erg = ts_sim.Ergebnis(anlage, seed, t.fertig, t.zuteilungen, t.kranstarts, t.eingelagert, t.takt.jetzt, verklemmt, grund, kopf, t.saetze)
    return erg, t
