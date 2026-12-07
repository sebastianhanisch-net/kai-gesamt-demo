"""Alles zusammen: Lager, Lkw und Zug am selben Stapelkran - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ereignisdiskretes Modell der Seeseite eines Containerterminals (Brücken, Fahrzeuge, Stapelkräne) mit einem Lager, das die wirklichen Stapel kennt (Umstapeln), einer Landseite mit Lkw und einem Zug, die am selben
Stapelkran stehen wie das Schiff. Die Demo fragt, ob sich die Verluste von Lager und Zug addieren, ob die Lkw im Lager Zeit verlieren, ob der Zug seine Frist hält und ob die Rangfolge der Bahnregeln bleibt.
Alle Werte der Anlage, des Lagers und des Zuges sind Annahmen; das Modell ist nicht validiert. Kern: tk_*.py und ts_*.py (Kopie aus der gemeinsamen Quelle der Reihe), Seite und Auswertung: ges_*.py.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden

import ges_constants as C
import ges_evaluation as ev
import ges_szene
import ges_urteile as u
import ges_visualization as vis
from ges_layout import dunkles_design, kopf_css
from ges_pdf_export import bericht
from ges_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

komma = ev.komma
STUECK_1 = "https://sebastianhanisch-kai-entkopplung-demo.streamlit.app"
STUECK_2 = "https://sebastianhanisch-kai-zuteilung-demo.streamlit.app"
STUECK_3 = "https://sebastianhanisch-kai-vorab-demo.streamlit.app"
STUECK_4 = "https://sebastianhanisch-kai-ladefolge-demo.streamlit.app"
STUECK_5 = "https://sebastianhanisch-kai-schiff-lkw-demo.streamlit.app"
STUECK_6 = "https://sebastianhanisch-kai-lager-demo.streamlit.app"
STUECK_7 = "https://sebastianhanisch-kai-zug-demo.streamlit.app"

st.set_page_config(page_title="Alles zusammen – Sebastian Hanisch", layout="wide")


@st.cache_resource(show_spinner=False)
def _vorgerechnet():
    return ev.lade_precomputed()


@st.cache_data(show_spinner=False, max_entries=32)
def _lauf(betrieb, bauart, fahrzeuge, lager, lkw, regel, seed):
    """Ein Lauf, auf das eingedampft, was die Seite braucht (das Protokoll selbst wäre zu groß für den Zwischenspeicher)."""
    r = ev.lauf(betrieb, bauart, fahrzeuge, lager, lkw, regel, seed)
    try:
        r.szene = ges_szene.szene(r.kopf, r.saetze, von=int(C.SZENE_AB_H * 3_600_000), dauer_s=C.SZENE_DAUER_S)
    except Exception:                                   # eine Draufsicht ist nur ein Zusatz
        r.szene = None
    r.kopf, r.saetze = None, None
    return r


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in ges_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🏗️ Alles zusammen: Lager, Lkw und Zug am selben Kran")
st.markdown(
    """
Die ersten Stücke handeln von der **Seeseite**; dann kamen die **Lkw** dazu (Stück 5), das **Lager mit Gedächtnis** (Stück 6, Umstapeln) und der **Zug mit Frist** (Stück 7). Jedes allein ist untersucht. Diese Demo setzt
**alles zusammen**: Lager, Lkw und Zug stehen am selben Stapelkran wie das Schiff. Sie fragt: **Addieren sich die Verluste von Lager und Zug? Verlieren die Lkw im Lager Zeit durch das Umstapeln? Hält der Zug
seine Frist, wenn auch das Lager umstapelt? Und bleibt die Rangfolge der Bahnregeln?** Alle Werte der Anlage, des Lagers und des Zuges sind **angenommen**; das Modell ist **nicht validiert**. Achtes Stück der Reihe zum
Containerterminal, nach [Wie viele Fahrzeuge braucht eine Brücke?](%s), [Zählen oder rechnen](%s), [Vorab auslagern](%s), [Freiheit in der Ladefolge](%s), [Schiff oder Lkw](%s), [Das Gedächtnis des Lagers](%s)
und [Der Zug kommt](%s)
""" % (STUECK_1, STUECK_2, STUECK_3, STUECK_4, STUECK_5, STUECK_6, STUECK_7)
)

with st.expander("So funktioniert die Anlage", expanded=True):
    st.markdown(
        """
