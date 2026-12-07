"""Messgrößen eines Laufs mit Lager, Land und Bahn (GESAMT.md, Abschnitt 8), aus den Aufzeichnungen des Terminals (``kranlog``, ``lagerlog``, ``lkw``, ``zub``, ``zug``, ``verlauf``, ``zaehl``).

Ohne Lager sind es genau die Kennzahlen von ``ts_bahn_maass`` (Umschlag „ganz“ in Container je Brückenstunde, Kranauslastung je Klasse, Wartezeiten, Zugdauer und Frist, „wer wartet auf wen“).
Mit Lager kommt hinzu: die Umstapelungen je Klasse (S Schiff, L Lkw, B Zubringer), die Zeit je Umstapelung, der Füllgrad, die Zähler der Bilanz. Die Zerlegung der Wartezeit („hält mit Container“)
der Seeseite rechnet dann mit der wirklich gewählten Quelle statt der gezogenen. Zeiten in Sekunden, wenn nicht anders gesagt. Ein Lauf ist ein dict (JSON-fähig).
"""

from bisect import bisect_right

import ts_sim  # noqa: E402,F401  (zuerst: Suchpfad der tk_-Module)
import ts_bahn_maass as bm  # noqa: E402
import ts_lager as vl  # noqa: E402

import tk_anlage as an  # noqa: E402
import tk_masse as tm  # noqa: E402

ZONE = (0, 0)
KLASSEN = ("S", "L", "B")


def _segmente(t, j):
    """Wie ``ts_bahn_maass.segmente``, aber mit der wirklich gewählten Quelle (aus ``lagerlog``) und den wirklichen Umstapelzeiten."""
    a = t.a
    if t.lager is None:
        return bm_segmente(t, j)
    gewaehlt = {(x[3], x[4]): x for x in t.lagerlog[j] if x[2] == "S"}
    erg = []
    for beginn, ende, art, bereit, b, k, stand in t.kranlog[j]:
        if art in ("L", "B"):
            erg.append((beginn, ende, art))
            continue
        if a.laden and a.block_wie_att and a.reservierung and not a.kranzeit_null:
            x = gewaehlt[(b, k)]
            bay, reihe, lage = x[8]
            umst = 0 if t.lager.kostenlos else x[6]
            teil1 = an.kran_fahrt(stand, (bay, reihe)) + umst + an.greifzeit(an.stapelhoehe(lage)) + an.kran_fahrt((bay, reihe), ZONE)
            arbeit = teil1 + a.positionieren_ms + an.greifzeit(an.HOEHE_ATT)
            halt = ende - beginn - arbeit
            if halt < 0:
                raise AssertionError("Auftrag kürzer als seine Arbeit")
            if halt:
                erg.append((beginn, beginn + teil1, "S"))
                erg.append((beginn + teil1, beginn + teil1 + halt, "H"))
                erg.append((beginn + teil1 + halt, ende, "S"))
                continue
        erg.append((beginn, ende, "S"))
    return erg


bm_segmente = bm.segmente


def _phi_bei(verlauf, zeiten, t, plaetze):
    return verlauf[max(0, bisect_right(zeiten, t) - 1)][1] / plaetze


def kennzahlen(t, erg):
    a = t.a
    bm.segmente = _segmente
    try:
        z = bm.kennzahlen(t, erg)
    finally:
        bm.segmente = bm_segmente
    if erg.verklemmt or t.lager is None:
        return z
    L = t.lager
    plaetze = a.n_bloecke * vl.N_STAPEL * L.n_lage
    je = tm.zeiten_je_bruecke(erg.fertig, a.n_bruecken)
    fenster = [f for f in (tm.fenster(zeiten, tm.VORLAUF, a.n_container - tm.NACHLAUF) for zeiten in je) if f is not None]
    zeiten_v = [x[0] for x in t.verlauf]
    z["phi_anfang"] = t.verlauf[0][1] / plaetze
    if fenster:                                                  # bei weniger als 200 Containern je Brücke gibt es kein Messfenster
        von = sum(f[0] for f in fenster) / len(fenster)
        bis = sum(f[1] for f in fenster) / len(fenster)
        z["phi_fenster_von"] = _phi_bei(t.verlauf, zeiten_v, von, plaetze)
        z["phi_fenster_mitte"] = _phi_bei(t.verlauf, zeiten_v, (von + bis) / 2, plaetze)
        z["phi_fenster_bis"] = _phi_bei(t.verlauf, zeiten_v, bis, plaetze)
    else:
        z["phi_fenster_von"] = z["phi_fenster_mitte"] = z["phi_fenster_bis"] = None
    z["phi_ende"] = t.n_belegt / plaetze
    z["erw_umst_anfang"] = vl.erwartete_umstapelungen(t.anfang)
    z["erw_umst_ende"] = vl.erwartete_umstapelungen(t.hoehe)
    z["zaehl"] = dict(t.zaehl)
    # Umstapelungen je Klasse (nur Abholungen und Schiffsaufträge beim Laden haben welche)
    log = [x for j in range(a.n_bloecke) for x in t.lagerlog[j]]
    for kl in KLASSEN:
        xs = [x for x in log if x[2] == kl]
        aus = [x for x in xs if x[8] is not None]              # Auslagerungen
        n_um = sum(x[5] for x in aus)
        z["umst_n_" + kl] = n_um
        z["aus_n_" + kl] = len(aus)
        z["ein_n_" + kl] = len(xs) - len(aus)
        z["umst_je_aus_" + kl] = n_um / len(aus) if aus else None
        z["umst_s_" + kl] = sum(x[6] for x in aus) / 1000.0
        z["umst_s_je_umst_" + kl] = sum(x[6] for x in aus) / n_um / 1000.0 if n_um else None
        z["kran_s_je_" + kl] = sum(x[1] - x[0] for x in xs) / len(xs) / 1000.0 if xs else None
    allen = sum(z["umst_n_" + kl] for kl in KLASSEN)
    z["umst_gesamt"] = allen
    auf_alle = [x for x in log if x[8] is not None]
    z["umst_je_aus"] = allen / len(auf_alle) if auf_alle else None
    echt = 0 if L.kostenlos else sum(x[6] for x in log)
    kran_gesamt = sum(x[1] - x[0] for x in log)
    z["umst_anteil_kranzeit"] = echt / kran_gesamt if kran_gesamt else None
    z["hoehe_ende"] = [list(b) for b in t.hoehe]
    return z
