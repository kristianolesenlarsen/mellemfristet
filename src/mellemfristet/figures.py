"""Figures and tables for the report. Text shown to readers is in Danish."""

import base64
import html

import pandas as pd
import plotly.graph_objects as go

from mellemfristet.structural import EMPLOYMENT_WEIGHT

INK, MUTED, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
# A colour belongs to an institution and never changes between figures
COLOURS = {"FM": "#257de0", "DØRS": "#f47230", "NB": "#00b894"}
NAMES = {"FM": "Finansministeriet", "DØRS": "De Økonomiske Råd", "NB": "Nationalbanken"}
VINTAGES = ["#84b9f3", "#6aabf1", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"]
STEPS = {
    "step.cyclical": "Konjunktur",
    "step.pal": "Pensionsafkastskat",
    "step.corporate": "Selskabsskat",
    "step.share": "Aktieskat",
    "step.registration": "Registreringsafgift",
    "step.north_sea": "Nordsøindtægter",
    "step.interest": "Nettorenter",
    "step.special": "Specielle budgetposter",
    "step.other": "Øvrige forhold",
}
GAPS = {"weighted": "Vægtet", "output": "Output", "employment": "Beskæftigelse"}
LIMIT = -1.0  # Budget Law limit for the structural balance, pct. of GDP
MONTHS = ("jan feb mar apr maj jun jul aug sep okt nov dec").split()


def number(value: float, decimals: int = 1) -> str:
    """Danish number format with a real minus sign, and never '-0,0'."""
    text = f"{value:.{decimals}f}"
    if float(text) == 0:
        text = text.lstrip("-")
    return text.replace("-", "−").replace(".", ",")


class Benchmarks:
    """Access to others' figures stored with a run."""

    def __init__(self, inputs: pd.DataFrame, publications: list[dict]):
        rows = inputs[inputs["label"] == "benchmark"]
        self._wide = rows.pivot(index="year", columns="variable", values="value")
        self.publications = sorted(publications, key=lambda p: p["published"])

    def latest(self, institution: str) -> dict:
        return [p for p in self.publications if p["institution"] == institution][-1]

    def get(self, publication: dict, variable: str) -> pd.Series:
        return self._wide[f"{publication['id']}.{variable}"].dropna()

    def has(self, publication: dict, variable: str) -> bool:
        return f"{publication['id']}.{variable}" in self._wide


def month(publication: dict) -> str:
    year, number_, _ = publication["published"].split("-")
    return f"{MONTHS[int(number_) - 1]} {year}"


def _layout(fig: go.Figure, height: int = 400) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 8, "r": 8, "t": 48, "b": 8},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": 'system-ui, "Segoe UI", sans-serif', "size": 13, "color": MUTED},
        separators=",.",
        hovermode="x unified",
        hoverlabel={"bgcolor": "white", "font": {"color": INK}},
        legend={"orientation": "h", "x": 0, "y": 1.02, "yanchor": "bottom"},
        dragmode=False,
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, fixedrange=True, automargin=True)
    fig.update_yaxes(
        gridcolor=GRID, zerolinecolor=AXIS, zerolinewidth=1, fixedrange=True, automargin=True
    )
    return fig


def _line(series: pd.Series, name: str, colour: str) -> go.Scatter:
    return go.Scatter(
        x=series.index,
        y=series,
        name=name,
        mode="lines",
        line={"color": colour, "width": 2},
        hovertemplate="%{y:.1f}",
    )


def _limit(fig: go.Figure) -> None:
    fig.add_hline(
        y=LIMIT,
        line={"color": MUTED, "width": 1.5, "dash": "6px,4px"},
        layer="below",
        annotation={
            "text": f"Budgetlovens grænse i dag: {number(LIMIT)}",
            "font": {"color": MUTED},
            "x": 0,
            "xanchor": "left",
            "yanchor": "top",
        },
    )


def _buttons(buttons: list[dict], y: float = 1.12) -> list[dict]:
    return [
        {
            "type": "buttons",
            "direction": "right",
            "buttons": buttons,
            "x": 0,
            "y": y,
            "xanchor": "left",
            "yanchor": "bottom",
            "bgcolor": "white",
            "bordercolor": AXIS,
            "font": {"color": INK},
        }
    ]


def actual_balance(history: pd.Series, data: Benchmarks, first: int = 1990):
    """History from the public accounts, followed by each institution's projection."""
    history = history[history.index >= first]
    last = int(history.index[-1])
    fig, table = go.Figure(), {"Historisk": history}
    fig.add_trace(_line(history, "Historisk (Danmarks Statistik)", INK))
    for code in COLOURS:
        publication = data.latest(code)
        series = data.get(publication, "balance.actual").loc[last:]
        label = f"{NAMES[code]} ({month(publication)})"
        fig.add_trace(_line(series, label, COLOURS[code]))
        table[label] = series
    fig.update_xaxes(range=[first - 0.5, max(s.index.max() for s in table.values()) + 0.5])
    return _layout(fig), pd.DataFrame(table)


