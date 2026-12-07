"""Draufsicht mit Lager, Landseite und Zug: erweitert die Szene des Kerns (`tk_szene`) um den Stapelzustand der Blöcke, die Lkw und die Zubringer des Zuges, ohne die Kernquelle zu ändern.

`tk_szene` kennt weder die Sätze des Lagers (lager_wahl, kran_an, umst_a, umst_e, lager_platz) noch die der Landseite (lkw_an, lkw_platz, land_a, land_t1, land_e, land_weg, land_wahl) und des Zuges
(zug_an, zub_an, zub_platz, bahn_a, bahn_t1, bahn_e, bahn_weg, bahn_wahl). Hier liest eine Unterklasse des Bauers sie mit (die Ableitung der Szenen von Stück 6, `lag_szene`, und Stück 7a, `zug_szene`, in einer
Klasse): Die Kranphasen bekommen den gewählten Stapel und die Umstapelungen (Kranphase 7), auch für Lkw (Pseudo-Brücke n_bruecken) und Zubringer (n_bruecken + 1); jede Änderung einer Stapelhöhe wird mit ihrer Zeit
festgehalten; Lkw und Zubringer erscheinen als Belegung der Landplätze je Block und als Schlange davor. Die Seite dazu ist die Vorlage des Kerns, an wenigen Stellen ergänzt (jede Ersetzung wird auf genau
einen Treffer geprüft; ändert sich die Vorlage, bricht der Import, nicht die Darstellung). Wie im Kern rechnet die Szene nichts nach, sie ordnet das Protokoll nur um.

Neue Felder der Szene: `lager` ({`n_lage`, `h0`, `aend`, `umst`}; nur bei einem Lauf mit Lager), `land` ({bay, plaetze}), `plaetze_l` (je Block, je Landplatz: [t0, t1, s, abholung, Nummer, Klasse]
mit s = 1 wartet auf den Kran, 2 wird bedient; Klasse 0 Lkw, 1 Zubringer) und `schlange` (je Block: [t0, t1, Klasse] je Fahrzeug, das auf einen Landplatz wartet; beide nur bei einem Lauf mit Lkw oder Zug).
"""

import json

import tk_anlage as an
import tk_szene as ts
import ts_lager as vl

ZONE = ts.ZONE
LKW, ZUBRINGER = 0, 1


