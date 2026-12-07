"""Die ganze Seite mit Streamlits AppTest: jeder Preset-Knopf, jede Auswahl, gleiche Wahl in A und B, Einstellung ohne Vorrechnung, Adresszeile."""

import os

from streamlit.testing.v1 import AppTest

import ges_constants as C

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _ohne_fehler(at):
    assert not at.exception, [str(e) for e in at.exception]


def _zahl(at, name):
    return len([m for m in at.metric if m.label == name])


def _werte(at, name):
    return [m.value for m in at.metric if m.label == name]


def test_start_zeigt_zwei_laeufe_und_alle_abschnitte():
    at = _fresh_app()
    assert _zahl(at, "Umschlag je Brückenstunde") == 2                      # A: alles zusammen unter B2, B: der Bezug R0
    ueberschriften = [s.value for s in at.subheader]
    assert len([x for x in ueberschriften if x.startswith("🔬")]) == 7
    assert any(x.startswith("🚧") for x in ueberschriften)
    assert len(at.get("plotly_chart")) == 6
    assert (at.sidebar.radio(key="betrieb").value, at.sidebar.radio(key="bauart").value, at.sidebar.select_slider(key="fahrzeuge").value) == ("laden", "RAHMEN", 6)
    assert (at.sidebar.radio(key="lager").value, at.sidebar.radio(key="lkw").value, at.sidebar.radio(key="regel").value, at.sidebar.radio(key="vergleich").value) == ("mit", "last", "B2", "R0")
    verluste = _werte(at, "Verlust gegen den Bezug R0")
    assert verluste[0] != "–" and verluste[1] == "–"                         # der Bezug hat keinen Verlust gegen sich selbst
    assert _werte(at, "Züge, die ihre Frist halten")[1] == "–" and _werte(at, "Züge, die ihre Frist halten")[0].endswith(" von 3")
    assert _werte(at, "Füllgrad des Lagers")[1] == "–" and "→" in _werte(at, "Füllgrad des Lagers")[0] and _werte(at, "Umstapelungen je Auslagerung")[1] == "–"
    achte = [m.label for m in at.metric][:8]
    assert achte == ["Umschlag je Brückenstunde", "Verlust gegen den Bezug R0", "Züge, die ihre Frist halten", "Zugdauer im Mittel", "Kranwartezeit der Lkw", "Zubringer: Wartezeit bis zum Kran",
                     "Umstapelungen je Auslagerung", "Füllgrad des Lagers"]


def test_jeder_knopf():
    for index, label in enumerate([b.label for b in _fresh_app().button]):
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_jede_auswahl_der_seitenleiste():
    at = _fresh_app()
    for betrieb in C.BETRIEBE:
        at.sidebar.radio(key="betrieb").set_value(betrieb).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for lager in C.LAGER:
        for lkw in C.LKW:
            for regel in (C.KEIN_ZUG, *C.REGELN):
                at.sidebar.radio(key="lager").set_value(lager).run(timeout=TIMEOUT)
                at.sidebar.radio(key="lkw").set_value(lkw).run(timeout=TIMEOUT)
                at.sidebar.radio(key="regel").set_value(regel).run(timeout=TIMEOUT)
                _ohne_fehler(at)
    for vergleich in C.VERGLEICHE:
        at.sidebar.radio(key="vergleich").set_value(vergleich).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for bauart in C.BAUARTEN:
        at.sidebar.radio(key="bauart").set_value(bauart).run(timeout=TIMEOUT)
        _ohne_fehler(at)
    for fz in C.FLOTTEN:
        at.sidebar.select_slider(key="fahrzeuge").set_value(fz).run(timeout=TIMEOUT)
        _ohne_fehler(at)


def test_gleiche_wahl_zeigt_ein_ergebnis_und_keinen_vergleich():
    at = _fresh_app()
    at.sidebar.radio(key="vergleich").set_value("G2").run(timeout=TIMEOUT)               # A und B sind derselbe Fall G2
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1
    assert not [r for r in at.radio if r.key == "draufsicht_lauf"]
    at.sidebar.radio(key="vergleich").set_value("keiner").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 1


