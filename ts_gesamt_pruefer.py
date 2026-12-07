"""Protokollprüfer für den Gesamtbaustein (GESAMT.md): die Prüfer von Bahn (und damit Land) und Lager in einer Klasse.

Ohne ``lager`` im Kopf prüft er wie der Bahn-Prüfer (``ts_bahn_pruefer``), mit ``lager`` zusätzlich die Lagersätze der Landseite: ``lager_wahl`` (Abholung: ein belegter Platz des Blocks, Zahl der
Umstapelungen = Zahl der Container darüber), ``umst_a``/``umst_e`` (Umstapelziel = nächster freier Stapel, Dauer nach den Kranformeln, nur der oberste Container wird bewegt), ``lager_platz``
(Anlieferung: Stapel mit freiem Platz, Lage = Höhe + 1, bei flachem Einlagern ein niedrigster Stapel). Lkw tragen im Satz die Pseudo-Brücke ``n_bruecken``, Zubringer ``n_bruecken + 1``.
Der Stapelzustand wird aus dem Anfangsbestand im Kopf allein aus den Sätzen geführt, für Seeseite, Lkw und Zubringer gemeinsam; die gezogene Position und Lage aus ``lkw_an`` / ``zub_an`` wird mit der gewählten
überschrieben. Die Dauern von Teil 1 (Abholung: Anfahrt, Umstapelungen, Greifen, Fahrt zur Zone) und von Teil 2 (Anlieferung: Fahrt vom Platz, Absetzen) rechnet er mit eigenen Formeln aus ``tk_pruefer`` nach.
Die Wahl des Containers (gleichverteilt) und des Einlagerplatzes (zufällig) prüft er nicht, nur ihre Zulässigkeit.
"""
import ts_sim  # noqa: E402,F401  (zuerst: setzt den Suchpfad der tk_-Module)
import ts_bahn_pruefer as bp  # noqa: E402
import ts_lager_pruefer as lgp  # noqa: E402

import tk_pruefer as tpr  # noqa: E402

N_BAY, N_REIHE, N_STAPEL = lgp.N_BAY, lgp.N_REIHE, lgp.N_STAPEL
kf, _idx = lgp.kf, lgp._idx

regelzaehler = bp.regelzaehler