class GesBauer(ts.Bauer):
    """Der Bauer des Kerns, der zusätzlich die Sätze des Lagers, der Landseite und des Zuges liest (ohne diese im Kopf ist er der Bauer des Kerns)."""

    def __init__(self, kopf: dict):
        super().__init__(kopf)
        self.lager = kopf.get("lager")
        self.h = [list(b) for b in self.lager["anfang"]] if self.lager else []
        self.wahl = {}                                       # (Brücke, Container) → (bay, reihe, lage, n_umst); Lkw: Brücke n_bruecken, Zubringer n_bruecken + 1
        self.platz = {}                                      # (Brücke, Container) → (bay, reihe, lage)
        self.umst = {}                                       # (Brücke, Container) → [(t0, t1, bay0, reihe0, bay1, reihe1, Dauern)]
        self.u_offen = {}                                    # Block → Beginn und Dauern der laufenden Umstapelung
        self.aend = []                                       # (Zeit, Block, Stapelindex, ±1) in der Reihenfolge des Protokolls
        self.alle_umst = [[] for _ in range(self.ny)]        # je Block (t0, t1, von, nach)
        self.land = kopf.get("land")
        n = self.land["plaetze"] if self.land else 0
        self.l_platz = [ts.Plaetze(n) for _ in range(self.ny)]
        self.fahrzeug = {}                                   # (Klasse, Nummer) → (Block, abholung, bay, reihe, lage)
        self.warten = {}                                     # (Klasse, Nummer) → (Block, Ankunft), solange es auf einen Landplatz wartet
        self.schlange = [[] for _ in range(self.ny)]         # je Block: (Ankunft, Platz, Klasse)
        self.t1 = {}                                         # (Klasse, Nummer) → Ende von Teil 1
        self.zuege = 0

    # ------------------------------------------------------------------ Lager (Seeseite: Laden)
    def s_lager_wahl(self, t, j, b, k, bay, reihe, lage, n_umst):
        self.wahl[(b, k)] = (bay, reihe, lage, n_umst)
        self.umst[(b, k)] = []

    def s_kran_an(self, t, j, b, k):
        pass

    def s_umst_a(self, t, j, b, k, bay0, reihe0, bay1, reihe1):
        i0, i1 = vl.stapel_index(bay0, reihe0), vl.stapel_index(bay1, reihe1)
        h = self.h[j]
        von, nach = (bay0, reihe0), (bay1, reihe1)
        dauern = (an.greifzeit(an.stapelhoehe(h[i0])), an.kran_fahrt(von, nach), an.greifzeit(an.stapelhoehe(h[i1] + 1)), an.kran_fahrt(nach, von))
        self.u_offen[j] = (t, dauern)

    def s_umst_e(self, t, j, b, k, bay0, reihe0, bay1, reihe1):
        t0, dauern = self.u_offen.pop(j)
        i0, i1 = vl.stapel_index(bay0, reihe0), vl.stapel_index(bay1, reihe1)
        self.umst[(b, k)].append((t0, t, bay0, reihe0, bay1, reihe1, dauern))
        self.alle_umst[j].append((t0, t, i0, i1))
        self.aend.append((t, j, i0, -1))
        self.aend.append((t, j, i1, 1))
        self.h[j][i0] -= 1
        self.h[j][i1] += 1

    def _umst_phasen(self, c, b, k, quelle, stand):
        """Die Umstapelungen eines Auftrags als Kranphasen (Code 7); liefert den Zeitpunkt, an dem der Kran wieder am Stapel steht."""
        for (u0, u1, b0, r0, b1, r1, (g1, f1, g2, f2)) in self.umst[(b, k)]:
            ziel = (b1, r1)
            a = u0
            for dauer, p0, p1 in ((g1, quelle, quelle), (f1, quelle, ziel), (g2, ziel, ziel), (f2, ziel, quelle)):
                e = min(u1, a + dauer)
                c.phase(a, e, 7, p0, p1, b, k)
                a = e
            stand = max(stand, u1)
        return stand

    def s_kran_zone(self, t, j, b, k):
        """Laden: leer zum gewählten Stapel, (umstapeln,) aufnehmen, beladen zur Übergabezone; der Container verlässt das Lager."""
        if not self.lager:
            return super().s_kran_zone(t, j, b, k)
        c = self.kran[j]
        t0, _, _, pos0 = c.auftrag
        bay, reihe, lage, _ = self.wahl[(b, k)]
        quelle = (bay, reihe)
        i = vl.stapel_index(bay, reihe)
        self.aend.append((t, j, i, -1))
        self.h[j][i] -= 1
        if self.k["kranzeit_null"]:
            c.marke = t
            return
        t1 = min(t, t0 + an.kran_fahrt(pos0, quelle))
        c.phase(t0, t1, 2, pos0, quelle, b, k)
        stand = self._umst_phasen(c, b, k, quelle, t1)
        t2 = min(t, stand + an.greifzeit(an.stapelhoehe(lage)))
        c.phase(stand, t2, 3, quelle, quelle, b, k)
        c.phase(t2, t, 4, quelle, ZONE, b, k)

    # ------------------------------------------------------------------ Lager (Seeseite: Löschen)
    def s_lager_platz(self, t, j, b, k, bay, reihe, lage):
        self.platz[(b, k)] = (bay, reihe, lage)

    def s_kran_e(self, t, j, b, k):
        if not self.lager or self.laden:
            return super().s_kran_e(t, j, b, k)
        c = self.kran[j]
        bay, reihe, _ = self.platz[(b, k)]
        ziel = (bay, reihe)
        da = c.marke if self.k["kranzeit_null"] else c.marke + an.kran_fahrt(ZONE, ziel)
        c.phase(c.marke, da, 4, ZONE, ziel, b, k)
        c.phase(da, t, 6, ziel, ziel, b, k)
        c.pos = ziel
        c.auftrag = None
        c.frei_seit, c.frei_code = t, 1 if c.offen else 0
        i = vl.stapel_index(bay, reihe)
        self.aend.append((t, j, i, 1))
        self.h[j][i] += 1

    # ------------------------------------------------------------------ gemeinsame Handgriffe der Landseite und des Zuges
    def _an(self, t, klasse, j, n, abholung, bay, reihe, lage):
        self.fahrzeug[(klasse, n)] = (j, abholung, bay, reihe, lage)
        self.warten[(klasse, n)] = (j, t)

    def _platz(self, t, klasse, j, n):
        _, a = self.warten.pop((klasse, n))
        self.schlange[j].append((a, t, klasse))
        self.l_platz[j].neu(t, (klasse, n), 1, int(self.fahrzeug[(klasse, n)][1]), n, klasse)

    def _auftrag(self, t, klasse, j, n, bay, reihe):
        c = self.kran[j]
        assert (bay, reihe) == c.pos, "Kran %d steht anders als das Protokoll sagt" % j
        c.phase(c.frei_seit, t, c.frei_code, c.pos, c.pos)
        c.auftrag = (t, self.nb + klasse, n, c.pos)
        c.marke = t
        self.l_platz[j].zustand((klasse, n), t, 2)

    def _ende(self, t, klasse, j, n):
        """Die Phasen des Auftrags aus den Zeiten des Protokolls und den Formeln des Kerns (wie `s_kran_zone` und `s_kran_e` es für Schiffsaufträge tun). Mit Lager steht der Stapel im Protokoll
        (`lager_wahl`, `lager_platz`), sonst ist es die gezogene Position aus `lkw_an` und `zub_an`."""
        c = self.kran[j]
        t0, _, _, pos0 = c.auftrag
        t1 = self.t1[(klasse, n)]
        _, abholung, bay, reihe, lage = self.fahrzeug[(klasse, n)]
        zone, nb = (self.land["bay"], 0), self.nb + klasse
        if self.lager:
            if abholung:
                bay, reihe, lage, _ = self.wahl[(nb, n)]
            else:
                bay, reihe, lage = self.platz[(nb, n)]
            i = vl.stapel_index(bay, reihe)
        ort = (bay, reihe)
        if abholung:
            if self.lager:
                self.aend.append((t1, j, i, -1))
                self.h[j][i] -= 1
            if not self.k["kranzeit_null"]:
                a = min(t1, t0 + an.kran_fahrt(pos0, ort))
                c.phase(t0, a, 2, pos0, ort, nb, n)
                stand = self._umst_phasen(c, nb, n, ort, a) if self.lager else a
                b = min(t1, stand + an.greifzeit(an.stapelhoehe(lage)))
                c.phase(stand, b, 3, ort, ort, nb, n)
                c.phase(b, t1, 4, ort, zone, nb, n)
                c.phase(t1, t, 6, zone, zone, nb, n)
            c.pos = zone
        else:
            if not self.k["kranzeit_null"]:
                a = min(t1, t0 + an.kran_fahrt(pos0, zone))
                c.phase(t0, a, 2, pos0, zone, nb, n)
                c.phase(a, t1, 3, zone, zone, nb, n)
                b = min(t, t1 + an.kran_fahrt(zone, ort))
                c.phase(t1, b, 4, zone, ort, nb, n)
                c.phase(b, t, 6, ort, ort, nb, n)
            c.pos = ort
            if self.lager:
                self.aend.append((t, j, i, 1))
                self.h[j][i] += 1
        c.auftrag = None
        c.frei_seit, c.frei_code = t, 1 if c.offen else 0

    # ------------------------------------------------------------------ Lkw
    def s_lkw_an(self, t, j, n, art, bay, reihe, lage):
        self._an(t, LKW, j, n, art == "abholung", bay, reihe, lage)

    def s_lkw_platz(self, t, j, n):
        self._platz(t, LKW, j, n)

    def s_land_a(self, t, j, n, bay, reihe):
        self._auftrag(t, LKW, j, n, bay, reihe)

    def s_land_t1(self, t, j, n):
        self.t1[(LKW, n)] = t

    def s_land_e(self, t, j, n):
        self._ende(t, LKW, j, n)

    def s_land_weg(self, t, j, n):
        self.l_platz[j].frei((LKW, n), t)

    def s_land_wahl(self, t, j, wahl, wahlbar):
        pass

    # ------------------------------------------------------------------ Zug
    def s_zug_an(self, t, z, n_zubringer):
        self.zuege += 1

    def s_zub_an(self, t, j, m, z, k, art, bay, reihe, lage):
        self._an(t, ZUBRINGER, j, m, art == "abholung", bay, reihe, lage)

    def s_zub_platz(self, t, j, m):
        self._platz(t, ZUBRINGER, j, m)

    def s_bahn_a(self, t, j, m, bay, reihe):
        self._auftrag(t, ZUBRINGER, j, m, bay, reihe)

    def s_bahn_t1(self, t, j, m):
        self.t1[(ZUBRINGER, m)] = t

    def s_bahn_e(self, t, j, m):
        self._ende(t, ZUBRINGER, j, m)

    def s_bahn_weg(self, t, j, m):
        self.l_platz[j].frei((ZUBRINGER, m), t)

    def s_bahn_wahl(self, t, j, wahl, wahlbar):
        pass

    def schliesse(self, t: int):
        super().schliesse(t)
        for gruppe in self.l_platz:
            gruppe.schliesse(t)
        for (klasse, _n), (j, a) in self.warten.items():
            self.schlange[j].append((a, t, klasse))


