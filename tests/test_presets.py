"""Presets und Permalink: jeder Preset-Wert liegt im Reglerbereich, jedes Preset hat einen Hilfetext, Unsinn aus der Adresszeile wird begrenzt."""

import ges_constants as C
import ges_evaluation as ev
import ges_presets as pr


def test_jedes_preset_ist_zulaessig_und_erklaert():
    assert list(C.PRESETS) == list(C.PRESET_HELP)
    for name in C.PRESETS:
        for key, wert in pr.preset_werte(name).items():
            assert pr.begrenzt(key, wert) == wert, (name, key)
        assert set(C.PRESETS[name]) <= set(pr.SETTING_SPECS), name
        assert C.PRESET_HELP[name], name


def test_vier_presets_in_der_reihenfolge_des_bauplans():
    assert list(C.PRESETS) == ["Nur Lager", "Lager und Lkw", "Zug mit und ohne Lager", "Alles zusammen, Vorrang für den Zug"]


def test_presets_sind_verschieden():
    werte = [tuple(sorted(pr.preset_werte(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


def test_standard_ist_laden_mit_rahmen_lager_lkw_und_vorrang():
    s = {k: spec.default for k, spec in pr.SETTING_SPECS.items()}
    assert (s["betrieb"], s["bauart"], s["fahrzeuge"], s["lager"], s["lkw"], s["regel"], s["vergleich"], s["seed"]) == ("laden", "RAHMEN", 6, "mit", "last", "B2", "R0", C.DEFAULT_SEED)
    assert pr.preset_werte("Alles zusammen, Vorrang für den Zug") == s                 # das letzte Preset ist der Standard der Seite


def test_regler_sind_die_des_bauplans():
    assert set(pr.SETTING_SPECS) == {"betrieb", "bauart", "fahrzeuge", "lager", "lkw", "regel", "vergleich", "seed"}
    assert C.FLOTTEN == (3, 6) and C.LAGER == ("ohne", "mit") and C.LKW == ("last", "keine") and (C.KEIN_ZUG, *C.REGELN) == ("kein", "B1", "B2", "B3")


def test_begrenzen():
    assert pr.begrenzt("fahrzeuge", 5) is None and pr.begrenzt("fahrzeuge", 3) == 3
    assert pr.begrenzt("regel", "B4") is None and pr.begrenzt("regel", "kein") == "kein" and pr.begrenzt("regel", "B3") == "B3" and pr.begrenzt("regel", "B0") is None
    assert pr.begrenzt("lkw", "viele") is None and pr.begrenzt("lkw", "keine") == "keine"
    assert pr.begrenzt("lager", "halb") is None and pr.begrenzt("lager", "ohne") == "ohne"
    assert pr.begrenzt("vergleich", "xy") is None and pr.begrenzt("vergleich", "keiner") == "keiner" and pr.begrenzt("vergleich", "G2o") == "G2o"
    assert pr.begrenzt("bauart", "XY") is None
    assert pr.begrenzt("betrieb", "umstapeln") is None
    assert pr.begrenzt("seed", -3) == 0
    assert pr.begrenzt("seed", 10**9) == C.SEED_MAX


def test_jedes_preset_liegt_im_vorgerechneten_raster(vorgerechnet):
    """Sonst zeigte die Seite für das Beispiel keine Mittel: A und B haben eine vorgerechnete Zelle."""
    for name in C.PRESETS:
        w = pr.preset_werte(name)
        na = ev.fall(w["lager"], w["lkw"], w["regel"])
        assert na is not None and ev.schluessel_fall(w["betrieb"], w["bauart"], w["fahrzeuge"], na) in vorgerechnet["zellen"], (name, "A")
        assert w["vergleich"] in C.FAELLE and ev.schluessel_fall(w["betrieb"], w["bauart"], w["fahrzeuge"], w["vergleich"]) in vorgerechnet["zellen"], (name, "B")


def test_die_presets_nach_dem_bauplan():
    """Nur Lager: Lager ohne Lkw ohne Zug (Lo) gegen den Bezug; Lager und Lkw: L; Zug mit und ohne Lager: G2 gegen Z; alles zusammen: G2 gegen den Bezug."""
    erwartet = {"Nur Lager": ("Lo", "R0"), "Lager und Lkw": ("L", "R0"), "Zug mit und ohne Lager": ("G2", "Z"), "Alles zusammen, Vorrang für den Zug": ("G2", "R0")}
    for name, (a, b) in erwartet.items():
        w = pr.preset_werte(name)
        assert (ev.fall(w["lager"], w["lkw"], w["regel"]), w["vergleich"]) == (a, b), name