class _GesamtPruefung(bp._BahnPruefung, lgp._LagerPruefung):
    def __init__(self, kopf, fordere):
        super().__init__(kopf, fordere)

    # ---- Aufträge der Landseite: Beginn merkt den Zeitpunkt für die Restdauer von Teil 1
    def _markiere(self, j, b, k):
        self.kran[j].update(b=b, k=k, ab=self.t, an=False)

    def _land_a(self, j, n, bay, reihe):
        super()._land_a(j, n, bay, reihe)
        self._markiere(j, self.nb, n)

    def _bahn_a(self, j, m, bay, reihe):
        super()._bahn_a(j, m, bay, reihe)
        self._markiere(j, self.nb + 1, m)

    def _auftrag(self, b, k):
        return self.lkw.get(k) if b == self.nb else self.zub.get(k)

    def _auf_von(self, j, b, k):
        auf = self.kran[j]
        if auf is None or (auf.get("b"), auf.get("k")) != (b, k) or ("land" if b == self.nb else "bahn") not in auf:
            return None
        return auf

    # ---- Lagersätze der Landseite
    def _lager_wahl(self, j, b, k, bay, reihe, lage, n_umst):
        if b < self.nb:
            return super()._lager_wahl(j, b, k, bay, reihe, lage, n_umst)
        d = self._auftrag(b, k) if b <= self.nb + 1 else None
        self.f(d is not None and d["j"] == j and d["abholung"] and self._auf_von(j, b, k) is not None, "Lagerwahl der Landseite ohne passenden Kranauftrag, Block %d" % j)
        self.f((b, k) not in self.gewaehlt, "Landauftrag %d/%d zweimal gewählt" % (b, k))
        self.f(1 <= bay <= N_BAY and 0 <= reihe <= N_REIHE - 1, "Wahl außerhalb des Blocks")
        h = self.h[j][_idx(bay, reihe)]
        self.f(1 <= lage <= h, "Wahl eines nicht belegten Platzes (Block %d, Stapelhöhe %d, Lage %d)" % (j, h, lage))
        self.f(n_umst == h - lage, "Zahl der Umstapelungen ist nicht die der Container darüber (%d statt %d)" % (n_umst, h - lage))
        self.gewaehlt[(b, k)] = (bay, reihe, lage)
        self.n_umst_soll[(b, k)] = n_umst
        self.umst_zahl[(b, k)] = 0
        d["bay"], d["reihe"], d["lage"] = bay, reihe, lage

    def _umst_a(self, j, b, k, vb, vr, nb_, nr):
        if b >= self.nb:                                   # Landseite: Anfahrt zum Stapel vor der ersten Umstapelung (ohne eigenen Satz)
            auf = self._auf_von(j, b, k)
            self.f(auf is not None and (b, k) in self.gewaehlt, "Umstapelung der Landseite ohne Auftrag oder Wahl, Block %d" % j)
            if auf is not None and (b, k) in self.gewaehlt and not auf["an"]:
                bay, reihe, _ = self.gewaehlt[(b, k)]
                soll = 0 if self.k["kranzeit_null"] else kf(self.kran_pos[j], (bay, reihe))
                self.f(self.t - auf["ab"] == soll, "Kran %d: Dauer der Anfahrt falsch (Landseite)" % j)
                auf["ab"], auf["an"] = self.t, True
                self.kran_pos[j] = (bay, reihe)
            elif auf is None:
                return
        super()._umst_a(j, b, k, vb, vr, nb_, nr)

    def _lager_platz(self, j, b, k, bay, reihe, lage):
        if b < self.nb:
            return super()._lager_platz(j, b, k, bay, reihe, lage)
        d = self._auftrag(b, k) if b <= self.nb + 1 else None
        auf = self._auf_von(j, b, k)
        self.f(d is not None and d["j"] == j and not d["abholung"] and auf is not None and auf["teil2"] is not None, "Platzwahl der Landseite ohne passenden Kranauftrag, Block %d" % j)
        self.f((b, k) not in self.gewaehlt, "Landauftrag %d/%d zweimal eingelagert" % (b, k))
        self.f(1 <= bay <= N_BAY and 0 <= reihe <= N_REIHE - 1, "Platz außerhalb des Blocks")
        h = self.h[j]
        i = _idx(bay, reihe)
        self.f(h[i] < self.nl and lage == h[i] + 1, "Einlagern auf einen vollen Stapel oder auf eine falsche Lage (Block %d, Höhe %d, Lage %d)" % (j, h[i], lage))
        if self.L["einlagern"] == "flach":
            self.f(h[i] == min(x for x in h if x < self.nl), "Einlagern nicht auf einen niedrigsten Stapel, Block %d" % j)
        self.gewaehlt[(b, k)] = (bay, reihe, lage)
        if d is not None:
            d["bay"], d["reihe"], d["lage"] = bay, reihe, lage

    # ---- Dauer von Teil 1 bei der Abholung: Anfahrt (falls noch nicht geschehen), Umstapelungen (schon verbucht), Greifen, Fahrt zur Zone
    def _teil1_abholung(self, j, b, k):
        self.f((b, k) in self.gewaehlt and self.umst_zahl[(b, k)] == self.n_umst_soll[(b, k)] and self.umst_offen[j] is None,
               "Container verlässt den Stapel vor den verlangten Umstapelungen, Block %d" % j)
        if (b, k) not in self.gewaehlt:
            return 0
        bay, reihe, lage = self.gewaehlt[(b, k)]
        self.f(self.h[j][_idx(bay, reihe)] == lage, "der gewählte Container liegt nicht oben, Block %d" % j)
        auf = self.kran[j]
        if self.k["kranzeit_null"]:
            rest = 0
        elif auf["an"]:
            rest = tpr.greifen((lage - 1) * 2.6) + kf((bay, reihe), self.zone)
        else:
            rest = kf(self.kran_pos[j], (bay, reihe)) + tpr.greifen((lage - 1) * 2.6) + kf((bay, reihe), self.zone)
        return auf["ab"] - auf["beginn"] + rest

    def _soll(self, teil, j, n):
        d = self.lkw[n]
        if teil == 1 and d["abholung"]:
            return self._teil1_abholung(j, self.nb, n)
        return super()._soll(teil, j, n)

    def _soll_zub(self, teil, j, m):
        d = self.zub[m]
        if teil == 1 and d["abholung"]:
            return self._teil1_abholung(j, self.nb + 1, m)
        return super()._soll_zub(teil, j, m)

    def _nach_t1(self, j, b, k, d):
        if d["abholung"] and (b, k) in self.gewaehlt:
            bay, reihe, _ = self.gewaehlt[(b, k)]
            self.h[j][_idx(bay, reihe)] -= 1

    def _land_t1(self, j, n):
        super()._land_t1(j, n)
        self._nach_t1(j, self.nb, n, self.lkw[n])

    def _bahn_t1(self, j, m):
        super()._bahn_t1(j, m)
        self._nach_t1(j, self.nb + 1, m, self.zub[m])

    def _vor_e(self, j, b, k, d):
        if d is not None and not d["abholung"]:
            self.f((b, k) in self.gewaehlt, "Anlieferung der Landseite endet ohne Platzwahl, Block %d" % j)

    def _nach_e(self, j, b, k, d):
        if d is not None and not d["abholung"] and (b, k) in self.gewaehlt:
            bay, reihe, _ = self.gewaehlt[(b, k)]
            self.h[j][_idx(bay, reihe)] += 1

    def _land_e(self, j, n):
        self._vor_e(j, self.nb, n, self.lkw.get(n))
        super()._land_e(j, n)
        self._nach_e(j, self.nb, n, self.lkw.get(n))

    def _bahn_e(self, j, m):
        self._vor_e(j, self.nb + 1, m, self.zub.get(m))
        super()._bahn_e(j, m)
        self._nach_e(j, self.nb + 1, m, self.zub.get(m))

    def _ende(self):
        super()._ende()
        self.f(all((self.nb, n) in self.gewaehlt for n in self.lkw), "nicht jeder Lkw hat im Lager gewählt")
        self.f(all((self.nb + 1, m) in self.gewaehlt for m in self.zub), "nicht jeder Zubringer hat im Lager gewählt")


def _lauf(kopf, saetze, vollstaendig, hoechstens):
    funde = []

    def fordere(bedingung, text):
        if not bedingung:
            funde.append(text)
            if len(funde) >= hoechstens:
                raise tpr._Abbruch()

    p = None
    try:
        p = _GesamtPruefung(kopf, fordere)
        p.laufe(saetze, vollstaendig)
    except tpr._Abbruch:
        pass
    except Exception as e:
        funde.append("Prüfer abgebrochen: %r" % (e,))
    return funde, p


def pruefe(kopf, saetze, vollstaendig=True, hoechstens=5):
    """Liste der Verletzungen (leer = in Ordnung)."""
    if "lager" not in kopf:
        return bp.pruefe(kopf, saetze, vollstaendig, hoechstens)
    return _lauf(kopf, saetze, vollstaendig, hoechstens)[0]


def endzustand(kopf, saetze):
    """Die Stapelhöhen am Ende, allein aus Anfangsbestand und Sätzen (je Block 400 Höhen)."""
    funde, p = _lauf(kopf, saetze, True, 5)
    assert not funde, funde
    return p.h