def test_ohne_lager_ohne_zug_ohne_vergleich_hat_keine_lager_und_zugwerte():
    at = _fresh_app()
    at.sidebar.radio(key="lager").set_value("ohne").run(timeout=TIMEOUT)
    at.sidebar.radio(key="regel").set_value(C.KEIN_ZUG).run(timeout=TIMEOUT)
    at.sidebar.radio(key="vergleich").set_value("keiner").run(timeout=TIMEOUT)
    _ohne_fehler(at)                                                                      # A ist der Bezug R0 selbst
    assert _werte(at, "Züge, die ihre Frist halten") == ["–"] and _werte(at, "Verlust gegen den Bezug R0") == ["–"]
    assert _werte(at, "Umstapelungen je Auslagerung") == ["–"] and _werte(at, "Füllgrad des Lagers") == ["–"]


def test_andere_wahl_als_vergleich():
    at = _fresh_app()
    at.sidebar.radio(key="vergleich").set_value("G1").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _zahl(at, "Umschlag je Brückenstunde") == 2
    assert all(v != "–" for v in _werte(at, "Verlust gegen den Bezug R0"))               # beide haben einen Verlust gegen R0
    assert all(v != "–" for v in _werte(at, "Züge, die ihre Frist halten"))
    assert any("Im Mittel über 50 Zufalls-Seeds" in x.value for x in (*at.success, *at.warning, *at.info))
    at.radio(key="draufsicht_lauf").set_value(at.radio(key="draufsicht_lauf").options[1]).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_ohne_lkw_zeigt_keine_lkw_werte():
    at = _fresh_app()
    at.sidebar.radio(key="lkw").set_value("keine").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert _werte(at, "Kranwartezeit der Lkw")[0] == "–" and _werte(at, "Kranwartezeit der Lkw")[1] != "–"                 # B ist der Bezug mit Lkw


def test_einstellung_ohne_vorrechnung_ist_kein_absturz():
    """Ohne Lager, ohne Lkw, mit Zug (B1) ist keiner der acht gemessenen Fälle: Die Seite sagt es und rechnet den einen Lauf."""
    at = _fresh_app()
    at.sidebar.radio(key="lager").set_value("ohne").run(timeout=TIMEOUT)
    at.sidebar.radio(key="lkw").set_value("keine").run(timeout=TIMEOUT)
    at.sidebar.radio(key="regel").set_value("B1").run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert any(c.value == "Für diesen Vergleich sind keine Mittel vorgerechnet." for c in at.caption)
    assert _zahl(at, "Umschlag je Brückenstunde") == 2
    assert any(c.value == "Mittel: nicht vorgerechnet" for c in at.caption)


def test_draufsicht_umschalten():
    at = _fresh_app()
    at.radio(key="draufsicht_lauf").set_value(at.radio(key="draufsicht_lauf").options[0]).run(timeout=TIMEOUT)
    _ohne_fehler(at)


def test_adresszeile_setzt_die_regler_und_wird_begrenzt():
    at = AppTest.from_file(APP_PATH)
    for k, v in {"b": "loeschen", "bauart": "STRADDLE", "fz": "5", "lager": "ohne", "lkw": "keine", "regel": "B3", "vgl": "G2o", "seed": "7"}.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.radio(key="betrieb").value == "loeschen"
    assert at.sidebar.radio(key="bauart").value == "STRADDLE"
    assert at.sidebar.select_slider(key="fahrzeuge").value == 6          # 5 ist keine Auswahl: Standard
    assert at.sidebar.radio(key="lager").value == "ohne" and at.sidebar.radio(key="regel").value == "B3" and at.sidebar.radio(key="lkw").value == "keine"
    assert at.sidebar.radio(key="vergleich").value == "G2o" and at.sidebar.number_input(key="seed").value == 7


