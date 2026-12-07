"""Konstanten: Reglerwerte, feste Anlage, Raster der vorgerechneten Werte, Messung, Schwellen und Presets."""

import tk_anlage as an

# Feste Anlage (nur für sie gilt die Messung)
N_BRUECKEN, N_BLOECKE, N_CONTAINER = 3, 6, 500
PLAETZE, FENSTER = 4, 4                                # Landplätze je Block (geteilt mit den Lkw und dem Zug), Auftragsfenster (fest)
STAPEL_JE_BLOCK, N_LAGE = 400, 4                       # 40 Bays × 10 Reihen, bis 4 Lagen

LADEN, LOESCHEN = an.LADEN, an.LOESCHEN
BETRIEBE = (LADEN, LOESCHEN)
BETRIEB_NAME = {LADEN: "Laden", LOESCHEN: "Löschen"}
LASTSTERN = {LADEN: 4.0, LOESCHEN: 2.0}                # Lkw je Stunde und Block bei „Last*“ (wie in Stück 5)
PHI0 = {LADEN: 0.5, LOESCHEN: 0.3}                     # Anfangsfüllgrad des Lagers (fest, wie in Stück 6)

BAUARTEN = (an.RAHMEN, an.ATT, an.STRADDLE)
BAUART_NAME = {an.RAHMEN: "ATT mit Übergaberahmen", an.ATT: "ATT ohne Rahmen", an.STRADDLE: "Straddle Carrier"}
BAUART_KURZ = {an.RAHMEN: "Rahmen", an.ATT: "ATT", an.STRADDLE: "Straddle"}
FLOTTEN = (3, 6)                                       # Fahrzeuge je Brücke (nur die gemessenen)
EINST = [(bt, fz) for bt in BAUARTEN for fz in FLOTTEN]    # die sechs Einstellungen der Anlage je Betrieb

# Der Zug (alles Annahmen ohne Beleg, siehe README; Werte wie in Stück 7a)
ZUEGE = (2.0, 6.0, 10.0)                               # Ankunft der Züge in Stunden ab Laufbeginn
ZUG_CONTAINER, ZUG_BLOECKE = 54, 2                     # Container und benachbarte Blöcke je Zug
ZUG_ABHOLUNG = 0.5                                     # Anteil Abholungen
FAHRT_MIN = 4                                          # Fahrt Bahnhof–Block in Minuten
SPIEL_S = 120                                          # Spiel des Bahnkrans je Container in Sekunden (der Takt der Zubringer), fest
FRIST_H = 3                                            # Frist des Zuges in Stunden, fest
RESERVE_MIN = 90                                       # Reserve von B3 in Minuten


def untergrenze_min(spiel_s: float = SPIEL_S) -> float:
    """Kleinste Zugdauer in Minuten: Der letzte der 54 Zubringer kommt erst nach Fahrt + 53 · Spiel an."""
    return FAHRT_MIN + (ZUG_CONTAINER - 1) * spiel_s / 60.0


# Bahnregel
KEIN_ZUG = "kein"
REGELN = ("B1", "B2", "B3")
REGEL_NAME = {KEIN_ZUG: "kein Zug", "B1": "B1: See vor Bahn", "B2": "B2: Bahn vor allem", "B3": "B3: Bahn vor, wenn dringend"}
REGEL_KURZ = {KEIN_ZUG: "kein Zug", "B1": "B1", "B2": "B2", "B3": "B3"}
REGEL_STANDARD = "B2"
LAGER = ("ohne", "mit")
LAGER_NAME = {"ohne": "ohne Lager", "mit": "mit Lager"}
LKW = ("last", "keine")                                # Lkw bei Last* oder keine Lkw
LKW_NAME = {"last": "Lkw bei Last*", "keine": "keine Lkw"}

# Die acht gemessenen Fälle einer Einstellung: Name → (Lkw, Bahnregel oder KEIN_ZUG, Lager)
FAELLE = {"R0": ("last", KEIN_ZUG, "ohne"), "Lo": ("keine", KEIN_ZUG, "mit"), "L": ("last", KEIN_ZUG, "mit"), "Z": ("last", "B2", "ohne"),
          "G1": ("last", "B1", "mit"), "G2": ("last", "B2", "mit"), "G3": ("last", "B3", "mit"), "G2o": ("keine", "B2", "mit")}
FALL_NAME = {"R0": "nur Lkw, Bezug", "Lo": "nur Lager, ohne Lkw", "L": "Lager mit Lkw", "Z": "Zug mit Lkw, ohne Lager", "G1": "alles, B1 (See vor Bahn)",
             "G2": "alles, B2 (Bahn vor allem)", "G3": "alles, B3 (Bahn vor, wenn dringend)", "G2o": "Lager und Zug (B2), ohne Lkw"}
BEZUG = "R0"                                           # der Bezug des Verlusts: Lkw bei Last*, kein Lager, kein Zug
VERGLEICHE = ("keiner", *FAELLE)                       # B: kein Vergleich oder einer der acht gemessenen Fälle
VERGLEICH_NAME = {"keiner": "kein Vergleich", **{f: "%s: %s" % (f, n) for f, n in FALL_NAME.items()}}

