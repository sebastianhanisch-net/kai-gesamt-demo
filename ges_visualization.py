"""Plotly-Abbildungen. Alle Achsen sind gesperrt, damit Touch-Scrollen nicht am Diagramm hängen bleibt."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import ges_constants as C

FARBE_GRENZE = "#8b0000"
FARBE_BETRIEB = {C.LADEN: "#1f6feb", C.LOESCHEN: "#c4652f"}
FARBE_REGEL = {"B1": "#2da44e", "B2": "#c4652f", "B3": "#8250df", "B2 ohne Lager": "#6e7781"}
FARBE_FALL = {"V(L)": "#1f6feb", "V(Z)": "#c4652f", "Summe": "#8c959f", "V(G2)": "#8250df"}


def _fest(fig, hoehe):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=90, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.14, x=0), separators=", ")
    return fig


def _balken(fig, serien: dict, farben: dict, row: int, col: int, einheit: str, nachkomma: int = 1, legende: bool = True):
    """`serien`: Name → {x-Beschriftung: Wert}; je Serie ein Balken je x."""
    for name, werte in serien.items():
        fig.add_trace(go.Bar(x=list(werte), y=list(werte.values()), name=name, marker=dict(color=farben[name]), showlegend=legende,
                             hovertemplate="%{x}: %{y:." + str(nachkomma) + "f} " + einheit + "<extra>" + name + "</extra>"), row=row, col=col)


def lager_lkw(je_einstellung: dict, prozent: dict):
    """Links: Verlust von „Lager mit Lkw“ gegen den Bezug je Einstellung (Pp von U₀); rechts: Anstieg der Kranwartezeit der Lkw gegen den Bezug (Prozent) mit der Schwelle von G2.
    Beide: Betrieb → Text der Einstellung → Wert."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=["Verlust des Schiffs durch Lager und Lkw (Pp von U₀)", "Kranwartezeit der Lkw gegen den Bezug (%)"])
    farben = {C.BETRIEB_NAME[b]: FARBE_BETRIEB[b] for b in C.BETRIEBE}
    _balken(fig, {C.BETRIEB_NAME[b]: v for b, v in je_einstellung.items()}, farben, 1, 1, "Pp", 1)
    _balken(fig, {C.BETRIEB_NAME[b]: v for b, v in prozent.items()}, farben, 1, 2, "%", 1, legende=False)
    fig.add_hline(y=C.DEUTLICH_WARTEN_PROZENT, line=dict(color=FARBE_GRENZE, width=1, dash="dash"), row=1, col=2, annotation_text="Schwelle von G2", annotation_position="top left")
    fig.update_layout(barmode="group")
    fig.update_xaxes(tickangle=-35)
    return _fest(fig, 440)


def zug(mittel: dict):
    """Verlust gegen den Bezug (Pp von U₀) für Lager allein (L), Zug allein (Z) und beides (G2), je Betrieb (Mittel der sechs Einstellungen). `mittel`: Betrieb → Name → Pp."""
    fig = go.Figure()
    for b, je in mittel.items():
        fig.add_trace(go.Bar(x=list(je), y=list(je.values()), name=C.BETRIEB_NAME[b], marker=dict(color=FARBE_BETRIEB[b]),
                             hovertemplate="%{x}: %{y:.1f} Pp<extra>" + C.BETRIEB_NAME[b] + "</extra>"))
    fig.add_hline(y=0, line=dict(color="#6e7781", width=1))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Verlust gegen den Bezug (Pp von U₀)", zeroline=True)
    return _fest(fig, 380)


