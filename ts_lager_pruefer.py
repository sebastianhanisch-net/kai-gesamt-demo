"""Protokollprüfer des Kerns, um die Lagersätze erweitert (LAGER.md). Rechnet die Dauern der Umstapelungen und der Lagerwahl mit eigenen Formeln aus tk_pruefer nach
und führt den Stapelzustand aus dem Anfangsbestand im Kopf allein aus den Sätzen mit (Höhen 0 bis n_lage, nur der oberste Container wird bewegt, Umstapelziel = nächster freier Stapel).

Ohne ``lager`` im Kopf prüft er wie der Prüfer des Kerns. Die Wahl des Containers (gleichverteilt) und des Einlagerplatzes (zufällig) prüft er nicht, nur ihre Zulässigkeit.
"""
from functools import lru_cache

import ts_sim  # noqa: E402,F401  (zuerst: setzt den Suchpfad der tk_-Module)

import tk_pruefer as tpr  # noqa: E402

N_BAY, N_REIHE = 40, 10
N_STAPEL = N_BAY * N_REIHE


@lru_cache(maxsize=None)
def _fahrt(dbay, dreihe):
    return tpr.kranfahrt((0, 0), (dbay, dreihe))


def kf(p, q):
    return _fahrt(abs(p[0] - q[0]), abs(p[1] - q[1]))


def _xy(i):
    return i // N_REIHE + 1, i % N_REIHE


def _idx(bay, reihe):
    return (bay - 1) * N_REIHE + reihe