def structural_balance(data: Benchmarks, first: int = 2020):
    fig, table = go.Figure(), {}
    _limit(fig)
    for code in ("FM", "DØRS"):
        publication = data.latest(code)
        series = data.get(publication, "balance.structural").loc[first:]
        label = f"{NAMES[code]} ({month(publication)})"
        fig.add_trace(_line(series, label, COLOURS[code]))
        table[label] = series
    fig.update_xaxes(
        range=[first - 0.3, max(s.index.max() for s in table.values()) + 0.3], tick0=2020, dtick=5
    )
    return _layout(fig), pd.DataFrame(table)


def steps(data: Benchmarks):
    """What separates the actual from the structural balance, with a choice of year."""
    publications = {code: data.latest(code) for code in ("FM", "DØRS")}
    values = {
        code: pd.DataFrame({label: data.get(p, key) for key, label in STEPS.items()})
        for code, p in publications.items()
    }
    years = sorted(set(values["FM"].index) & set(values["DØRS"].index))
    fig = go.Figure()
    for year in years:
        # Plotly draws from the bottom, so both order and series are reversed
        for code in ("DØRS", "FM"):
            row = values[code].loc[year][::-1]
            fig.add_trace(
                go.Bar(
                    y=row.index,
                    x=row,
                    orientation="h",
                    name=f"{NAMES[code]} ({month(publications[code])})",
                    marker={"color": COLOURS[code], "cornerradius": 4},
                    text=[number(v) for v in row],
                    textposition="outside",
                    textfont={"color": MUTED, "size": 12},
                    constraintext="none",
                    cliponaxis=False,
                    hovertemplate="%{x:.1f}",
                    visible=year == years[0],
                )
            )
    buttons = [
        {
            "label": str(year),
            "method": "restyle",
            "args": [{"visible": [y == year for y in years for _ in range(2)]}],
        }
        for year in years
    ]
    _layout(fig, 520)
    low = min(v.min().min() for v in values.values())
    high = max(v.max().max() for v in values.values())
    fig.update_layout(
        bargap=0.35,
        bargroupgap=0.1,
        hovermode="y unified",
        margin={"t": 92},
        legend={"traceorder": "reversed"},
        updatemenus=_buttons(buttons),
    )
    fig.update_xaxes(range=[low - 0.2, high + 0.2], showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    table = pd.concat({NAMES[code]: frame.loc[years].T for code, frame in values.items()}, axis=1)
    table.columns = [f"{name} {year}" for name, year in table.columns]
    return fig, table


class Results:
    """Our own results for one scenario."""

    def __init__(self, rows: pd.DataFrame):
        self._wide = rows.pivot(index="year", columns="variable", values="value")

    def get(self, variable: str) -> pd.Series:
        return self._wide[variable].dropna()

    def variants(self, variable: str) -> pd.DataFrame:
        """The headline estimate and the alternatives, but not the real-time test."""
        names = [c for c in self._wide if c == variable or c.startswith(f"{variable}.")]
        return self._wide[[c for c in names if ".real_time" not in c]].dropna()


def fm_gap(publication: dict, data: Benchmarks, gap: str) -> pd.Series:
    if gap != "weighted":
        return data.get(publication, f"gap.{gap}")
    employment, output = (data.get(publication, f"gap.{g}") for g in ("employment", "output"))
    return EMPLOYMENT_WEIGHT * employment + (1 - EMPLOYMENT_WEIGHT) * output


def gaps(own: Results, data: Benchmarks):
    """Our gaps with the range of the alternatives, next to the ministry's."""
    fig, table = go.Figure(), {}
    publication = data.latest("FM")
    label = f"{NAMES['FM']} ({month(publication)})"
    for gap, title in GAPS.items():
        every = own.variants(f"gap.{gap}")
        series = every[f"gap.{gap}"]
        ministry = fm_gap(publication, data, gap).loc[: series.index[-1]]
        low, high = every.min(axis=1), every.max(axis=1)
        for edge, fill in ((low, None), (high, "tonexty")):
            fig.add_trace(
                go.Scatter(
                    x=edge.index,
                    y=edge,
                    mode="lines",
                    line={"width": 0},
                    fill=fill,
                    fillcolor="rgba(25,25,25,0.13)",
                    name="Spænd for fem varianter",
                    showlegend=fill is not None,
                    hoverinfo="skip",
                )
            )
        fig.add_trace(_line(series, "Eget skøn", INK))
        fig.add_trace(_line(ministry, label, COLOURS["FM"]))
        for name, values in {
            "eget skøn": series,
            "laveste variant": low,
            "højeste variant": high,
            NAMES["FM"]: ministry,
        }.items():
            table[f"{title}, {name}"] = values
    count = len(fig.data) // len(GAPS)
    for i, trace in enumerate(fig.data):
        trace.visible = i < count
    buttons = [
        {
            "label": title,
            "method": "restyle",
            "args": [{"visible": [i // count == chosen for i in range(len(fig.data))]}],
        }
        for chosen, title in enumerate(GAPS.values())
    ]
    _layout(fig, 440).update_layout(margin={"t": 92}, updatemenus=_buttons(buttons, 1.13))
    return fig, pd.DataFrame(table).rename_axis("year")


def real_time_gaps(own: Results):
    """The weighted gap as estimated the same autumn and as estimated today."""
    today, then = own.get("gap.weighted"), own.get("gap.weighted.real_time")
    today = today.loc[then.index[0] :]
    fig = go.Figure([_line(today, "Skøn i dag", INK), _line(then, "Skøn samme efterår", MUTED)])
    fig.data[1].update(mode="lines+markers", line={"dash": "dot"}, marker={"size": 8})
    return _layout(fig, 360), pd.DataFrame({"Skøn i dag": today, "Skøn samme efterår": then})


def typical_revision(own: Results, gap: str = "weighted", method: str = "real_time") -> float:
    """Typical size (RMS) of the change since the same autumn, in pct.

    The last three years are left out: their estimates have had no time to change.
    """
    today = own.get(f"gap.{gap}" + (".hp" if method == "real_time_hp" else ""))
    change = (own.get(f"gap.{gap}.{method}") - today).dropna().iloc[:-3]
    return float((change**2).mean() ** 0.5)


def structural_growth(own: Results, starts=(1991, 2000, 2010, 2019)) -> pd.DataFrame:
    """Average yearly growth in structural output and what it consists of."""
    names = {
        "productivity": "Timeproduktivitet",
        "employment": "Beskæftigelse",
        "hours": "Arbejdstid pr. beskæftiget",
        "output_core": "Strukturel produktion",
    }
    levels = pd.DataFrame({title: own.get(f"structural.{k}") for k, title in names.items()})
    levels = levels.dropna()
    ends = [*starts[1:], int(levels.index[-1])]
    columns = {
        f"{a}–{b}": 100 * ((levels.loc[b] / levels.loc[a]) ** (1 / (b - a)) - 1)
        for a, b in zip(starts, ends, strict=True)
    }
    return pd.DataFrame(columns).map(number)


def revisions(data: Benchmarks, first: int = 2019):
    """The ministry's structural balance as estimated in successive projections."""
    fig, table = go.Figure(), {}
    _limit(fig)
    chosen = [
        p
        for p in data.publications
        if p["institution"] == "FM" and data.has(p, "balance.structural")
    ]
    colours = VINTAGES[-len(chosen) :]
    for publication, colour in zip(chosen, colours, strict=True):
        series = data.get(publication, "balance.structural").loc[first:]
        fig.add_trace(_line(series, month(publication), colour))
        table[month(publication)] = series
    fig.update_xaxes(
        range=[first - 0.3, max(s.index.max() for s in table.values()) + 0.3], tick0=2020, dtick=5
    )
    return _layout(fig), pd.DataFrame(table)


def overview(history: pd.Series, data: Benchmarks) -> pd.DataFrame:
    """Headline table: actual and structural balance in selected years."""
    last = int(history.index[-1])
    years = [last, last + 1, last + 2, 2030, 2035]
    rows = {}
    for variable, title in (
        ("balance.actual", "Faktisk saldo"),
        ("balance.structural", "Strukturel saldo"),
    ):
        for code in COLOURS:
            publication = data.latest(code)
            if data.has(publication, variable):
                rows[f"{title}, {NAMES[code]}"] = data.get(publication, variable)
    frame = pd.DataFrame(rows).reindex(years).T
    return frame.map(lambda v: "–" if pd.isna(v) else number(v))


def calculation_check(results: pd.DataFrame, data: Benchmarks) -> pd.DataFrame:
    """FM's structural balance next to our calculation on FM's own figures."""
    publication = data.latest("FM")
    ours = results[results["variable"] == f"check.{publication['id']}.step.structural"]
    frame = pd.DataFrame(
        {
            "Finansministeriets tal": data.get(publication, "step.structural"),
            "Vores beregning på samme tal": ours.set_index("year")["value"],
        }
    )
    return frame.T.map(number)


class Page:
    """Turns figures into HTML. The chart library is included once, in the file itself."""

    def __init__(self):
        self._library = True

    def show(self, fig: go.Figure, table: pd.DataFrame, filename: str) -> str:
        chart = fig.to_html(
            full_html=False,
            include_plotlyjs=self._library,
            config={"displayModeBar": False, "responsive": True},
        )
        self._library = False
        rounded = table.round(2).rename_axis(columns=None)
        rounded.index.name = None
        csv = rounded.to_csv(sep=";", decimal=",", index_label="År" if table.index.name else "Post")
        link = base64.b64encode(("\ufeff" + csv).encode()).decode()
        shown = rounded.map(lambda v: "" if pd.isna(v) else number(v)).to_html(border=0)
        return (
            f"{chart}<details><summary>Vis tal</summary>"
            f'<p><a download="{html.escape(filename)}.csv" '
            f'href="data:text/csv;base64,{link}">Hent som CSV</a></p>'
            f'<div style="overflow-x:auto">{shown}</div></details>'
        )