def test_adresszeile_mit_unsinn_wird_begrenzt():
    at = AppTest.from_file(APP_PATH)
    for k, v in {"regel": "B9", "lager": "halb", "vgl": "xy", "seed": "-4"}.items():
        at.query_params[k] = v
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert at.sidebar.radio(key="regel").value == "B2" and at.sidebar.radio(key="lager").value == "mit" and at.sidebar.radio(key="vergleich").value == "R0"
    assert at.sidebar.number_input(key="seed").value == 0                # ein Seed unter null wird auf null begrenzt


def test_ein_verklemmter_lauf_ist_ein_befund_kein_absturz(monkeypatch):
    """Meldet der Lauf eine Verklemmung, zeigt die Seite sie als Fehler; kein Schlüssel- oder Formatfehler."""
    import ges_evaluation as ev

    echt = ev.lauf

    def verklemmt(betrieb, bauart, fahrzeuge, lager, lkw, regel, seed, pruefen=False):
        r = echt(betrieb, bauart, fahrzeuge, lager, lkw, regel, seed, pruefen)
        if regel != C.KEIN_ZUG:
            r.verklemmt, r.werte, r.stand_ms, r.zuege = True, None, 9_000_000, None
        return r

    monkeypatch.setattr(ev, "lauf", verklemmt)
    at = AppTest.from_file(APP_PATH)
    at.query_params["seed"] = "555"                      # ein Seed, der nicht im Zwischenspeicher der anderen Tests liegt
    at.run(timeout=TIMEOUT)
    _ohne_fehler(at)
    assert any("Verklemmt nach 2,5 h" in e.value for e in at.error)
    assert any("verklemmt: Nach 2,5 h" in x.value for x in at.error)


def _preset_erwartung(name):
    """Die Art der Vergleichsaussage eines Presets, aus den vorgerechneten Werten nach der Regel (nicht aus dem Text) abgeleitet."""
    import ges_evaluation as ev
    import ges_presets as pr
    import ges_urteile as u

    w = pr.preset_werte(name)
    daten = ev.lade_precomputed()
    na = ev.fall(w["lager"], w["lkw"], w["regel"])
    lkw_b, regel_b, lager_b = C.FAELLE[w["vergleich"]]
    nb = ev.fall(lager_b, lkw_b, regel_b)
    za, zb = (daten["zellen"][ev.schluessel_fall(w["betrieb"], w["bauart"], w["fahrzeuge"], n)]["ganz"] for n in (na, nb))
    v = ev.differenz(za, zb)
    if abs(v.prozent) >= C.DEUTLICH_PROZENT and abs(v.mittel) >= C.DEUTLICH_SE * v.se:
        return "liegt im Umschlag deutlich vor"
    return "Der Unterschied ist klein (" if abs(v.mittel) >= u.C.KLAR_SE * v.se else "kein deutlicher Unterschied zu erkennen"


def test_jedes_preset_zeigt_genau_eine_vergleichsaussage_nach_der_regel():
    """Der Fazit-Satz jedes Presets (A gegen B über alle Zufalls-Seeds) trifft die Einteilung deutlich / klein aber klar / nicht erkennbar; die Zufalls-Seed-Sätze stehen daneben."""
    namen = list(C.PRESETS)
    assert len(namen) == 4
    for name in namen:
        at = _fresh_app()
        at.sidebar.button(key="preset_" + name).click().run(timeout=TIMEOUT)
        _ohne_fehler(at)
        texte = [x.value for x in (*at.success, *at.warning, *at.info, *at.error)]
        paar = [t for t in texte if t.startswith("Im Mittel über ")]
        assert len(paar) == 1, (name, texte)
        erwartet = _preset_erwartung(name)
        assert erwartet in paar[0], (name, paar[0])
        andere = [e for e in ("liegt im Umschlag deutlich vor", "Der Unterschied ist klein (", "kein deutlicher Unterschied zu erkennen") if e != erwartet]
        assert not any(e in paar[0] for e in andere), (name, paar[0])
        einzel = [t for t in texte if t.startswith("In diesem einen Lauf")]
        assert len(einzel) == 1 and einzel[0].endswith("Ein Lauf ist kein Mittel."), (name, texte)