class _LagerPruefung(tpr._Pruefung):
    def __init__(self, kopf, fordere):
        super().__init__(kopf, fordere)
        self.L = kopf["lager"]
        self.nl = self.L["n_lage"]
        self.h = [list(b) for b in self.L["anfang"]]
        self.f(len(self.h) == kopf["n_bloecke"] and all(len(b) == N_STAPEL and max(b, default=0) <= self.nl for b in self.h), "Anfangsbestand ungültig")
        self.gewaehlt = {}                    # (b, k) → (bay, reihe, lage)
        self.n_umst_soll = {}                 # (b, k) → Zahl der Umstapelungen laut lager_wahl
        self.umst_zahl = {}                   # (b, k) → bisher ausgeführt
        self.umst_offen = [None] * kopf["n_bloecke"]

    # ---- Soll-Dauern aus eigenen Formeln
    def _soll_teil2(self, b, k):
        if self.k["kranzeit_null"]:
            return 0
        if self.laden:
            return super()._soll_teil2(b, k)
        bay, reihe, lage = self.gewaehlt[(b, k)]
        return kf((0, 0), (bay, reihe)) + tpr.greifen((lage - 1) * 2.6)

    def _stapel(self, b, k):
        return self.gewaehlt[(b, k)][:2]

    # ---- Laden
    def _kran_a(self, j, b, k, bay, reihe):
        super()._kran_a(j, b, k, bay, reihe)
        self.kran[j]["ab"] = self.t           # Zeitpunkt, ab dem die Restdauer von Teil 1 zählt
        self.kran[j]["an"] = False

    def _lager_wahl(self, j, b, k, bay, reihe, lage, n_umst):
        auf = self.kran[j]
        self.f(self.laden and auf is not None and (auf["b"], auf["k"]) == (b, k), "Lagerwahl ohne passenden Kranauftrag, Block %d" % j)
        self.f((b, k) not in self.gewaehlt, "Container %d/%d zweimal gewählt" % (b, k))
        self.f(1 <= bay <= N_BAY and 0 <= reihe <= N_REIHE - 1, "Wahl außerhalb des Blocks")
        h = self.h[j][_idx(bay, reihe)]
        self.f(1 <= lage <= h, "Wahl eines nicht belegten Platzes (Block %d, Stapelhöhe %d, Lage %d)" % (j, h, lage))
        self.f(n_umst == h - lage, "Zahl der Umstapelungen ist nicht die der Container darüber (%d statt %d)" % (n_umst, h - lage))
        self.gewaehlt[(b, k)] = (bay, reihe, lage)
        self.n_umst_soll[(b, k)] = n_umst
        self.umst_zahl[(b, k)] = 0

    def _kran_an(self, j, b, k):
        auf = self.kran[j]
        self.f(auf is not None and (auf["b"], auf["k"]) == (b, k) and not auf["an"] and self.n_umst_soll.get((b, k), 0) > 0, "Anfahrt zum Stapel unpassend, Block %d" % j)
        bay, reihe, _ = self.gewaehlt[(b, k)]
        soll = 0 if self.k["kranzeit_null"] else kf(self.kran_pos[j], (bay, reihe))
        self.f(self.t - auf["ab"] == soll, "Kran %d: Dauer der Anfahrt falsch" % j)
        auf["ab"], auf["an"] = self.t, True
        self.kran_pos[j] = (bay, reihe)

    def _ziel_soll(self, j, i):
        h, nl = self.h[j], self.nl
        von = _xy(i)
        kandidaten = [m for m in range(N_STAPEL) if m != i and h[m] < nl]
        if self.L["ziel"] == "bay":
            gleich = [m for m in kandidaten if _xy(m)[0] == von[0]]
            if gleich:
                kandidaten = gleich
        return min(kandidaten, key=lambda m: (kf(von, _xy(m)), m)) if kandidaten else None

    def _umst_a(self, j, b, k, vb, vr, nb_, nr):
        auf = self.kran[j]
        self.f(auf is not None and (auf["b"], auf["k"]) == (b, k) and auf["an"] and self.umst_offen[j] is None, "Umstapelung ohne Auftrag oder doppelt, Block %d" % j)
        bay, reihe, _ = self.gewaehlt[(b, k)]
        self.f((vb, vr) == (bay, reihe) and self.kran_pos[j] == (bay, reihe), "Umstapelung nicht am gewählten Stapel, Block %d" % j)
        self.f(self.umst_zahl[(b, k)] < self.n_umst_soll[(b, k)], "mehr Umstapelungen als verlangt, Block %d" % j)
        i, z = _idx(vb, vr), _idx(nb_, nr)
        self.f(1 <= nb_ <= N_BAY and 0 <= nr <= N_REIHE - 1 and z != i, "Umstapelziel ungültig oder gleich der Quelle")
        self.f(self.h[j][z] < self.nl, "Umstapelziel ist voll, Block %d" % j)
        self.f(self.h[j][i] >= 1, "Umstapeln aus leerem Stapel")
        self.f(self._ziel_soll(j, i) == z, "Umstapelziel ist nicht der nächste freie Stapel, Block %d" % j)
        self.umst_offen[j] = (self.t, i, z)

    def _umst_e(self, j, b, k, vb, vr, nb_, nr):
        o = self.umst_offen[j]
        i, z = _idx(vb, vr), _idx(nb_, nr)
        self.f(o is not None and o[1:] == (i, z), "Ende der Umstapelung ohne Beginn, Block %d" % j)
        hi, hz = self.h[j][i], self.h[j][z]
        soll = 0 if self.L["kostenlos"] or self.k["kranzeit_null"] else \
            tpr.greifen((hi - 1) * 2.6) + kf((vb, vr), (nb_, nr)) + tpr.greifen(hz * 2.6) + kf((nb_, nr), (vb, vr))
        self.f(self.t - o[0] == soll, "Kran %d: Dauer einer Umstapelung falsch" % j)
        self.h[j][i] -= 1
        self.h[j][z] += 1
        self.umst_offen[j] = None
        self.umst_zahl[(b, k)] += 1
        auf = self.kran[j]
        auf["ab"] = self.t

    def _kran_zone(self, j, b, k):
        self.f(self.laden, "an der Zone absetzen nur beim Laden")
        auf = self.kran[j]
        self.f(auf is not None and (auf["b"], auf["k"]) == (b, k), "Kran %d: anderer Auftrag" % j)
        self.f((b, k) in self.gewaehlt and self.umst_zahl[(b, k)] == self.n_umst_soll[(b, k)] and self.umst_offen[j] is None,
               "Container verlässt den Stapel vor den verlangten Umstapelungen, Block %d" % j)
        bay, reihe, lage = self.gewaehlt[(b, k)]
        i = _idx(bay, reihe)
        self.f(self.h[j][i] == lage, "der gewählte Container liegt nicht oben, Block %d" % j)
        if self.k["kranzeit_null"]:
            soll = 0
        elif auf["an"]:
            soll = tpr.greifen((lage - 1) * 2.6) + kf((bay, reihe), (0, 0))
        else:
            soll = kf(self.kran_pos[j], (bay, reihe)) + tpr.greifen((lage - 1) * 2.6) + kf((bay, reihe), (0, 0))
        self.f(self.t - auf["ab"] == soll, "Kran %d: Dauer von Teil 1 falsch" % j)
        self.h[j][i] -= 1

    # ---- Löschen
    def _lager_platz(self, j, b, k, bay, reihe, lage):
        auf = self.kran[j]
        self.f(not self.laden and auf is not None and (auf["b"], auf["k"]) == (b, k) and auf["teil2"] is not None, "Platzwahl ohne passenden Kranauftrag, Block %d" % j)
        self.f((b, k) not in self.gewaehlt, "Container %d/%d zweimal eingelagert" % (b, k))
        self.f(1 <= bay <= N_BAY and 0 <= reihe <= N_REIHE - 1, "Platz außerhalb des Blocks")
        h = self.h[j]
        i = _idx(bay, reihe)
        self.f(h[i] < self.nl and lage == h[i] + 1, "Einlagern auf einen vollen Stapel oder auf eine falsche Lage (Block %d, Höhe %d, Lage %d)" % (j, h[i], lage))
        if self.L["einlagern"] == "flach":
            self.f(h[i] == min(x for x in h if x < self.nl), "Einlagern nicht auf einen niedrigsten Stapel, Block %d" % j)
        self.gewaehlt[(b, k)] = (bay, reihe, lage)

    def _kran_e(self, j, b, k):
        super()._kran_e(j, b, k)
        if not self.laden:
            bay, reihe, lage = self.gewaehlt[(b, k)]
            self.h[j][_idx(bay, reihe)] += 1

    def _ende(self):
        super()._ende()
        self.f(all(0 <= x <= self.nl for b in self.h for x in b), "Stapelhöhe außerhalb 0 … n_lage")
        self.f(all(self.umst_zahl[x] == self.n_umst_soll[x] for x in self.umst_zahl), "nicht alle verlangten Umstapelungen ausgeführt")


def _lauf(kopf, saetze, vollstaendig, hoechstens):
    funde = []

    def fordere(bedingung, text):
        if not bedingung:
            funde.append(text)
            if len(funde) >= hoechstens:
                raise tpr._Abbruch()

    p = None
    try:
        p = _LagerPruefung(kopf, fordere)
        p.laufe(saetze, vollstaendig)
    except tpr._Abbruch:
        pass
    except Exception as e:
        funde.append("Prüfer abgebrochen: %r" % (e,))
    return funde, p


def pruefe(kopf, saetze, vollstaendig=True, hoechstens=5):
    """Liste der Verletzungen (leer = in Ordnung)."""
    if "lager" not in kopf:
        return tpr.pruefe(kopf, saetze, vollstaendig, hoechstens)
    return _lauf(kopf, saetze, vollstaendig, hoechstens)[0]


def endzustand(kopf, saetze):
    """Die Stapelhöhen am Ende, allein aus Anfangsbestand und Sätzen (je Block 400 Höhen)."""
    funde, p = _lauf(kopf, saetze, True, 5)
    assert not funde, funde
    return p.h
