"""Messgrößen eines Laufs mit Lager (LAGER.md), aus den Aufzeichnungen des Terminals (``kranlog``, ``verlauf``, ``hoehe``).

Zeiten in Sekunden, wenn nicht anders gesagt. Ein Lauf ist ein dict (JSON-fähig). Das Messfenster einer Brücke sind wie im Kern die Container 100 … 399.
"""

from bisect import bisect_right

import ts_lager as vl  # noqa: F401  (zuerst: setzt den Suchpfad der tk_-Module)

import tk_masse as tm


def _phi_bei(verlauf, zeiten, t, plaetze):
    return verlauf[max(0, bisect_right(zeiten, t) - 1)][1] / plaetze


def kennzahlen(t, erg):
    a = t.a
    if erg.verklemmt:
        return {"verklemmt": True, "grund": erg.grund, "fertig": len(erg.fertig)}
    je = tm.zeiten_je_bruecke(erg.fertig, a.n_bruecken)
    schluss = max(z[-1] for z in je)
    ideal = tm.ideale_zeiten(a, t.d)
    z = {"verklemmt": False, "ganz": a.n_container / (schluss / tm.STUNDE_MS),
         "g_ganz": a.n_container / (max(x[-1] for x in ideal) / tm.STUNDE_MS), "schluss_s": schluss / 1000.0, "ende_s": erg.ende / 1000.0}
    u = tm.umschlag(erg)
    z["umschlag_fenster"] = u
    if t.lager is None:
        return z

    L = t.lager
    plaetze = a.n_bloecke * vl.N_STAPEL * L.n_lage
    log = [x for j in range(a.n_bloecke) for x in t.kranlog[j]]
    z["n_auftraege"] = len(log)
    z["n_bloecke_belegt_anfang"] = sum(sum(b) for b in t.anfang)
    # Füllgrad im Messfenster (Mittel über die Brücken: Beginn, Mitte, Ende)
    fenster = [tm.fenster(zeiten, tm.VORLAUF, a.n_container - tm.NACHLAUF) for zeiten in je]
    zeiten_v = [x[0] for x in t.verlauf]
    von = sum(f[0] for f in fenster) / len(fenster)
    bis = sum(f[1] for f in fenster) / len(fenster)
    z["phi_anfang"] = t.verlauf[0][1] / plaetze
    z["phi_fenster_von"] = _phi_bei(t.verlauf, zeiten_v, von, plaetze)
    z["phi_fenster_mitte"] = _phi_bei(t.verlauf, zeiten_v, (von + bis) / 2, plaetze)
    z["phi_fenster_bis"] = _phi_bei(t.verlauf, zeiten_v, bis, plaetze)
    z["phi_ende"] = t.n_belegt / plaetze
    z["erw_umst_anfang"] = vl.erwartete_umstapelungen(t.anfang)
    z["erw_umst_ende"] = vl.erwartete_umstapelungen(t.hoehe)
    z["hoehe_ende"] = [list(b) for b in t.hoehe]
    # Kranauslastung bis zum Ende des Schiffslaufs
    aus = []
    for j in range(a.n_bloecke):
        aus.append(sum(max(0, min(e, schluss) - b) for b, e, *_ in t.kranlog[j] if b < schluss) / schluss)
    z["ausl_kran"] = sum(aus) / a.n_bloecke
    z["ausl_kran_max"] = max(aus)

    if a.laden:
        n_umst = [x[5] for x in log]
        dauer = [(x[1] - x[0]) / 1000.0 for x in log]
        umst = [x[6] / 1000.0 for x in log]                       # Dauer der Umstapelungen nach den Kernformeln
        echt = [0.0 if L.kostenlos else u_ for u_ in umst]        # Zeit, die der Kran dafür wirklich braucht
        z["umst_je_auftrag"] = sum(n_umst) / len(log)
        z["umst_anteil_ohne"] = sum(1 for x in n_umst if x == 0) / len(log)
        z["umst_max"] = max(n_umst)
        z["umst_gesamt"] = sum(n_umst)
        z["kran_auftrag_s"] = sum(dauer) / len(log)
        z["umst_s_je_auftrag"] = sum(echt) / len(log)
        z["umst_nominal_s_je_auftrag"] = sum(umst) / len(log)
        z["umst_s_je_umstapelung"] = sum(umst) / sum(n_umst) if sum(n_umst) else None
        z["umst_anteil_kranzeit"] = sum(echt) / sum(dauer)
        z["n_aus"] = sum(t.n_aus)
    else:
        z["teil2_s"] = sum(x[7] for x in log) / len(log) / 1000.0
        z["kran_auftrag_s"] = sum((x[1] - x[0]) / 1000.0 for x in log) / len(log)
        z["n_ein"] = sum(t.n_ein)
    return z