Die Seeseite ist die der ersten Stücke: Drei Brücken **laden** oder **löschen** je 500 Container, ein gemeinsamer Pool von Fahrzeugen fährt zwischen den Brücken und den sechs Blöcken des Lagers, jeder Block hat einen
**Stapelkran** und vier **Landplätze**, die die Lkw und der Zug **teilen**. Jeder Block ist ein Raster aus 400 Stapeln mit höchstens vier Lagen.

**Das Lager** (Stück 6) kennt den wirklichen Stapelzustand: Wer einen Container holt (das Schiff beim Laden, ein Lkw, ein Zubringer des Zuges), nimmt ihn aus dem Stapel, und liegen darüber noch Container, werden sie erst
**umgestapelt**; wer einen Container bringt (das Schiff beim Löschen, ein Lkw, ein Zubringer), legt ihn auf einen Stapel. Der Anfangsfüllgrad ist fest (Laden 0,5, Löschen 0,3). Seeseite, Lkw und Zubringer wählen **blind** unter den
belegten Plätzen des Blocks, beim Bringen gleichverteilt unter den Stapeln mit freiem Platz. **Ohne Lager** gibt es keine Umstapelungen.

**Die Lkw** (Stück 5) kommen bei **Last\\*** (Laden 4, Löschen 2 je Stunde und Block) und werden nach der festen Landregel „älteste zuerst“ bedient, oder es gibt keine Lkw. **Der Zug** (Stück 7) kommt zu den Stunden 2, 6 und 10 und bringt
**54 Container auf zwei benachbarten Blöcken**; jeder Container ist mit der Wahrscheinlichkeit 0,5 eine Abholung (vom Lager auf den Zug), sonst eine Anlieferung. Nach einer Fahrt von 4 Minuten kommt sein **Zubringer** k zur Zeit
Ankunft + Fahrt + k · **Spiel** (120 Sekunden, der Bahnkran ist ein fester Takt). Die **Frist** ist 3 Stunden; die **Zugdauer** reicht von der Ankunft des Zuges bis zur Abfahrt des letzten Zubringers vom Landplatz.

**Die Bahnregel** entscheidet, welcher Auftrag am Kran als Nächster dran ist: **B1** („See vor Bahn“) nimmt die Bahn nur, wenn kein Schiffsauftrag wählbar ist, **B2** („Bahn vor allem“) gibt der Bahn absoluten Vorrang, und
**B3** verhält sich wie B1, bis ein Zug älter ist als Frist minus Reserve (90 Minuten), und danach wie B2. Das **Auftragsfenster** (W = 4) ist fest.

**Gemessen** wird der **Umschlag je Brückenstunde** (Maß „ganz“): 500 Container geteilt durch die Stunden, bis die **letzte** Brücke fertig ist. Der **Verlust** ist der Umschlag gegen den **Bezug R0** (nur Lkw bei Last\\*, kein Lager,
kein Zug) mit demselben Zufalls-Seed, in Prozent; Differenzen von Verlusten stehen in Prozentpunkten (Pp von U₀). Wo die Seite von „kostet“ spricht, meint sie diesen Verlust bei gleichem Zufalls-Seed, keine Aussage über die Ursache. Der Zufalls-Seed legt die Dauern der Brücke, das Lager, die Lkw und die Container des Zuges fest und ist für A, B und den Bezug derselbe.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Anlage")
    betrieb = st.radio("Betrieb", C.BETRIEBE, key="betrieb", format_func=C.BETRIEB_NAME.get, help="Laden oder Löschen: Die Lkw und der Zug laden oder löschen mit dem Schiff in derselben Richtung.")
    bauart = st.radio("Bauart", C.BAUARTEN, key="bauart", format_func=C.BAUART_NAME.get)
    fahrzeuge = st.select_slider("Fahrzeuge je Brücke", C.FLOTTEN, key="fahrzeuge", help="Der Pool aller Fahrzeuge ist dreimal so groß. Nur die gemessenen Werte.")
    st.header("📦 Lager, Lkw und Zug (A)")
    lager = st.radio("Lager", C.LAGER, key="lager", format_func=C.LAGER_NAME.get,
                     help="Mit Lager: Die Stapel sind wirklich da, und wer einen Container holt, stapelt die darüber um. Anfangsfüllgrad fest (Laden 0,5, Löschen 0,3). Ohne Lager: keine Umstapelungen.")
    lkw = st.radio("Lkw", C.LKW, key="lkw", format_func=C.LKW_NAME.get, help="Lkw bei Last* (Laden 4, Löschen 2 je Stunde und Block) oder keine Lkw.")
    regel = st.radio("Bahnregel", (C.KEIN_ZUG, *C.REGELN), key="regel", format_func=C.REGEL_NAME.get,
                     help="Wer am Stapelkran Vorrang hat. B1: See vor Bahn; B2: Bahn vor allem; B3: wie B1, bis der Zug dringend wird (älter als Frist minus Reserve). „kein Zug“: der Lauf ohne Zug.")
    st.header("🔀 Vergleich")
    vergleich = st.radio("B (Vergleich)", C.VERGLEICHE, key="vergleich", format_func=C.VERGLEICH_NAME.get,
                         help="B ist einer der acht gemessenen Fälle (Lager, Lkw und Bahnregel zusammen) mit demselben Zufalls-Seed und derselben Anlage. Gleiche Einstellung wie A: nur ein Ergebnis.")
    st.caption("Fest: Brücken (3), Blöcke (6), Landplätze (4), Container (500 je Brücke), der Zug (54 Container auf 2 Blöcken, Fahrplan Stunde 2, 6 und 10, Fahrt 4 Minuten, Spiel 120 Sekunden, Frist 3 Stunden), "
               "die Landregel und das Auftragsfenster (4).")
    st.markdown("**Zufalls-Seed dieses Laufs**")
    seed = st.number_input("Zufalls-Seed", *bounds("seed"), key="seed", step=1)
    st.button("🎲 Neue Container und Dauern erzeugen", width="stretch", on_click=randomize_seed)
    st.caption("Ändert nur den einen Lauf (Draufsicht und große Zahlen). Die Mittel und Experimente beruhen auf festen Zufalls-Seeds.")