def szene(kopf: dict, saetze, von: int = None, dauer_s: int = ts.FENSTER_S, vorlauf: int = 100) -> dict:
    """Szene des Zeitfensters [von, von + dauer_s] wie `tk_szene.szene`, dazu der Stapelzustand (nur mit Lager) und die Landseite (nur wenn der Lauf Lkw oder einen Zug hat)."""
    if von is None:
        von = ts.fensterbeginn(saetze, kopf["n_bruecken"], vorlauf)
    ende_lauf = saetze[-1][1] if saetze else 0
    bis = min(von + dauer_s * 1000, ende_lauf)
    if bis <= von:
        von, bis = 0, max(1, min(dauer_s * 1000, ende_lauf))
    bauer = GesBauer(kopf)
    bauer.lies(saetze)
    bauer.schliesse(max(ende_lauf, bis))
    nb, ny = bauer.nb, bauer.ny
    s = {
        "anlage": {"n_bruecken": nb, "n_bloecke": ny, "bruecken_x": list(an.BRUECKEN_X[:nb]), "block_x": [20 + 40 * j for j in range(ny)],
                   "block_y": an.BLOCK_Y, "n_bay": an.N_BAY, "bay_m": an.BAY_M, "n_reihe": an.N_REIHE,
                   "p": kopf["plaetze_bruecke"], "z": kopf["plaetze_block"]},
        "kopf": {"betrieb": kopf["betrieb"], "variante": kopf["variante"], "n_fahrzeuge": kopf["n_fahrzeuge"]},
        "von_s": ts._s(ts.zehntel(von)),
        "dauer": ts._s(ts.zehntel(bis - von)),
        "fertig": [[ts._s(ts.zehntel(t - von)) for t in zeiten if von < t <= bis] for zeiten in bauer.fertig],
        "bruecke": [ts._fenster(x, von, bis) for x in bauer.bruecke],
        "fz": [ts._fahrten(f.abschnitte, von, bis) for f in bauer.fz],
        "asc": [ts._kranphasen(c.phasen, von, bis) for c in bauer.kran],
        "plaetze_k": [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.k_platz],
        "plaetze_b": [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.b_platz],
    }
    if bauer.lager:
        h0 = [list(b) for b in bauer.lager["anfang"]]
        for (t, j, i, d) in bauer.aend:
            if t <= von:
                h0[j][i] += d
        s["lager"] = {
            "n_lage": bauer.lager["n_lage"],
            "h0": h0,
            "aend": [[ts._s(ts.zehntel(t - von)), j, i, d] for (t, j, i, d) in sorted(bauer.aend, key=lambda x: x[0]) if von < t <= bis],
            "umst": [[[ts._s(ts.zehntel(t0 - von)), ts._s(ts.zehntel(t1 - von)), i0, i1] for (t0, t1, i0, i1) in liste if t1 > von and t0 < bis]
                     for liste in bauer.alle_umst],
        }
    if bauer.land and bauer.fahrzeug:                    # ohne Lkw und ohne Zug bleibt es (mit oder ohne Lager) die Szene des Kerns bzw. die des Lagers
        s["land"] = {"bay": bauer.land["bay"], "plaetze": bauer.land["plaetze"]}
        s["plaetze_l"] = [[ts._fenster(platz, von, bis) for platz in gruppe.liste] for gruppe in bauer.l_platz]
        s["schlange"] = [ts._fenster(liste, von, bis) for liste in bauer.schlange]
    return s