def addieren(je_betrieb: dict):
    """Pro Betrieb: V(Lager mit Lkw), V(Zug), ihre Summe und der gemeinsame Verlust (Mittel der sechs Einstellungen, Pp von U₀). `je_betrieb`: Betrieb → Name → Pp."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=[C.BETRIEB_NAME[b] for b in C.BETRIEBE], shared_yaxes=True)
    for col, b in enumerate(C.BETRIEBE, 1):
        je = je_betrieb[b]
        fig.add_trace(go.Bar(x=list(je), y=list(je.values()), marker=dict(color=[FARBE_FALL[k] for k in je]), showlegend=False,
                             hovertemplate="%{x}: %{y:.1f} Pp<extra></extra>"), row=1, col=col)
    fig.update_yaxes(title="Verlust (Pp von U₀)", row=1, col=1)
    return _fest(fig, 380)


def frist(anteile: dict, dauern: dict, frist_h: float = C.FRIST_H):
    """Links: Anteil der Züge, die ihre Frist halten (Prozent), je Bahnregel und Betrieb (B1, B2, B3 mit Lager; B2 ohne Lager; Mittel der sechs Einstellungen); rechts: mittlere Zugdauer gegen die Frist.
    `anteile`, `dauern`: Betrieb → Name → Wert (Anteile 0 bis 1, Dauer in Stunden)."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=["Anteil der Züge, die ihre Frist halten (%)", "Mittlere Zugdauer (Stunden)"])
    farben = {C.BETRIEB_NAME[b]: FARBE_BETRIEB[b] for b in C.BETRIEBE}
    _balken(fig, {C.BETRIEB_NAME[b]: {k: 100 * v for k, v in anteile[b].items()} for b in anteile}, farben, 1, 1, "%", 0)
    _balken(fig, {C.BETRIEB_NAME[b]: dict(dauern[b]) for b in dauern}, farben, 1, 2, "h", 2, legende=False)
    fig.add_hline(y=100 * C.HALTEN, line=dict(color=FARBE_GRENZE, width=1, dash="dash"), row=1, col=1)
    fig.add_hline(y=frist_h, line=dict(color=FARBE_GRENZE, width=1, dash="dash"), row=1, col=2, annotation_text="Frist", annotation_position="top left")
    fig.update_yaxes(range=[0, 105], row=1, col=1)
    fig.update_layout(barmode="group")
    return _fest(fig, 400)


def regeln(verlust: dict, warte: dict):
    """Links: Verlust des Schiffs unter B1, B3, B2 mit Lager, Lkw und Zug (Pp von U₀, Mittel der sechs Einstellungen); rechts: Wartezeit der Zubringer bis zum Kran unter B1, B3 und B2 (Sekunden, logarithmisch).
    `verlust`: Betrieb → Regel → Pp; `warte`: Betrieb → Regel → Klasse → Sekunden."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=["Verlust des Schiffs (Pp von U₀)", "Wartezeit der Zubringer am Kran (s)"])
    farben = {C.BETRIEB_NAME[b]: FARBE_BETRIEB[b] for b in C.BETRIEBE}
    _balken(fig, {C.BETRIEB_NAME[b]: dict(verlust[b]) for b in verlust}, farben, 1, 1, "Pp", 1)
    _balken(fig, {C.BETRIEB_NAME[b]: {r: warte[b][r]["Zubringer"] for r in ("B1", "B3", "B2") if r in warte[b]} for b in warte}, farben, 1, 2, "s", 0, legende=False)
    fig.update_yaxes(type="log", row=1, col=2)
    fig.update_layout(barmode="group")
    return _fest(fig, 400)


def lkw_haengt(v: dict):
    """Verlust gegen den Bezug (Pp von U₀) mit und ohne Lkw im Lager, ohne und mit Zug, je Betrieb. `v`: Betrieb → Name (Lo, L, G2o, G2) → Pp."""
    fig = go.Figure()
    namen = {"Lo": "Lager ohne Lkw", "L": "Lager mit Lkw", "G2o": "Lager, Zug, ohne Lkw", "G2": "Lager, Zug, mit Lkw"}
    for b in C.BETRIEBE:
        fig.add_trace(go.Bar(x=[namen[k] for k in namen], y=[v[b][k] for k in namen], name=C.BETRIEB_NAME[b], marker=dict(color=FARBE_BETRIEB[b]),
                             hovertemplate="%{x}: %{y:.1f} Pp<extra>" + C.BETRIEB_NAME[b] + "</extra>"))
    fig.add_hline(y=0, line=dict(color="#6e7781", width=1))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Verlust gegen den Bezug (Pp von U₀)", zeroline=True)
    return _fest(fig, 380)