sync_query_params({"betrieb": betrieb, "bauart": bauart, "fahrzeuge": int(fahrzeuge), "lager": lager, "lkw": lkw, "regel": regel, "vergleich": vergleich, "seed": int(seed)})

daten = _vorgerechnet()
e_sel = (bauart, int(fahrzeuge))
einst_a = (lager, lkw, regel)                                     # Lager, Lkw, Bahnregel
if vergleich == "keiner":
    einst_b = None
else:
    _lkw_b, _regel_b, _lager_b = C.FAELLE[vergleich]
    einst_b = (_lager_b, _lkw_b, _regel_b)
zwei = einst_b is not None and einst_b != einst_a
gezeigt = [einst_a, einst_b] if zwei else [einst_a]
bezug = tuple(C.FAELLE[C.BEZUG][i] for i in (2, 0, 1))             # (Lager, Lkw, Regel) des Bezugs R0


def text_von(e) -> str:
    """Name der Einstellung: der gemessene Fall mit Kürzel, sonst die Teile."""
    name = ev.fall(*e)
    if name is not None:
        return "%s (%s)" % (C.FALL_NAME[name], name)
    return "%s, %s, %s" % (C.LAGER_NAME[e[0]], C.LKW_NAME[e[1]], C.REGEL_NAME[e[2]])


with st.spinner("Läufe werden gerechnet …"):
    laeufe = {e: _lauf(betrieb, bauart, int(fahrzeuge), *e, int(seed)) for e in dict.fromkeys([*gezeigt, bezug])}


def _vorgerechnete_werte(e, feld="ganz"):
    """Werte aller Zufalls-Seeds der aktuellen Einstellung, oder None, wenn sie nicht vorgerechnet ist."""
    n = ev.fall(*e)
    z = None if n is None else daten["zellen"].get(ev.schluessel_fall(betrieb, bauart, int(fahrzeuge), n))
    return None if z is None else z[feld]


def _mittel_text(e, feld, einheit="", stellen=1, faktor=1):
    w = _vorgerechnete_werte(e, feld)
    if w is None:
        return "Mittel: nicht vorgerechnet"
    w = ev.beendet(w)
    return "Mittel: –" if not w else "Mittel: %s%s" % (ev.tausend(faktor * ev.mittel(w), stellen), einheit)


def _verlust_lauf(e):
    """Verlust des einen Laufs gegen den Bezug R0 mit demselben Zufalls-Seed in Prozent; None beim Bezug selbst oder bei einem verklemmten Lauf."""
    lauf, ref = laeufe[e], laeufe[bezug]
    if e == bezug or lauf.verklemmt or ref.verklemmt:
        return None
    return 100 * (1 - lauf.werte["ganz"] / ref.werte["ganz"])


def _verlust_mittel_text(e):
    if e == bezug:
        return "Bezug R0"
    n = ev.fall(*e)
    if n is None:
        return "Mittel: nicht vorgerechnet"
    return "Mittel: %s %%" % ev.tausend(u.verlust(daten, betrieb, e_sel, n), 1)


# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🗺️ Draufsicht")
if zwei:
    if st.session_state.get("draufsicht_lauf") not in gezeigt:      # ein Wert aus einer früheren Einstellung gilt nicht mehr
        st.session_state.pop("draufsicht_lauf", None)
    welche = st.radio("Gezeigt wird", gezeigt, horizontal=True, key="draufsicht_lauf", format_func=text_von)
else:
    welche = einst_a
if laeufe[welche].szene:
    st.caption("%d Minuten, beginnend %s Stunden nach Beginn des Laufs (der erste Zug kommt nach 2 Stunden); %sderselbe Zufalls-Seed. Die Draufsicht rechnet nichts, sie spielt das Protokoll des Laufs ab. Die Zähler darin gelten nur "
               "für diesen Ausschnitt. Die Farbe der Stapel zeigt die Höhe (mit Lager); der Stapelkran ist rosa, wenn er umstapelt, türkis bei einem Lkw und gelb bei einem Zubringer des Zuges; vor dem Block werden Lkw und Zubringer des Zuges in der Schlange getrennt gezählt (im Modell ist es eine gemeinsame Schlange)."
               % (C.SZENE_DAUER_S // 60, komma(C.SZENE_AB_H, 2), "für beide Läufe derselbe Zeitpunkt, " if zwei else ""))
    st.iframe(ges_szene.seite([("%s, %d Fahrzeuge je Brücke, %s" % (text_von(welche), fahrzeuge, C.BETRIEB_NAME[betrieb]), laeufe[welche].szene)], dunkles_design()), height="content")
else:
    st.warning("Keine Draufsicht für diesen Lauf.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.caption("Große Zahl: der eine Lauf mit dem eingestellten Zufalls-Seed. Darunter: Mittel über %d vorgerechnete Läufe mit festen Zufalls-Seeds (nur für die gemessenen Einstellungen: acht Fälle aus Lager, Lkw und Bahnregel). Für jede andere Reglerstellung rechnet die Demo den einen Lauf live, **ohne Mittel aus der Vorrechnung**." % len(C.MESS_SEEDS))

a = laeufe[einst_a]
b = laeufe[einst_b] if zwei else None
spalten = st.columns(len(gezeigt))
for spalte, e in zip(spalten, gezeigt):
    lauf = laeufe[e]
    with spalte:
        st.markdown("**%s: %s**" % ("A" if e == einst_a else "B", text_von(e)))
        if lauf.verklemmt:
            st.error("Verklemmt nach %s h." % komma(lauf.stand_ms / 3_600_000))
            continue
        v = lauf.werte
        ref = b if (zwei and e == einst_a and not b.verklemmt) else None
        zug = bool(lauf.zuege)
        mit_lager = e[0] == "mit"
        m1, m2 = st.columns(2)
        m3, m4 = st.columns(2)
        m5, m6 = st.columns(2)
        m7, m8 = st.columns(2)
        m1.metric("Umschlag je Brückenstunde", komma(v["ganz"]),
                  delta=("%s %% gegen B" % ev.vorzeichen(100 * (v["ganz"] / ref.werte["ganz"] - 1)).replace("−", "-")) if ref else None,    # mit ASCII-Minus: nur so färbt Streamlit rot
                  help="500 Container je Brücke geteilt durch die Stunden, bis die letzte Brücke fertig ist. Brückengrenze dieses Laufs: %s." % komma(v["g"]))
        m1.caption(_mittel_text(e, "ganz"))
        verlust = _verlust_lauf(e)
        m2.metric("Verlust gegen den Bezug R0", "–" if verlust is None else "%s %%" % komma(verlust),
                  help="100 · (1 − Umschlag / Umschlag im Bezug R0) mit demselben Zufalls-Seed. Bezug R0: nur Lkw, kein Lager, kein Zug. Negativ: mehr Umschlag als im Bezug (zum Beispiel ohne Lkw). Beim Bezug selbst gibt es keinen Verlust.")
        m2.caption(_verlust_mittel_text(e))
        m3.metric("Züge, die ihre Frist halten", "–" if not zug else "%d von %d" % (sum(1 for x in lauf.zuege if x[2]), len(lauf.zuege)),
                  help="Ein Zug hält seine Frist, wenn die Zugdauer (Ankunft bis Abfahrt des letzten Zubringers vom Landplatz) die Frist von %d Stunden nicht überschreitet." % C.FRIST_H)
        m3.caption(_mittel_text(e, "frist_gehalten", " %", 0, 100) if zug else "kein Zug")
        m4.metric("Zugdauer im Mittel", "–" if not zug else "%s h" % komma(v["zugdauer_mittel_s"] / 3600, 2),
                  help="Von der Ankunft des Zuges bis zur Abfahrt des letzten Zubringers vom Landplatz. Größte Zugdauer dieses Laufs: %s h." % ("–" if not zug else komma(v["zugdauer_max_s"] / 3600, 2)))
        m4.caption(_mittel_text(e, "zugdauer_mittel_s", " h", 2, 1 / 3600) if zug else "kein Zug")
        m5.metric("Kranwartezeit der Lkw", "–" if e[1] == "keine" or v["lkw_kran_s"] is None else "%s s" % komma(v["lkw_kran_s"], 0),
                  help="Mittlere Wartezeit eines Lkw vom Landplatz bis zum Beginn der Kranarbeit.")
        m5.caption(_mittel_text(e, "lkw_kran_s", " s", 0) if e[1] == "last" else "keine Lkw")
        m6.metric("Zubringer: Wartezeit bis zum Kran", "–" if not zug else "%s s" % komma((v["zub_platz_s"] or 0) + (v["zub_kran_s"] or 0), 0),
                  help="Mittlere Zeit eines Zubringers vor dem Landplatz plus die Zeit vom Landplatz bis zum Kranbeginn.")
        m6.caption("kein Zug" if not zug else "Platz %s s, Kran %s s" % (komma(v["zub_platz_s"] or 0, 0), komma(v["zub_kran_s"] or 0, 0)))
        m7.metric("Umstapelungen je Auslagerung", "–" if not mit_lager or v["umst_je_aus"] is None else komma(v["umst_je_aus"], 2),
                  help="Wie viele Container im Mittel über dem gewählten lagen, als er aus dem Stapel geholt wurde (alle Aufträge, die einen Container aus dem Lager holen).")
        m7.caption(_mittel_text(e, "umst_je_aus", "", 2) if mit_lager else "kein Lager")
        m8.metric("Füllgrad des Lagers", "–" if not mit_lager or v["phi_anfang"] is None else "%s → %s" % (komma(v["phi_anfang"], 2), komma(v["phi_ende"], 2)),
                  help="Anteil der belegten Plätze am Anfang und am Ende des Laufs.")
        phi_a, phi_e = _vorgerechnete_werte(e, "phi_anfang"), _vorgerechnete_werte(e, "phi_ende")
        if not mit_lager:
            m8.caption("kein Lager")
        elif phi_a is None:
            m8.caption("Mittel: nicht vorgerechnet")
        else:
            m8.caption("Mittel: %s → %s" % (ev.tausend(ev.mittel(ev.beendet(phi_a)), 2), ev.tausend(ev.mittel(ev.beendet(phi_e)), 2)))
        st.caption("Auslastung des Stapelkrans bis zum Schiffsende: See %s %%, Lkw %s %%, Bahn %s %% (Mittel der Blöcke)." % (komma(100 * v["ausl_see"], 0), komma(100 * v["ausl_land"], 0), komma(100 * v["ausl_bahn"], 0)))
        if zug:
            st.caption("Züge: " + "; ".join("Ankunft %s h, Dauer %s min%s" % (komma(x[0], 1), komma(x[1], 0), "" if x[2] else " (Frist überschritten)") for x in lauf.zuege))

verlust_a = _verlust_lauf(einst_a)
art_einzel, text_einzel = u.verdict_einzel(text_von(einst_a), a, text_von(einst_b) if zwei else None, b, verlust_a)
getattr(st, art_einzel)(text_einzel)
text_paar = None
if zwei:
    ua, ub = _vorgerechnete_werte(einst_a), _vorgerechnete_werte(einst_b)
    if ua is None or ub is None:
        st.caption("Für diesen Vergleich sind keine Mittel vorgerechnet.")
    else:
        art_paar, text_paar = u.verdict_paar(text_von(einst_a), text_von(einst_b), ua, ub)
        getattr(st, art_paar)(text_paar)

kennzahlen = []
for e in gezeigt:
    lauf = laeufe[e]
    kennzahlen.append((text_von(e), "verklemmt nach %s h" % komma(lauf.stand_ms / 3_600_000) if lauf.verklemmt else
                       "%s Container je Brückenstunde%s" % (komma(lauf.werte["ganz"]), "" if not lauf.zuege else
                                                            ", %d von %d Zügen halten ihre Frist" % (sum(1 for x in lauf.zuege if x[2]), len(lauf.zuege)))))
einstellungen = [("Betrieb", C.BETRIEB_NAME[betrieb]), ("Bauart", C.BAUART_NAME[bauart]), ("Fahrzeuge je Brücke", int(fahrzeuge)), ("Lager (A)", C.LAGER_NAME[lager]), ("Lkw (A)", C.LKW_NAME[lkw]),
                 ("Bahnregel (A)", C.REGEL_NAME[regel]), ("Vergleich B", C.VERGLEICH_NAME[vergleich]), ("Zufalls-Seed", int(seed))]
st.download_button("📄 Bericht als PDF", data=bericht("Alles zusammen", einstellungen, kennzahlen, [t for t in (text_einzel, text_paar) if t]),
                   file_name="alles_zusammen.pdf", mime="application/pdf", on_click="ignore")

st.markdown("---")


def _tabelle(kopf, zeilen):
    return "\n".join(["| %s |" % " | ".join(kopf), "|%s|" % "|".join("---" for _ in kopf)] + ["| %s |" % " | ".join(z) for z in zeilen])


S_ANZ = len(C.MESS_SEEDS)
PP = "Pp"

# --- Experiment 1 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Was kostet das Lager mit Lkw?")
R1 = u.lager_lkw(daten)
st.caption("Fall L (Lager mit Lkw, kein Zug) gegen den Bezug R0 (nur Lkw, kein Lager, kein Zug), Mittel über %d Zufalls-Seeds. Links: Verlust des Schiffs je Einstellung (Prozentpunkte von U₀); rechts: Anstieg der Kranwartezeit der Lkw "
           "in Prozent; die gestrichelte Linie ist die Schwelle von %d %% (G2)." % (S_ANZ, C.DEUTLICH_WARTEN_PROZENT))
st.plotly_chart(vis.lager_lkw(R1["v_l_je"], R1["prozent"]), width="stretch", key="abb_lager_lkw")
st.caption("Umstapelungen je Auslagerung nach Klasse (Mittel der sechs Einstellungen im Fall L) und Kranwartezeit der Lkw im Mittel der sechs Einstellungen:")
st.markdown(_tabelle(["Betrieb", "Schiff", "Lkw", "Kranwartezeit der Lkw im Bezug", "Kranwartezeit der Lkw mit Lager"],
                     [[C.BETRIEB_NAME[b_], "–" if R1["umst"][b_]["S"] is None else komma(R1["umst"][b_]["S"], 2), komma(R1["umst"][b_]["L"], 2), "%s s" % komma(R1["lkw_kran"][b_][C.BEZUG], 0), "%s s" % komma(R1["lkw_kran"][b_]["L"], 0)]
                      for b_ in C.BETRIEBE]))
art, text = u.verdict_lager_lkw(R1)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Und der Zug?")
R2 = u.zug(daten)
st.caption("Verlust des Schiffs gegen den Bezug R0 (Prozentpunkte von U₀, Mittel der sechs Einstellungen und %d Zufalls-Seeds): das Lager mit Lkw (L), der Zug mit B2 und Lkw ohne Lager (Z) und beides zusammen (G2)." % S_ANZ)
st.plotly_chart(vis.zug({b_: {"Lager mit Lkw (L)": R2["v_l"][b_], "Zug (Z)": R2["v_z"][b_], "beides (G2)": R2["v_g2"][b_]} for b_ in C.BETRIEBE}), width="stretch", key="abb_zug")
art, text = u.verdict_zug(R2)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Addieren sich die Verluste?")
R3 = u.addieren(daten)
st.caption("W = V(G2) − (V(L) + V(Z)), gepaart über die Zufalls-Seeds. „Deutlich“ heißt mindestens %d Pp und mindestens %d Standardfehler (%d Zufalls-Seeds). Das Vorzeichen zählt nicht für die Erfüllung von G1: Die Verluste addieren sich nicht, "
           "in welcher Richtung, steht nicht fest." % (C.DEUTLICH_PP, C.DEUTLICH_SE, S_ANZ))
st.plotly_chart(vis.addieren({b_: R3["mittel"][b_] for b_ in C.BETRIEBE}), width="stretch", key="abb_addieren")
zeilen = []
for b_ in C.BETRIEBE:
    for x in R3["g1"][b_]:
        zeilen.append([C.BETRIEB_NAME[b_], u.e_text(x["e"]), komma(x["v_l"]), komma(x["v_z"]), komma(x["summe"]), komma(x["v_g2"]), "%s (SE %s)" % (ev.vorzeichen(x["w"]), komma(x["se"], 2)), "ja" if x["ok"] else "nein"])
st.markdown(_tabelle(["Betrieb", "Einstellung", "V(L)", "V(Z)", "Summe", "V(G2)", "W in Pp", "deutlich"], zeilen))
art, text = u.verdict_addieren(R3)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Hält der Zug die Frist mit Lager?")
R4 = u.frist(daten)
st.caption("Links: Anteil der Züge, die ihre Frist von %d Stunden halten (Mittel der sechs Einstellungen und %d Zufalls-Seeds), unter B1, B2 und B3 mit Lager und unter B2 ohne Lager; die gestrichelte Linie ist die Schwelle von %d %% (G3). "
           "Rechts: mittlere Zugdauer gegen die Frist." % (C.FRIST_H, S_ANZ, 100 * C.HALTEN))
st.plotly_chart(vis.frist(R4["mittel"], R4["dauer"]), width="stretch", key="abb_frist")
art, text = u.verdict_frist(R4)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Welche Regel zahlt wer?")
R5 = u.regeln(daten)
st.caption("Alles zusammen (Lager, Lkw und Zug) unter B1, B3 und B2, Mittel der sechs Einstellungen und %d Zufalls-Seeds. Links: Verlust des Schiffs gegen den Bezug R0; rechts: Wartezeit der Zubringer bis zum Kran (Sekunden, logarithmische Achse)." % S_ANZ)
st.plotly_chart(vis.regeln(R5["verlust"], R5["warte"]), width="stretch", key="abb_regeln")
art, text = u.verdict_regeln(R5)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 6 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Hängt es an den Lkw?")
R6 = u.lkw_haengt(daten)
st.caption("Verlust gegen den Bezug R0 (Prozentpunkte von U₀, Mittel der sechs Einstellungen und %d Zufalls-Seeds): Lager ohne Lkw (Lo), Lager mit Lkw (L), Lager und Zug (B2) ohne Lkw (G2o) und mit Lkw (G2). "
           "Lo und G2o haben keine Lkw, der Bezug hat welche." % S_ANZ)
st.plotly_chart(vis.lkw_haengt(R6["v"]), width="stretch", key="abb_lkw_haengt")
art, text = u.verdict_lkw_haengt(R6)
getattr(st, art)(text)

st.markdown("---")

# --- Experiment 7 --------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Alle Einstellungen")
st.caption("Mittel über %d Zufalls-Seeds. Verlust gegen den Bezug R0 in Prozentpunkten von U₀ und, für die Fälle mit Zug, der Anteil der Züge, die ihre Frist halten, für beide Betriebe und alle sechs Einstellungen; fett: B2 mit Lager "
           "(G2) hält die Frist nicht in jedem Zug. Fälle: Lo nur Lager ohne Lkw, L Lager mit Lkw, Z Zug mit Lkw ohne Lager, G1, G2, G3 alles zusammen unter B1, B2, B3, G2o Lager und Zug ohne Lkw." % S_ANZ)
zeilen = []
for x in u.tabelle_alle(daten):
    zeile_ = [C.BETRIEB_NAME[x["betrieb"]], u.e_text(x["e"]), komma(x["u0"])]
    for n in ("Lo", "L", "Z", "G1", "G2", "G3", "G2o"):
        zeile_.append("%s Pp%s" % (komma(x["verlust"][n]), ", %s %%" % komma(100 * x["halten"][n], 0) if n in x["halten"] else ""))
    fett = x["halten"]["G2"] < 1
    zeilen.append([("**%s**" % z) if fett and i < 2 else z for i, z in enumerate(zeile_)])
st.markdown(_tabelle(["Betrieb", "Einstellung", "Umschlag im Bezug R0", "Lo", "L", "Z", "G1", "G2", "G3", "G2o"], zeilen))
with st.expander("Alle %d Zellen (Betrieb × Bauart × Fahrzeuge × Fall)" % len(daten["zellen"])):
    st.dataframe([{"Betrieb": C.BETRIEB_NAME[k.split("|")[0]], "Bauart": C.BAUART_KURZ[k.split("|")[1]], "Fahrzeuge je Brücke": int(k.split("|")[2]), "Fall": k.split("|")[3],
                   "Umschlag (Mittel)": round(ev.mittel(ev.beendet(z["ganz"])), 2), "Standardfehler": round(ev.standardfehler(ev.beendet(z["ganz"])), 3)}
                  for k, z in daten["zellen"].items()], hide_index=True)
art, text = u.verdict_alle(u.erfuellt(daten))
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(_tabelle(["Was das Modell annimmt oder weglässt", "Was daraus folgt"], [list(z) for z in u.grenzen(daten)]))

st.markdown("**Was vor der Messung erwartet war und nicht oder nur zum Teil bestätigt wurde**")
st.caption("Diese Erwartungen hat die Messung auf den Zufalls-Seeds der Demo nicht bestanden (G2 steht als verfehlt da und wird nicht umgedeutet), nur zum Teil bestanden (die Richtung von G1 stand nicht fest) oder sie waren nicht gemessen. "
           "Ihre Zahlen stehen hier, damit die Seite nicht nur die bestandenen Aussagen zeigt.")
st.markdown(_tabelle(["Erwartung", "Messung", "Aussage"], [[erw, bef, k] for k, erw, bef in u.verfehlt(daten)]))

st.markdown("---")

with st.expander("📐 Modellbeschreibung (Skizze)"):
    st.markdown(
        r"""
Dies ist eine Skizze; sie nennt die wesentlichen Werte, nicht jede Ablaufregel. Zeit läuft ereignisgesteuert in ganzen Millisekunden. Die Seeseite (Anlage, Fahrzeiten, Brücke, Block und Stapelkran) ist die des ersten
Stücks mit dessen Standardwerten, die Landseite mit den Lkw die des fünften Stücks, das Lager die des sechsten und der Zug die des siebten; das Maß ist das des vierten Stücks.

**Maß:** Mit $T_b$ als Zeitpunkt, zu dem Brücke $b$ ihren 500. Container fertig hat, ist der Umschlag je Brückenstunde

$$U = \frac{500}{\max_b T_b / 3600\,\text{s}}$$

und der Verlust gegen den Bezug R0 mit demselben Zufalls-Seed $V = 100\,(1 - U / U_0)$ in Prozent (Differenzen in Prozentpunkten). Die Wechselwirkung von Lager und Zug ist

$$W = V(\text{G2}) - \bigl(V(\text{L}) + V(\text{Z})\bigr),$$

gepaart über die Zufalls-Seeds.

**Das Lager:** Jeder Block hat $40 \times 10 = 400$ Stapel mit höchstens $4$ Lagen. Holt ein Auftrag einen Container, so wählt er gleichverteilt unter den belegten Plätzen des Blocks; wer einen Container bringt, wählt gleichverteilt unter den Stapeln mit freiem Platz. Die Zahl der Container über dem gewählten ist die Zahl der
Umstapelungen; jede Umstapelung ist Kranzeit, und das Ziel ist der nächste freie Stapel. Die Lage eines abgelegten Containers ist die Höhe des Stapels plus eins. Der Anfangsfüllgrad ist $\varphi_0$ (Laden $0{,}5$, Löschen $0{,}3$).

**Der Zug:** Zug $z$ kommt zur Zeit $T_z \in \{2, 6, 10\}$ Stunden und bringt $n = 54$ Container auf zwei benachbarte Blöcke (jeder mit Wahrscheinlichkeit 0,5 eine Abholung). Sein Zubringer $k = 0, \dots, n - 1$ kommt zur Zeit

$$t_k = T_z + F + k \cdot s$$

mit der Fahrt $F = 4$ Minuten und dem Spiel $s = 120$ Sekunden. Er stellt sich mit dem Auftrag der dritten Klasse an einem Landplatz des Blocks an (die Plätze teilt er mit den Lkw) und wartet auf den Stapelkran. Die Zugdauer ist
$D_z = e_z - T_z$, mit $e_z$ als Abfahrt des letzten Zubringers vom Landplatz; die Frist $\Phi = 3$ Stunden ist gehalten, wenn $D_z \le \Phi$.

**Die Bahnregel** ordnet die wählbaren Aufträge am Stapelkran eines Blocks nach ihrem Alter. B1: gibt es einen wählbaren Schiffsauftrag, der ältere von Schiff und Lkw, sonst der ältere von Lkw und Bahn; B2: die Bahn vor allem;
B3: wie B2, wenn ein wählbarer Zubringer zu einem Zug gehört, der älter ist als $\Phi - 90$ Minuten, sonst wie B1. Das Auftragsfenster $W = 4$ ist fest.

Ohne Lager ist der Lauf in den geprüften Fällen bitgleich dem des Bahn-Bausteins (Stück 7), ohne Zug und Lkw dem des Lager-Bausteins (Stück 6) und ohne alles dem des Kerns (geprüft: Mini-Instanzen im Test; vor dem Bau 1 500 Konfigurationen je Abschaltung, keine abweichend).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