# Messung
MESS_SEEDS = tuple(range(11000, 11050))
SEED_MAX, DEFAULT_SEED = 999999, 201
LAUFLAENGE_H = 100                                     # Schranke der Lauflänge (G4)
SOLL_LAEUFE = 4800                                     # 12 Einstellungen × 8 Fälle × 50 Zufalls-Seeds
SZENE_AB_H = 2.25                                      # die Draufsicht beginnt zu diesem Zeitpunkt (der erste Zug kommt nach 2 Stunden)
SZENE_DAUER_S = 600                                    # und zeigt diese Zeitspanne

# Schwellen der Vormessung (G1 bis G5), unverändert in der Bestätigung
DEUTLICH_PP, DEUTLICH_SE = 1.0, 2.0                    # „deutlich“ beim Umschlag in Prozentpunkten (G1)
DEUTLICH_WARTEN_PROZENT = 10.0                         # „deutlich“ bei Wartezeiten (G2)
MEHRHEIT_G1 = 4                                        # G1: in mindestens 4 von 6 Einstellungen je Betrieb
MEHRHEIT_G2, MEHRHEIT_G5 = 5, 5                        # G2 und G5: in mindestens 5 von 6
HALTEN = 0.9                                           # G3: gehaltene Fristen mindestens 90 %
KLAR_SE = 3                                            # ab so vielen Standardfehlern gilt ein Unterschied unterhalb der Schwelle „deutlich“ als klein, aber klar von null verschieden
DEUTLICH_PROZENT = 2.0                                 # „deutlich“ beim Vergleich A gegen B auf der Seite (Prozent des Umschlags von B und 2 Standardfehler)

# Presets: Werte wie die Regler; fehlende Regler bedeuten Standard (die Hilfetexte nennen keine Zahlen)
PRESETS = {
    "Nur Lager": {"lager": "mit", "lkw": "keine", "regel": KEIN_ZUG, "vergleich": "R0"},
    "Lager und Lkw": {"lager": "mit", "lkw": "last", "regel": KEIN_ZUG, "vergleich": "R0"},
    "Zug mit und ohne Lager": {"lager": "mit", "lkw": "last", "regel": "B2", "vergleich": "Z"},
    "Alles zusammen, Vorrang für den Zug": {"lager": "mit", "lkw": "last", "regel": "B2", "vergleich": "R0"},
}
PRESET_HELP = {
    "Nur Lager": "Laden mit ATT und Übergaberahmen, 6 Fahrzeuge je Brücke: A hat das Lager, aber keine Lkw und keinen Zug, B ist der Bezug (nur Lkw). Der Lauf „nur Lager“ ist kein reiner Lagerverlust: Der Bezug hat Lkw, A hat keine.",
    "Lager und Lkw": "A hat das Lager und die Lkw (kein Zug), B ist der Bezug (nur Lkw, kein Lager): Die Lkw nehmen ihre Container aus dem wirklichen Stapelzustand und stapeln dafür um.",
    "Zug mit und ohne Lager": "A hat Lager, Lkw und den Zug mit Vorrang (B2), B hat denselben Zug ohne Lager: Wie groß ist der Unterschied im Umschlag mit und ohne Lager, wenn auch der Zug am Kran steht?",
    "Alles zusammen, Vorrang für den Zug": "A hat Lager, Lkw und den Zug mit Vorrang (B2), B ist der Bezug (nur Lkw): der gemeinsame Verlust aller drei zusammen, der nicht die Summe der Einzelverluste ist.",
}

# Nebenmessungen vor dem Bau (stueck8/pruefen_ausgabe.txt, stueck8/verklemmung_gesamt_ausgabe.txt, ERGEBNIS-VORMESSUNG; nicht in precomputed.json und nicht im Test)
NEBEN_KENNZ = "nicht in precomputed.json und nicht im Test"
NEBEN_ABSCHALTUNG = 1_500                              # Konfigurationen je Abschaltung (ohne Lager, ohne Zug und Lkw, ohne alles): keine abweichend
NEBEN_FENSTER_LAEUFE = 2_592                           # Läufe mit Lager und Zug und Fenster W = 4 der Suche nach Verklemmung: keiner verklemmt
NEBEN_OHNE_FENSTER = (691, 2_592)                      # ohne Fenster: Läufe, die mit „die vorab gezogenen Ankünfte reichen nicht“ endeten, von allen (keiner verklemmt)
NEBEN_OHNE_FENSTER_KERN = (52, 216)                    # derselbe Fehler ohne Fenster in Läufen ohne Lager und Zug (nur beim Laden): Läufe mit Fehler, von allen (stueck8/verklemmung_gesamt_ausgabe.txt)
NEBEN_ZWEIT = (6_012, 207)                             # Zufallsprüfung der Zweitumsetzung mit beliebigen Parametern (stueck8/ERGEBNIS-S1.md): Läufe, davon verklemmt (in beiden Umsetzungen gleich)
NEBEN_VOR_FRIST = (1, 1_080, 3.13)                     # Vormessung (Zufalls-Seeds 10000 bis 10029, B2 mit Lager): Züge, die die Frist nicht hielten, von allen; längste Dauer in Stunden (ERGEBNIS-VORMESSUNG, roh.json)
NEBEN_PRUEFLAEUFE = 96                                # Läufe des Protokollprüfers mit Mutationsprobe vor der Messung (Seed 10000): keine Funde
