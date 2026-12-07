"""Läufe auswerten: Einzellauf, Kennzahlen, vorgerechnete Werte und Zahlenformate (die Urteile stehen in `ges_urteile`).

Alles ohne Streamlit, damit App, Vorrechnen und Tests dieselben Funktionen benutzen.
Der Ablauf selbst ist der Baustein Gesamt (`ts_gesamt`) auf den Bausteinen Bahn, Land und Lager und dem Kern der Reihe; hier steht nur, was die Seite daraus macht.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import tk_anlage as an
import tk_masse as tm
import ts_bahn_pruefer as bp
import ts_gesamt as tg
import ts_gesamt_maass as gm
import ts_gesamt_pruefer as gp
import ges_constants as C

PRECOMPUTED = Path(__file__).resolve().parent / "precomputed.json"

# Felder der vorgerechneten Werte: Name → (Quelle in `ts_gesamt_maass.kennzahlen`, Nachkommastellen beim Speichern; None = ungerundet)
FELDER = {
    "ganz": ("ganz", None),                          # Umschlag „ganz“: Container je Brücke und Stunde, bis die letzte Brücke fertig ist
    "g": ("g_ganz", 6),                              # Brückengrenze: dasselbe Maß, wenn keine Brücke je wartet
    "frist_gehalten": ("frist_gehalten", 6),         # Anteil der Züge des Laufs, die ihre Frist gehalten haben
    "zugdauer_mittel_s": ("zugdauer_mittel_s", 4),   # mittlere und größte Zugdauer des Laufs (Sekunden)
    "zugdauer_max_s": ("zugdauer_max_s", 4),
    "n_zuege": ("n_zuege", None),                    # bediente Züge und Züge, die nach dem Schiffsende entfallen
    "n_zuege_entfallen": ("n_zuege_entfallen", None),
    "n_zub": ("n_zub", None),                        # Zubringer (Container der Züge)
    "zub_fehlend": ("zub_fehlend", None),            # unbediente Zubringer
    "lkw_kran_s": ("lkw_kran_s", 4),                 # Lkw: Wartezeit vom Landplatz bis zum Kranbeginn (Sekunden)
    "lkw_platz_s": ("lkw_platz_s", 4),               # Lkw: Wartezeit vor dem Landplatz
    "lkw_verweil_s": ("lkw_verweil_s", 4),
    "zub_platz_s": ("zub_platz_s", 4),               # Zubringer: Wartezeit vor dem Landplatz, vor dem Kran
    "zub_kran_s": ("zub_kran_s", 4),
    "see_warten_s": ("see_warten_s", 4),             # Schiffsaufträge: Wartezeit bis zum Kranbeginn
    "ausl_see": ("ausl_see", 6),                     # Auslastung des Stapelkrans bis zum Schiffsende nach Klasse (Mittel der Blöcke)
    "ausl_land": ("ausl_land", 6),
    "ausl_bahn": ("ausl_bahn", 6),
    "zug_kranarbeit_min": ("zug_kranarbeit_min", 4),  # Kranarbeit eines Zuges je beteiligtem Block (Minuten)
    "umst_je_aus": ("umst_je_aus", 6),               # Umstapelungen je Auslagerung (alle Klassen) und je Klasse (S Schiff, L Lkw, B Zubringer)
    "umst_je_aus_S": ("umst_je_aus_S", 6),
    "umst_je_aus_L": ("umst_je_aus_L", 6),
    "umst_je_aus_B": ("umst_je_aus_B", 6),
    "umst_s_je_umst_S": ("umst_s_je_umst_S", 4),     # Sekunden Kranzeit je Umstapelung nach Klasse
    "umst_s_je_umst_L": ("umst_s_je_umst_L", 4),
    "umst_s_je_umst_B": ("umst_s_je_umst_B", 4),
    "phi_anfang": ("phi_anfang", 6),                 # Füllgrad des Lagers am Anfang und am Ende des Laufs
    "phi_ende": ("phi_ende", 6),
}
ZUSATZ = ("bruecke_warten",)                         # Anteil der Zeit, in der Brücken warten (Messfenster)
ALLE_FELDER = (*FELDER, *ZUSATZ, "dauer_h", "bilanz", "funde", "regel_funde", "status")
STATUS_OK, STATUS_VERKLEMMT, STATUS_FEHLER = 0, 1, 2
UNGERUNDET = ("ganz", "dauer_h", "n_zuege", "n_zuege_entfallen", "n_zub", "zub_fehlend", "bilanz")


def anlage(bauart: str, fahrzeuge: int, betrieb: str) -> an.Anlage:
    """`fahrzeuge` zählt je Brücke; die Anlage bekommt die Summe über die drei Brücken als gemeinsamen Pool (alle übrigen Werte sind die Standardwerte des Kerns)."""
    return an.Anlage(variante=bauart, betrieb=betrieb, n_fahrzeuge=C.N_BRUECKEN * fahrzeuge)


def land(betrieb: str, lkw: bool = True) -> tg.Land:
    """Die Landseite: Lkw bei Last* (Laden 4, Löschen 2 je Stunde und Block) oder keine Lkw; die Landregel ist fest „älteste zuerst“."""
    return tg.Land(last=C.LASTSTERN[betrieb] if lkw else 0.0)


def bahn(regel: str) -> tg.Bahn:
    """Der Zug der Demo; `regel` KEIN_ZUG: kein Zug."""
    if regel == C.KEIN_ZUG:
        return tg.Bahn()
    return tg.Bahn(zuege=C.ZUEGE, container=C.ZUG_CONTAINER, bloecke_je_zug=C.ZUG_BLOECKE, abholung=C.ZUG_ABHOLUNG, fahrt_min=C.FAHRT_MIN, spiel_s=C.SPIEL_S,
                   frist_h=float(C.FRIST_H), reserve_min=C.RESERVE_MIN, regel=regel)


def lager(betrieb: str, mit: bool = True):
    """Das Lager: Anfangsfüllgrad fest (0,5 beim Laden, 0,3 beim Löschen), Anfangsbestand und Einlagerung zufällig, Ziel der Umstapelung der nächste freie Stapel, bis 4 Lagen."""
    return tg.Lager(phi0=C.PHI0[betrieb]) if mit else None


# ------------------------------------------------------------------ Kennzahlen eines Laufs

def felder_aus(z: dict, erg) -> dict:
    """Die Felder eines beendeten Laufs aus den Kennzahlen des Bausteins (`ts_gesamt_maass.kennzahlen`)."""
    aus = {name: z.get(quelle) for name, (quelle, _) in FELDER.items()}
    aus.update(dauer_h=erg.ende / 3_600_000, status=STATUS_OK)
    return aus


@dataclass
class Einzellauf:
    anlage: object
    seed: int
    verklemmt: bool
    werte: dict | None              # ALLE_FELDER (Funde stehen in `funde`); bei einem verklemmten Lauf None
    kopf: dict
    saetze: list
    stand_ms: int = 0               # Zeitpunkt des letzten Ereignisses
    funde: int = 0
    regel_funde: int = 0
    zuege: list | None = None       # je Zug (Ankunft in Stunden, Zugdauer in Minuten, Frist gehalten) für die Seite
    szene: object = None


def einzellauf(a: an.Anlage, land_: tg.Land, bahn_: tg.Bahn, lager_, seed: int, pruefen: bool = False) -> Einzellauf:
    """Ein Lauf mit Protokoll. `pruefen`: den Protokollprüfer und den Regelzähler darüberlaufen lassen (zählt die Funde) und die Höhen aus dem Protokoll mit dem Zustand des Terminals vergleichen."""
    erg, t = tg.laufe(a, seed, land_, bahn_, lager_, protokoll=True)
    funde, ok_hoehen = 0, True
    if pruefen:
        if lager_ is not None:
            f, p = gp._lauf(erg.kopf, erg.saetze, True, 5)
            funde = len(f)
            ok_hoehen = bool(p is not None and not erg.verklemmt and p.h == t.hoehe)
        else:
            funde = len(bp.pruefe(erg.kopf, erg.saetze))
    regel_funde = len(bp.regelzaehler(erg.kopf, erg.saetze)[1]) if pruefen else 0
    if erg.verklemmt:
        return Einzellauf(a, seed, True, None, erg.kopf, erg.saetze, erg.ende, funde=funde, regel_funde=regel_funde)
    z = gm.kennzahlen(t, erg)
    werte = felder_aus(z, erg)
    werte["funde"], werte["regel_funde"] = funde, regel_funde
    werte["bruecke_warten"] = tm.brueckenwartezeit(erg.kopf, erg.saetze)
    frei = all(p.frei == p.anzahl and not p.schlange.wartende for p in t.landplaetze)
    werte["bilanz"] = int(bool(ok_hoehen and frei))
    zuege = []
    for zn in sorted(t.zug):
        ank, ms = t.zug[zn]
        letzte = [t.zub[m][7] for m in ms]
        if any(x is None for x in letzte):
            continue
        dauer = max(letzte) - ank
        zuege.append((ank / 3_600_000, dauer / 60_000, dauer <= bahn_.frist_ms))
    return Einzellauf(a, seed, False, werte, erg.kopf, erg.saetze, erg.ende, funde=funde, regel_funde=regel_funde, zuege=zuege)


def lauf(betrieb: str, bauart: str, fahrzeuge: int, lager_: str, lkw: str, regel: str, seed: int, pruefen: bool = False) -> Einzellauf:
    """Ein Lauf einer Einstellung der Seite."""
    return einzellauf(anlage(bauart, fahrzeuge, betrieb), land(betrieb, lkw == "last"), bahn(regel), lager(betrieb, lager_ == "mit"), seed, pruefen)


# ------------------------------------------------------------------ die Zellen der vorgerechneten Werte (Namen wie in den Rohdaten der Bestätigung)

def konfig(betrieb: str, name: str):
    """(Landseite, Zug, Lager) eines Falls der Zellen: R0, Lo, L, Z, G1, G2, G3, G2o."""
    lkw, regel, mit = C.FAELLE[name]
    return land(betrieb, lkw == "last"), bahn(regel), lager(betrieb, mit == "mit")


def fall(lager_: str, lkw: str, regel: str) -> str | None:
    """Name des gemessenen Falls für eine Einstellung der Seite; None, wenn sie nicht vorgerechnet ist."""
    for name, einstellung in C.FAELLE.items():
        if einstellung == (lkw, regel, lager_):
            return name
    return None


def schluessel_fall(betrieb: str, bauart: str, fahrzeuge: int, name: str) -> str:
    return "%s|%s|%d|%s" % (betrieb, bauart, fahrzeuge, name)


def lade_precomputed(pfad: Path = PRECOMPUTED) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def zelle(daten: dict, betrieb: str, bauart: str, fahrzeuge: int, name: str, feld: str = "ganz") -> list:
    return daten["zellen"][schluessel_fall(betrieb, bauart, fahrzeuge, name)][feld]


def beendet(w: list) -> list:
    return [x for x in w if x is not None]


def mittel(w) -> float:
    return sum(w) / len(w)


def standardfehler(w) -> float:
    m = mittel(w)
    return math.sqrt(sum((x - m) ** 2 for x in w) / (len(w) - 1)) / math.sqrt(len(w))


@dataclass(frozen=True)
class Differenz:
    """Gepaarte Differenz a − b über die Zufalls-Seeds."""
    mittel: float
    se: float
    prozent: float          # mittel in Prozent des Mittels von b
    n: int


def differenz(a: list, b: list) -> Differenz:
    paare = [(x, y) for x, y in zip(a, b, strict=True) if x is not None and y is not None]
    d = [x - y for x, y in paare]
    return Differenz(mittel(d), standardfehler(d), 100 * mittel(d) / mittel([y for _, y in paare]), len(d))


# ------------------------------------------------------------------ Darstellung von Zahlen

def komma(x: float, stellen: int = 1) -> str:
    """Dezimalkomma; Negatives mit echtem Minus, was gerundet null ist, ohne Vorzeichen."""
    text = ("%.*f" % (stellen, x)).replace(".", ",")
    if text.startswith("-"):
        return text[1:] if float(text.replace(",", ".")) == 0 else "−" + text[1:]
    return text


def vorzeichen(x: float, stellen: int = 1) -> str:
    """Mit Vorzeichen und echtem Minus; was gerundet null ist, als ±0."""
    text = komma(abs(x), stellen)
    if float(text.replace(",", ".")) == 0:
        return "±" + text
    return ("+" if x > 0 else "−") + text


def tausend(x: float, stellen: int = 0) -> str:
    """Zahl mit Leerzeichen als Tausendertrenner (wie im Rest der Reihe: „7 020“) und Komma."""
    ganz, _, rest = komma(abs(x), stellen).partition(",")
    teile = []
    while len(ganz) > 3:
        teile.insert(0, ganz[-3:])
        ganz = ganz[:-3]
    teile.insert(0, ganz)
    return ("−" if x < 0 else "") + " ".join(teile) + ("," + rest if rest else "")