# ------------------------------------------------------------------ die Seite: Vorlage des Kerns mit Ergänzungen

def _ersetze(text: str, alt: str, neu: str) -> str:
    assert text.count(alt) == 1, "Stelle der Vorlage nicht eindeutig oder nicht mehr da: %r" % alt[:60]
    return text.replace(alt, neu)


def _vorlage() -> str:
    v = ts.VORLAGE.read_text(encoding="utf-8")
    v = _ersetze(v, "<title>Draufsicht der Seeseite</title>", "<title>Draufsicht der Anlage mit Lager, Landseite und Zug</title>")
    # Erklärtext der Legende
    v = _ersetze(v, '<p class="klein">Quer ist die Zeichnung',
                 '<p class="klein">Lager: Jeder Block ist ein Raster aus 40 Bays × 10 Reihen = 400 Stapeln mit höchstens vier Lagen. '
                 'Die Farbe zeigt die Höhe des Stapels zur gezeigten Zeit; sie steht im Protokoll des Laufs, die Seite rechnet nichts nach. Wer einen Container aus dem Lager holt (Schiff beim Laden, Lkw, Zubringer des Zuges), '
                 'bekommt einen zufälligen Container; liegen Container über ihm, stapelt der Stapelkran sie zuerst um (Kran rosa, beide Stapel umrandet). Beim Löschen und bei Anlieferungen '
                 'stellt er den Container auf einen Stapel, den die Einlagerregel wählt.</p>\n'
                 '    <p class="klein">Landseite und Zug: Unter dem Ende jedes Blocks (bei der Landzone am Schiffsende: am Blockkopf unter den '
                 'Übergabeplätzen) liegen die Landplätze, die sich Lkw und die Zubringer des Zuges teilen (ein Zubringer ist ein Terminal-Chassis, das einen Container des Zuges bringt oder holt; '
                 'sein Balken oben ist gelb, der des Lkw dunkel). Wer auf einen Platz wartet, steht in der Schlange (nur als Zahl). Auf dem Platz wartet er auf den Stapelkran '
                 '(orange, schraffiert) oder wird bedient (grün). Der Stapelkran ist türkis, solange er einen Lkw bedient, und gelb, solange er einen Zubringer des Zuges bedient. '
                 'Schiff, Lkw und Zug teilen nur den Stapelkran und das Lager; die Regel sagt, welcher Auftrag als Nächster drankommt, unterbrochen wird nie.</p>\n'
                 '    <p class="klein">Quer ist die Zeichnung')
    # Höhe: unter den Blöcken ist Platz für die Landplätze
    v = _ersetze(v, "return Math.round(w * bildY(Y1) / (weltRechts(sz) - X0)) + BODEN_PX;",
                 "return Math.round(w * bildY(Y1) / (weltRechts(sz) - X0)) + BODEN_PX + (sz.land ? 44 : 0);")
    # Auswertung: Stapelhöhen, laufende Umstapelung, Zähler; Belegung der Landplätze und Schlange (Lkw und Zubringer getrennt gezählt)
    v = _ersetze(v, "    z.pb = plaetze(sz.plaetze_b);\n",
                 "    z.pb = plaetze(sz.plaetze_b);\n"
                 "    z.lh = [];\n"
                 "    z.um = [];\n"
                 "    z.umZahl = null;\n"
                 "    if (sz.lager) {\n"
                 "      var lg = sz.lager, q;\n"
                 "      for (var jj = 0; jj < ny; jj++) { z.lh.push(lg.h0[jj].slice()); z.um.push(null); }\n"
                 "      for (q = 0; q < lg.aend.length && lg.aend[q][0] <= t; q++) { z.lh[lg.aend[q][1]][lg.aend[q][2]] += lg.aend[q][3]; }\n"
                 "      z.umZahl = 0;\n"
                 "      lg.umst.forEach(function (liste, jb) {\n"
                 "        liste.forEach(function (u) {\n"
                 "          if (u[1] <= t) { z.umZahl++; } else if (u[0] <= t) { z.um[jb] = u; }\n"
                 "        });\n"
                 "      });\n"
                 "    }\n"
                 "    z.pl = sz.plaetze_l ? plaetze(sz.plaetze_l) : [];\n"
                 "    z.lq = (sz.schlange || []).map(function (liste) {\n"
                 "      var n = 0;\n"
                 "      for (var q = 0; q < liste.length; q++) { if (liste[q][2] === 0 && liste[q][0] <= t && t < liste[q][1]) { n++; } }\n"
                 "      return n;\n"
                 "    });\n"
                 "    z.zq = (sz.schlange || []).map(function (liste) {\n"
                 "      var n = 0;\n"
                 "      for (var q = 0; q < liste.length; q++) { if (liste[q][2] === 1 && liste[q][0] <= t && t < liste[q][1]) { n++; } }\n"
                 "      return n;\n"
                 "    });\n")
    # Farben
    v = _ersetze(v, 'asc: "#c9a2ff", chipText: "#0b1220"',
                 'asc: "#c9a2ff", umst: "#ff8fc2", lage: ["#2c3a50", "#3f5f90", "#5f8cc6", "#9cc2f0"], land: "#4fd1c5", bahn: "#f0b429", chipText: "#0b1220"')
    v = _ersetze(v, 'asc: "#6f42c1", chipText: "#ffffff"',
                 'asc: "#6f42c1", umst: "#b0246b", lage: ["#d3e2f4", "#92b8e2", "#4f86c6", "#1b4f8f"], land: "#0e7c78", bahn: "#9a6700", chipText: "#ffffff"')
    v = _ersetze(v, '"absetzen"];', '"absetzen", "umstapeln"];')
    # Zeichnen: Stapelhöhen im Block, die beiden Stapel einer laufenden Umstapelung umrandet
    v = _ersetze(v, "      ctx.globalAlpha = 0.35;\n      ctx.beginPath();\n      for (i = 10; i < an.n_bay; i += 10) {\n", """      if (z.lh[j]) {                                    // Stapelhöhen  (JavaScript-Quelltext; lint-ok: ascii-umlaut, dezimalpunkt)
        var hz = z.lh[j], zb = ASC_BREITE / an.n_reihe;
        for (i = 0; i < hz.length; i++) {
          if (hz[i] > 0) {
            var zy = an.block_y + (Math.floor(i / an.n_reihe) + 0.5) * an.bay_m;
            ctx.fillStyle = pal.lage[Math.min(hz[i], pal.lage.length) - 1];
            ctx.fillRect(X(cx - ASC_BREITE / 2 + (i % an.n_reihe) * zb), Y(zy), zb * sc, Math.max(1, Y(zy + an.bay_m) - Y(zy)));
          }
        }
        if (z.um[j]) {
          ctx.strokeStyle = pal.umst;
          ctx.lineWidth = 2;
          [z.um[j][2], z.um[j][3]].forEach(function (si) {
            var uy = an.block_y + (Math.floor(si / an.n_reihe) + 0.5) * an.bay_m;
            ctx.strokeRect(X(cx - ASC_BREITE / 2 + (si % an.n_reihe) * zb) - 1, Y(uy) - 1, zb * sc + 2, Math.max(1, Y(uy + an.bay_m) - Y(uy)) + 2);
          });
        }
      }
      ctx.globalAlpha = 0.35;
      ctx.beginPath();
      for (i = 10; i < an.n_bay; i += 10) {
""")
    # Zeichnen: Landplätze vor den Brücken
    v = _ersetze(v, "    // Brücken\n    for (b = 0; b < nb; b++) {\n", """    // Landseite: Landplätze der Lkw und der Zubringer an jedem Block und ihre Schlange  (JavaScript-Quelltext; lint-ok: ascii-umlaut, dezimalpunkt)
    if (sz.land) {
      for (j = 0; j < ny; j++) {
        var lx = an.block_x[j], ln = sz.land.plaetze;
        var ly0 = an.block_y + (an.n_bay + 0.5) * an.bay_m;
        var ay = sz.land.bay > an.n_bay / 2 ? Y(ly0) + 34 : Y(an.block_y + 0.5 * an.bay_m) + 30;
        var lb = Math.max(9, 5.2 * sc), lh = Math.max(12, 8 * sc);
        for (i = 0; i < ln; i++) {
          var lcx = X(lx + (i - (ln - 1) / 2) * 7);
          var lk = z.pl[j] ? z.pl[j][i] : null;
          ctx.strokeStyle = lk && lk.k === 1 ? pal.bahn : pal.land;
          ctx.lineWidth = 1;
          ctx.strokeRect(lcx - lb / 2 - 1.5, ay - lh / 2 - 1.5, lb + 3, lh + 3);
          if (lk) {
            ctx.fillStyle = lk.s === 2 ? pal.uebergabe : pal.wartet;
            ctx.fillRect(lcx - lb / 2, ay - lh / 2, lb, lh);
            if (lk.s === 1) { schraffur(ctx, lcx - lb / 2, ay - lh / 2, lb, lh, pal.wartetLinie, 4); }
            ctx.fillStyle = lk.k === 1 ? pal.bahn : pal.text;
            ctx.fillRect(lcx - lb / 2, ay - lh / 2, lb, Math.max(3, lh * 0.25));
            if (lk.v === 0) { behaelter(ctx, lcx, ay + lh * 0.12, lb * 0.8, lh * 0.45, pal, false); }
          }
        }
        var wl = z.lq[j] || 0, wz = z.zq[j] || 0;
        ctx.fillStyle = wz > 0 ? pal.bahn : pal.land;
        ctx.textAlign = "center";
        ctx.fillText(wl + wz > 0 ? "warten: Lkw " + wl + ", Zug " + wz : "Land", X(lx), ay + lh / 2 + 12);
      }
    }

    // Brücken
    for (b = 0; b < nb; b++) {
""")
    # Kran: beim Umstapeln rosa, bei Landaufträgen türkis, bei Zubringern des Zuges gelb
    v = _ersetze(v, "      var af = e.code === 0 ? pal.frei : warte ? pal.wartet : pal.asc;",
                 "      var istLand = e.b === nb && e.code >= 2, istBahn = e.b > nb && e.code >= 2;\n"
                 "      var af = e.code === 0 ? pal.frei : warte ? pal.wartet : e.code === 7 ? pal.umst : istBahn ? pal.bahn : istLand ? pal.land : pal.asc;")
    # Text für Screenreader und Zeile unter dem Titel
    v = _ersetze(v, 'return "Im Ausschnitt fertig: " + fertig + "." + (warte ? " Brücken haben bisher " + warte + " der Zeit gewartet." : "");',
                 'var umText = z.umZahl === null ? "" : " Umstapelungen bisher im Ausschnitt: " + z.umZahl + ".";\n'
                 '    var lkwText = "";\n'
                 '    if (z.pl && z.pl.length) {\n'
                 '      var lkwAuf = 0, zugAuf = 0, lkwWart = 0, zugWart = 0;\n'
                 '      z.pl.forEach(function (g) { g.forEach(function (s) { if (s) { if (s.k === 1) { zugAuf++; } else { lkwAuf++; } } }); });\n'
                 '      z.lq.forEach(function (n) { lkwWart += n; });\n'
                 '      z.zq.forEach(function (n) { zugWart += n; });\n'
                 '      lkwText = " Auf Landplätzen: " + lkwAuf + " Lkw und " + zugAuf + " Zubringer des Zuges; vor den Landplätzen wartend: " + lkwWart + " Lkw und " + zugWart + " Zubringer.";\n'
                 '    }\n'
                 '    return "Im Ausschnitt fertig: " + fertig + "." + (warte ? " Brücken haben bisher " + warte + " der Zeit gewartet." : "") + umText + lkwText;')
    # Legende
    v = _ersetze(v, '["asc-frei", "Stapelkran ohne Auftrag"]\n', '["asc-frei", "Stapelkran ohne Auftrag"],\n'
                 '    ["asc-umst", "Stapelkran stapelt um (rosa)"], ["lage", "Stapelhöhe 1 bis 4 Lagen (je dunkler, desto höher)"],\n'
                 '    ["asc-land", "Stapelkran bedient einen Lkw (türkis)"], ["asc-bahn", "Stapelkran bedient einen Zubringer des Zuges (gelb)"],\n'
                 '    ["lkw-wartet", "Wartet auf dem Landplatz auf den Kran"], ["lkw-bedient", "Wird bedient (grün)"], ["zub", "Zubringer des Zuges (gelber Balken oben)"]\n')
    v = _ersetze(v, '      case "asc-frei": kran(pal.frei); break;\n',
                 '      case "asc-frei": kran(pal.frei); break;\n'
                 '      case "asc-umst": kran(pal.umst); break;\n'
                 '      case "lage": for (var qq = 0; qq < pal.lage.length; qq++) { ctx.fillStyle = pal.lage[qq]; ctx.fillRect(3 + qq * 10, cy - 7, 9, 14); } break;\n'
                 '      case "asc-land": kran(pal.land); break;\n'
                 '      case "asc-bahn": kran(pal.bahn); break;\n'
                 '      case "lkw-wartet": ctx.fillStyle = pal.wartet; ctx.fillRect(cx - 5, cy - 8, 10, 16); schraffur(ctx, cx - 5, cy - 8, 10, 16, pal.wartetLinie, 4); break;\n'
                 '      case "lkw-bedient": ctx.fillStyle = pal.uebergabe; ctx.fillRect(cx - 5, cy - 8, 10, 16); break;\n'
                 '      case "zub": ctx.fillStyle = pal.uebergabe; ctx.fillRect(cx - 5, cy - 8, 10, 16); ctx.fillStyle = pal.bahn; ctx.fillRect(cx - 5, cy - 8, 10, 4); break;\n')    # lint-ok: ascii-umlaut (Schlüssel der Palette des Kerns)
    return v


VORLAGE = _vorlage()


def seite(felder: list, dunkel: bool = False) -> str:
    """HTML der Draufsicht mit Lager, Landseite und Zug. `felder`: Liste von (Titel, Szene), höchstens zwei. Nur selbst erzeugte Daten übergeben (kein Escaping von HTML-Quellen)."""
    daten = {"dunkel": bool(dunkel), "felder": [{"titel": titel, "szene": s} for titel, s in felder]}
    text = json.dumps(daten, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")      # „<“ als JSON-Escape: kein Text beendet den Datenblock
    return VORLAGE.replace("__DATEN__", text)
