"""Figures and tables for the report. Text shown to readers is in Danish.

All figures share one style: the colours, sizes and helper functions below. Figures
should not set colours or sizes themselves.
"""

import pandas as pd
import plotly.graph_objects as go

from mellemfristet import policy
from mellemfristet.expenditure import use_by_age
from mellemfristet.special_items import NAMES as ITEM_NAMES
from mellemfristet.structural import EMPLOYMENT_WEIGHT

INK, MUTED, GRID, AXIS = "#191919", "#666666", "#dcdedb", "#c2c2c2"
# A colour has one meaning in all figures. Petrol is always our own estimate, and each
# institution has a colour from its own publications: navy for the Ministry of Finance,
# red for the Economic Councils. The four can be told apart by colour-blind readers.
OWN = "#0f5a5c"
COLOURS = {"FM": "#031d5c", "DØRS": "#c10b20", "NB": "#9b4f96"}
DATA = "#737b78"  # published figures and earlier estimates
PARTS = ("#2b6f73", "#a3c9c3", "#8d9491")  # components that add up to a total
BOX = "#f4f5f4"  # the box behind the figures, see report.css
HEIGHT, WITH_MENU = 400, 440
NAMES = {"FM": "Finansministeriet", "DØRS": "De Økonomiske Råd", "NB": "Nationalbanken"}
VINTAGES = ["#a4c6ee", "#81b6ed", "#5f97d8", "#4079c0", "#285ca3", "#143e82", "#031d5c"]
ITEM_ORDER = ("pal", "corporate", "share", "registration", "north_sea", "interest", "special")
STEPS = {
    "step.cyclical": "Konjunktur",
    **{f"step.{item}": ITEM_NAMES[item] for item in ITEM_ORDER},
    "step.other": "Øvrige forhold",
}
GAPS = {"weighted": "Vægtet", "output": "Output", "employment": "Beskæftigelse"}
# Our own scenarios share the petrol colour and differ in line type
SCENARIOS = {
    "planned": ("Eget skøn: planlagt politik", "solid"),
    "neutral": ("Eget skøn: neutral politik", "dash"),
    "target": ("Eget skøn: regeringens mål opfyldes", "dot"),
}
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


def _layout(fig: go.Figure, height: int = HEIGHT) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 8, "r": 8, "t": 48, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",  # the grey box behind it
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, Helvetica, sans-serif", "size": 13, "color": MUTED},
        separators=",.",
        hovermode="x unified",
        hoverlabel={"bgcolor": "white", "font": {"color": INK}},
        legend={
            "orientation": "h",
            "x": 0,
            "y": 1.02,
            "yanchor": "bottom",
            "traceorder": "normal",
        },
        dragmode=False,
    )
    fig.update_xaxes(
        showgrid=False, zerolinecolor=AXIS, linecolor=AXIS, fixedrange=True, automargin=True
    )
    fig.update_yaxes(
        gridcolor=GRID, zerolinecolor=AXIS, zerolinewidth=1, fixedrange=True, automargin=True
    )
    return fig


def _line(series: pd.Series, name: str, colour: str, decimals: int = 1) -> go.Scatter:
    """Our own estimate is drawn a little heavier than everything else."""
    return go.Scatter(
        x=series.index,
        y=series,
        name=name,
        mode="lines",
        line={"color": colour, "width": 3 if colour == OWN else 2},
        hovertemplate=f"%{{y:.{decimals}f}}",
    )


def _stack(fig: go.Figure, table: pd.DataFrame, total: pd.Series, name: str, decimals=1) -> None:
    """Components as stacked columns, with the total as a line with open circles."""
    for part, colour in zip(table, PARTS[: len(table.columns)], strict=True):
        fig.add_trace(
            go.Bar(
                x=table.index,
                y=table[part],
                name=part,
                marker={"color": colour, "line": {"color": BOX, "width": 1.5}},
                hovertemplate=f"%{{y:.{decimals}f}}",
            )
        )
    line = _line(total, name, INK, decimals)
    marker = {"color": "white", "size": 8, "line": {"color": INK, "width": 2}}
    fig.add_trace(line.update(mode="lines+markers", line={"width": 1.5}, marker=marker))
    _layout(fig).update_layout(barmode="relative", bargap=0.35)


def _projection(fig: go.Figure, start: float) -> None:
    """Marks where the projection begins."""
    fig.add_vline(
        x=start,
        line={"color": MUTED, "width": 1, "dash": "4px,4px"},
        layer="below",
        annotation={"text": "Fremskrivning", "font": {"color": MUTED, "size": 12}, "x": start},
        annotation_position="bottom right",
    )


def _menu(fig: go.Figure, titles: list[str]) -> None:
    """Buttons that show one of several groups with equally many lines."""
    count = len(fig.data) // len(titles)
    for i, trace in enumerate(fig.data):
        trace.visible = i < count
    buttons = [
        {
            "label": title,
            "method": "restyle",
            "args": [{"visible": [i // count == chosen for i in range(len(fig.data))]}],
        }
        for chosen, title in enumerate(titles)
    ]
    _layout(fig, WITH_MENU).update_layout(margin={"t": 92}, updatemenus=_buttons(buttons, 1.13))


def _band(fig: go.Figure, low: pd.Series, high: pd.Series, name: str) -> None:
    for edge, fill in ((low, None), (high, "tonexty")):
        fig.add_trace(
            go.Scatter(
                x=edge.index,
                y=edge,
                mode="lines",
                line={"width": 0},
                fill=fill,
                fillcolor="rgba(15,90,92,0.16)",
                name=name,
                showlegend=fill is not None,
                hoverinfo="skip",
            )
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


def scenarios(
    runs: dict[str, "Results"],
    data: Benchmarks,
    variable: str,
    others: dict[str, str],
    first: int,
    *,
    signs: dict[str, int] | None = None,
):
    """History and our three scenarios, next to the latest projections from others.

    `others` gives the name of the same figure at each institution, and `signs` is -1
    where an institution states it with the opposite sign.
    """
    planned = runs["planned"]
    last = int(planned.get("own.step.structural").index[-1])
    fig, table = go.Figure(), {}
    series = planned.get(variable).loc[first:]
    fig.add_trace(_line(series.loc[:last], "Historisk", DATA).update(line={"width": 3}))
    table["Historisk"] = series.loc[:last]
    for code, name in others.items():
        publication = data.latest(code)
        other = (signs or {}).get(code, 1) * data.get(publication, name).loc[last:]
        label = f"{NAMES[code]} ({month(publication)})"
        fig.add_trace(_line(other, label, COLOURS[code]))
        table[label] = other
    for scenario, (label, dash) in SCENARIOS.items():
        ours = runs[scenario].get(variable).loc[last:]
        width = 3 if scenario == "planned" else 2
        fig.add_trace(_line(ours, label, OWN).update(line={"dash": dash, "width": width}))
        table[label] = ours
    end = max(s.index.max() for s in table.values())
    fig.update_xaxes(range=[first - 0.3, end + 0.3], dtick=5, tick0=2000)
    _projection(fig, last)
    return _layout(fig, WITH_MENU), pd.DataFrame(table).rename_axis("year")


def structural_balance(runs: dict[str, "Results"], data: Benchmarks, first: int = 2015):
    names = {"FM": "balance.structural", "DØRS": "balance.structural"}
    fig, table = scenarios(runs, data, "outlook.step.structural", names, first)
    _limit(fig)
    return fig, table


def actual_balance(runs: dict[str, "Results"], data: Benchmarks, first: int = 2005):
    names = dict.fromkeys(COLOURS, "balance.actual")
    return scenarios(runs, data, "balance.actual", names, first)


def debt(runs: dict[str, "Results"], data: Benchmarks, first: int = 2005):
    names = {"FM": "debt.emu", "DØRS": "debt.emu"}
    return scenarios(runs, data, "balance.debt", names, first)


def net_wealth(runs: dict[str, "Results"], data: Benchmarks, first: int = 2005):
    names = {"FM": "debt.net", "DØRS": "wealth.net"}
    return scenarios(runs, data, "balance.wealth", names, first, signs={"FM": -1})


def _bars(row: pd.Series, name: str, colour: str, visible: bool = True) -> go.Bar:
    return go.Bar(
        y=row.index,
        x=row,
        orientation="h",
        name=name,
        marker={"color": colour, "cornerradius": 4},
        text=[number(v) for v in row],
        textposition="outside",
        textfont={"color": MUTED, "size": 12},
        constraintext="none",
        cliponaxis=False,
        hovertemplate="%{x:.1f}",
        visible=visible,
    )


def steps(data: Benchmarks, own: "Results"):
    """What separates the actual from the structural balance, with a choice of year."""
    publications = {code: data.latest(code) for code in ("FM", "DØRS")}
    values = {
        code: pd.DataFrame({label: data.get(p, key) for key, label in STEPS.items()})
        for code, p in publications.items()
    }
    years = sorted(set(values["FM"].index) & set(values["DØRS"].index))
    values["own"] = pd.DataFrame({t: own.get(f"outlook.{k}") for k, t in STEPS.items()}).loc[years]
    names = {code: f"{NAMES[code]} ({month(p)})" for code, p in publications.items()}
    names["own"] = "Eget skøn"
    fig = go.Figure()
    for year in years:
        # Plotly draws from the bottom, so both order and series are reversed
        for code in ("DØRS", "FM", "own"):
            row = values[code].loc[year][::-1]
            colour = COLOURS.get(code, OWN)
            fig.add_trace(_bars(row, names[code], colour, visible=year == years[0]))
    buttons = [
        {
            "label": str(year),
            "method": "restyle",
            "args": [{"visible": [y == year for y in years for _ in range(3)]}],
        }
        for year in years
    ]
    _layout(fig, 680)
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
    table = pd.concat(
        {names[code]: values[code].loc[years].T for code in ("own", "FM", "DØRS")}, axis=1
    )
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
    """Our gaps with the range of the alternatives, next to the Ministry of Finance's."""
    fig, table = go.Figure(), {}
    publication = data.latest("FM")
    label = f"{NAMES['FM']} ({month(publication)})"
    for gap, title in GAPS.items():
        every = own.variants(f"gap.{gap}")
        series = every[f"gap.{gap}"]
        ministry = fm_gap(publication, data, gap).loc[: series.index[-1]]
        low, high = every.min(axis=1), every.max(axis=1)
        _band(fig, low, high, "Spænd for fem varianter")
        fig.add_trace(_line(series, "Eget skøn", OWN))
        fig.add_trace(_line(ministry, label, COLOURS["FM"]))
        for name, values in {
            "eget skøn": series,
            "laveste variant": low,
            "højeste variant": high,
            NAMES["FM"]: ministry,
        }.items():
            table[f"{title}, {name}"] = values
    _menu(fig, list(GAPS.values()))
    return fig, pd.DataFrame(table).rename_axis("year")


def _then_and_now(today: pd.Series, then: pd.Series, then_name: str):
    today = today.loc[then.index[0] :]
    fig = go.Figure([_line(today, "Skøn i dag", OWN), _line(then, then_name, DATA)])
    fig.data[1].update(mode="lines+markers", line={"dash": "dot"}, marker={"size": 8})
    return _layout(fig), pd.DataFrame({"Skøn i dag": today, then_name: then})


def real_time_gaps(own: Results):
    """The weighted gap as estimated the same autumn and as estimated today."""
    return _then_and_now(
        own.get("gap.weighted"), own.get("gap.weighted.real_time"), "Skøn samme efterår"
    )


def real_time_balance(own: Results):
    """The structural balance calculated without later data, and as estimated today."""
    return _then_and_now(
        own.get("own.step.structural"), own.get("own.structural.real_time"), "Skøn uden senere tal"
    )


def typical_revision(today: pd.Series, then: pd.Series) -> float:
    """Typical size (RMS) of the change since the first estimate.

    The last three years are left out: their estimates have had no time to change.
    """
    change = (then - today).dropna().iloc[:-3]
    return float((change**2).mean() ** 0.5)


def own_structural(own: Results, data: Benchmarks):
    """Our structural balance in the years with public accounts, next to the others'."""
    series = own.get("own.step.structural")
    low, high = own.get("own.structural.low"), own.get("own.structural.high")
    fig = go.Figure()
    _band(fig, low, high, "Spænd for ni varianter")
    fig.add_trace(_line(series, "Eget skøn", OWN))
    table = {"Eget skøn": series, "Laveste variant": low, "Højeste variant": high}
    for code in ("FM", "DØRS"):
        publication = data.latest(code)
        other = data.get(publication, "balance.structural")
        other = other[other.index.isin(series.index)]
        label = f"{NAMES[code]} ({month(publication)})"
        line = _line(other, label, COLOURS[code])
        if len(other) == 1:
            line.update(mode="markers", marker={"size": 10})
        fig.add_trace(line)
        table[label] = other
    return _layout(fig), pd.DataFrame(table).rename_axis("year")


def difference_to_fm(own: Results, data: Benchmarks):
    """Splits our difference to the Ministry of Finance in gaps and the rest."""
    publication = data.latest("FM")
    ministry = data.get(publication, "balance.structural")
    total = (own.get("own.step.structural") - ministry).dropna()
    ordinary = own.get("own.step.actual") - sum(own.get(f"item.{i}.actual") for i in ITEM_NAMES)
    difference = {
        gap: own.get(f"gap.{gap}") - fm_gap(publication, data, gap)
        for gap in ("weighted", "output")
    }
    # The same formula as line 2 in the calculation, used on the difference between the gaps
    budget_factor = own.get("own.budget_factor")
    from_gaps = ordinary * difference["output"] / 100 - budget_factor * difference["weighted"]
    table = pd.DataFrame({"Konjunkturgab": from_gaps.loc[total.index]})
    table["Særlige poster og øvrigt"] = total - table["Konjunkturgab"]
    fig = go.Figure()
    _stack(fig, table, total, "Forskel i alt")
    return fig, table.assign(**{"Forskel i alt": total}).rename_axis("year")


def own_steps(own: Results, data: Benchmarks):
    """What separates our actual from our structural balance in the latest year."""
    publication = data.latest("DØRS")
    year = int(own.get("own.step.structural").index[-1])
    ours = pd.Series({label: own.get(f"own.{k}")[year] for k, label in STEPS.items()})
    table = pd.DataFrame({"Eget skøn": ours})
    fig = go.Figure()
    label = f"{NAMES['DØRS']} ({month(publication)})"
    if year in data.get(publication, "step.cyclical").index:
        table[label] = pd.Series({v: data.get(publication, k)[year] for k, v in STEPS.items()})
        fig.add_trace(_bars(table[label][::-1], label, COLOURS["DØRS"]))
    fig.add_trace(_bars(ours[::-1], "Eget skøn", OWN))
    _layout(fig, 480).update_layout(
        bargap=0.35, bargroupgap=0.1, hovermode="y unified", legend={"traceorder": "reversed"}
    )
    low, high = table.min(axis=None), table.max(axis=None)
    fig.update_xaxes(range=[low - 0.1, high + 0.1], showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    return fig, table


def items(own: Results):
    """Actual and structural level of each special item, with a choice of item."""
    fig, table = go.Figure(), {}
    for item in ITEM_ORDER:
        for kind, name, colour in (
            ("actual", "Faktisk", DATA),
            ("structural", "Strukturel", OWN),
        ):
            series = own.get(f"item.{item}.{kind}")
            fig.add_trace(_line(series, name, colour).update(visible=item == ITEM_ORDER[0]))
            table[f"{ITEM_NAMES[item]}, {name.lower()}"] = series
    buttons = [
        {
            "label": ITEM_NAMES[chosen],
            "method": "restyle",
            "args": [{"visible": [item == chosen for item in ITEM_ORDER for _ in range(2)]}],
        }
        for chosen in ITEM_ORDER
    ]
    menu = _buttons(buttons, 1.13)
    # A list instead of a row of buttons, which would be too wide for a phone
    menu[0].update(type="dropdown", direction="down")
    _layout(fig, WITH_MENU).update_layout(margin={"t": 92}, updatemenus=menu)
    return fig, pd.DataFrame(table).rename_axis("year")


def item_levels(own: Results, data: Benchmarks) -> tuple[int, pd.DataFrame]:
    """Structural levels in the latest year: ours, the Ministry of Finance's and the Councils'."""
    year = int(own.get("own.step.structural").index[-1])
    dors = data.latest("DØRS")
    with_year = [
        p
        for p in data.publications
        if p["institution"] == "FM"
        and data.has(p, "level.pal.structural")
        and year in data.get(p, "level.pal.structural").index
    ]
    rows = {}
    for item in ITEM_ORDER:
        row = {"Eget skøn": own.get(f"item.{item}.structural")[year]}
        if with_year:
            values = data.get(with_year[-1], f"level.{item}.structural")
            row[f"{NAMES['FM']} ({month(with_year[-1])})"] = values[year]
        if data.has(dors, f"level.{item}.actual"):
            value = data.get(dors, f"level.{item}.actual") - data.get(dors, f"step.{item}")
            row[f"{NAMES['DØRS']} ({month(dors)})"] = value.get(year)
        rows[ITEM_NAMES[item]] = row
    return year, pd.DataFrame(rows).T.map(lambda v: "–" if pd.isna(v) else number(v))


def one_off_table(frame: pd.DataFrame) -> pd.DataFrame:
    """The one-offs we remove, sorted by year."""
    frame = frame.sort_values(["year", "group", "item"])
    return pd.DataFrame(
        {
            "År": frame["year"],
            "Post": frame["item"],
            "Mia. kr.": frame["amount"].map(number),
            "Kilde": frame["source"],
        }
    )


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
    """The Ministry of Finance's structural balance as estimated in successive projections."""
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


def overview(own: Results, data: Benchmarks) -> pd.DataFrame:
    """Headline table: structural and actual balance and debt in selected years."""
    last = int(own.get("own.step.structural").index[-1])
    years = [last + 1, last + 2, last + 3, 2030, 2035]  # the next budget year and around it
    rows = {}
    for mark, (variable, title, ours) in enumerate(
        (
            ("balance.structural", "Strukturel saldo", "outlook.step.structural"),
            ("balance.actual", "Faktisk saldo", "balance.actual"),
            ("debt.emu", "Offentlig gæld (ØMU-gæld)", "balance.debt"),
        )
    ):
        rows[title] = pd.Series(dtype=object)  # a subheading
        rows["Eget skøn" + " " * mark] = own.get(ours)  # names must differ
        for code in COLOURS:
            publication = data.latest(code)
            if data.has(publication, variable):
                rows[NAMES[code] + " " * mark] = data.get(publication, variable)
    frame = pd.DataFrame(rows).reindex(years).T.astype(float)
    text = frame.map(lambda v: "–" if pd.isna(v) else number(v))
    return text.where(frame.notna().any(axis=1), None)


# --- Revenue, expenditure and fiscal space ------------------------------------------------

REVENUE_NAMES = {
    "Personskatter mv.": ("personal", "share", "other_personal", "labour_market"),
    "Moms": ("vat",),
    "Selskabsskat": ("corporate", "north_sea"),
    "Pensionsafkastskat": ("pal",),
    "Afgifter og andre indtægter": ("excise",),  # and everything not mentioned
}
EXPENDITURE_NAMES = {
    "Offentligt forbrug": ("consumption",),
    "Overførsler til personer": ("transfers",),
    "Offentlige investeringer": ("investment",),
    "Andre udgifter": ("subsidies",),
}


def shares(own: Results) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Revenue and expenditure in pct. of GDP, without depreciation on either side."""
    gdp = own.get("macro.gdp.nominal")
    tables = []
    for side, names in (("revenue", REVENUE_NAMES), ("expenditure", EXPENDITURE_NAMES)):
        table = pd.DataFrame(
            {
                name: sum(own.get(f"{side}.{item}") for item in items)
                for name, items in names.items()
            }
        )
        total = own.get(f"{side}.total")
        rest = list(names)[-1]  # what is left, so that the items always add up
        table[rest] = total - table.drop(columns=rest).sum(axis=1)
        tables.append((100 * table.div(gdp, axis=0)).dropna())
    return tables[0], tables[1]


def change_in_balance(own: Results):
    """What moves the actual balance from the latest accounts to the horizon."""
    last = int(own.get("own.step.structural").index[-1])
    end = int(own.get("balance.actual").index[-1])
    revenue, expenditure = shares(own)
    interest = own.get("balance.interest_income") - own.get("balance.interest_expense")
    change = pd.concat(
        [
            revenue.loc[end] - revenue.loc[last],
            expenditure.loc[last] - expenditure.loc[end],
            pd.Series({"Nettorenter": interest[end] - interest[last]}),
        ]
    )
    fig = go.Figure(_bars(change[::-1], "Bidrag", OWN))
    _layout(fig, 420).update_layout(
        bargap=0.4, hovermode="y unified", showlegend=False, margin={"t": 16}
    )
    low, high = change.min(), change.max()
    fig.update_xaxes(range=[low - 0.5, high + 0.5], showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    return fig, change.to_frame(f"Ændring {last}–{end}, pct.-point")


def budget_table(own: Results, data: Benchmarks) -> pd.DataFrame:
    """Revenue and expenditure item by item, next to the others."""
    revenue, expenditure = shares(own)
    depreciation = 100 * own.get("expenditure.depreciation") / own.get("macro.gdp.nominal")
    fm, dors = data.latest("FM"), data.latest("DØRS")

    def level(publication: dict, name: str, year: int) -> float:
        known = data.has(publication, name)
        return data.get(publication, name).get(year) if known else None

    layout = (
        ("Indtægter", revenue, "revenue.primary", {
            "Personskatter mv.": "revenue.personal",
            "Moms": "revenue.vat",
            "Selskabsskat": "revenue.corporate",
            "Pensionsafkastskat": "revenue.pal",
        }),
        ("Udgifter", expenditure, "expenditure.primary", {
            "Offentligt forbrug": "expenditure.consumption",
            "Overførsler til personer": "expenditure.transfers",
            "Offentlige investeringer": "expenditure.investment",
        }),
    )  # fmt: skip
    years = [int(own.get("own.step.structural").index[-1]), 2030, 2035]
    rows = {}
    for title, ours, total, names in layout:
        rows[title] = {}
        for name in ours:
            key = names.get(name)
            row = {f"Eget skøn {y}": ours[name][y] for y in years}
            for y in years[1:]:
                row[f"Finansministeriet {y}"] = level(fm, key, y) if key else None
            row["De Økonomiske Råd 2035"] = level(dors, key, 2035) if key else None
            rows[name] = row
        rows[f"Afskrivninger ({title.lower()})"] = {
            f"Eget skøn {y}": depreciation[y] for y in years
        }
        both = ours.sum(axis=1) + depreciation
        rows[f"{title} i alt"] = (
            {f"Eget skøn {y}": both[y] for y in years}
            | {f"Finansministeriet {y}": level(fm, total, y) for y in years[1:]}
            | {"De Økonomiske Råd 2035": level(dors, total, 2035)}
        )
    frame = pd.DataFrame(rows).T.astype(float)
    text = frame.map(lambda v: "–" if pd.isna(v) else number(v))
    return text.where(frame.notna().any(axis=1), None)


# Our items behind the rows in Finansministeriet's table of revenue
REVENUE_GAP = {
    "Indkomstskat og arbejdsmarkedsbidrag": (("personal", "labour_market"), "revenue.income"),
    "Punktafgifter og registreringsafgift": (("excise", "registration"), "revenue.duties"),
    "Aktieskat": (("share",), "revenue.share"),
    "Grundskyld og ejendomsværdiskat": (("land",), "revenue.property"),
    "Moms": (("vat",), "revenue.vat"),
    "Pensionsafkastskat": (("pal",), "revenue.pal"),
    "Selskabsskat": (("corporate", "north_sea"), "revenue.corporate"),
}


def revenue_gap(own: Results, data: Benchmarks, first: int) -> pd.DataFrame:
    """Change in revenue from `first` to the horizon, item by item, next to the others'.

    The tax on owner-occupied homes is a constant share of GDP with us, so land tax alone
    gives the change in property taxes.
    """
    fm, gdp = data.latest("FM"), own.get("macro.gdp.nominal")
    end = int(own.get("balance.actual").index[-1])

    def rise(share: pd.Series) -> float:
        return share[end] - share[first]

    rows = {}
    for name, (items, theirs) in REVENUE_GAP.items():
        ours = sum(own.get(f"revenue.{item}") for item in items)
        rows[name] = rise(100 * ours / gdp), rise(data.get(fm, theirs))
    worn = data.get(fm, "expenditure.consumption_gross") - data.get(fm, "expenditure.consumption")
    capital = own.get("expenditure.depreciation")
    total = rise(100 * (own.get("revenue.total") + capital) / gdp)
    written_off = rise(100 * capital / gdp), rise(worn)
    known = [sum(pair) for pair in zip(*rows.values(), strict=True)]
    rows["Andre indtægter"] = (
        total - known[0] - written_off[0],
        rise(data.get(fm, "revenue.primary")) - known[1] - written_off[1],
    )
    rows["Afskrivninger"] = written_off
    rows["I alt"] = total, rise(data.get(fm, "revenue.primary"))
    table = pd.DataFrame(rows, index=["Eget skøn", "Finansministeriet"]).T
    table["Forskel"] = table["Eget skøn"] - table["Finansministeriet"]
    return table


def budget_path(own: Results, data: Benchmarks, first: int = 2015):
    """Total revenue and expenditure excluding interest, with a choice of institution."""
    revenue, expenditure = shares(own)
    depreciation = 100 * own.get("expenditure.depreciation") / own.get("macro.gdp.nominal")
    last = int(own.get("own.step.structural").index[-1])
    fig, table = go.Figure(), {}
    for title, ours, name in (
        ("Indtægter", revenue, "revenue.primary"),
        ("Udgifter", expenditure, "expenditure.primary"),
    ):
        total = (ours.sum(axis=1) + depreciation).loc[first:]
        fig.add_trace(_line(total, "Eget skøn", OWN))
        table[f"{title}, eget skøn"] = total
        for code in ("FM", "DØRS"):
            publication = data.latest(code)
            other = data.get(publication, name).loc[last:]
            fig.add_trace(_line(other, f"{NAMES[code]} ({month(publication)})", COLOURS[code]))
            table[f"{title}, {NAMES[code]}"] = other
    _menu(fig, ["Indtægter", "Udgifter"])
    _projection(fig, last)
    fig.update_yaxes(range=[42, 54])
    fig.update_xaxes(range=[first - 0.3, total.index[-1] + 0.3], dtick=5, tick0=2000)
    return fig, pd.DataFrame(table).rename_axis("year")


def agreements_table(frame: pd.DataFrame, gdp: pd.Series, space: pd.Series) -> pd.DataFrame:
    """Effect of each agreement on the balance, and on fiscal space at the horizon.

    `space` is the extra fiscal space without the agreement, in the order of the file.
    """
    used = frame["active"].eq("yes") & frame["handling"].eq("add")
    years = [2026, 2027, 2028, 2030]
    amounts = policy.amounts(frame, gdp)[years].where(used, 0.0)
    amounts = amounts.groupby(frame["agreement"], sort=False).sum()
    table = amounts.map(number)
    table.columns = [str(y) for y in years]
    table["Råderum 2035"] = [number(-v) for v in space]
    total = amounts.sum()
    table.loc["I alt"] = [*total.map(number), number(-space.sum())]
    return table


def measures_table(frame: pd.DataFrame) -> pd.DataFrame:
    """Every measure in the file, in DKK million."""
    years = [c for c in frame if isinstance(c, int)]
    amounts = frame[years].map(lambda v: f"{v:,.0f}".replace(",", ".").replace("-", "−"))
    used = frame["active"].map({"yes": "Ja", "no": "Nej"})
    used = used.where(frame["handling"].eq("add"), "I forbruget")
    table = pd.concat([frame["agreement"].rename("Aftale"), amounts, used.rename("Med")], axis=1)
    return table.set_index(frame["measure"])


def free_money(own: Results, data: Benchmarks):
    """What is left of fiscal space after demographics and defence, with two estimates of it."""
    free = own.get("space.free").iloc[1:]  # zero by definition in the budget year
    claims = (own.get("space.demography") + own.get("space.defence")).loc[free.index]
    publication = data.latest("FM")
    other = data.get(publication, "space.growth").reindex(free.index) - claims
    label = f"Med Finansministeriets råderum ({month(publication)})"
    fig = go.Figure(
        [
            go.Bar(
                x=free.index,
                y=free,
                name="Eget skøn",
                marker={"color": OWN, "cornerradius": 4},
                hovertemplate="%{y:.0f}",
            ),
            _line(other, label, COLOURS["FM"], 0).update(mode="lines+markers"),
        ]
    )
    _layout(fig).update_layout(bargap=0.45)
    fig.update_xaxes(dtick=1)
    for year, value in free.items():  # below the columns, clear of the line
        fig.add_annotation(
            x=year,
            y=min(value, 0),
            text=number(value, 0),
            yanchor="top",
            showarrow=False,
            font={"color": INK, "size": 12},
        )
    low, high = min(0, free.min()), max(free.max(), other.max())
    fig.update_yaxes(range=[low - 10, high + 8])
    table = {
        "Råderum": own.get("space.growth").loc[free.index],
        "− Flere ældre og børn": -own.get("space.demography").loc[free.index],
        "− Forsvar": -own.get("space.defence").loc[free.index],
        "Frit til nye prioriteringer": free,
        label: other,
    }
    return fig, pd.DataFrame(table).rename_axis("year")


def fiscal_space(own: Results, data: Benchmarks):
    """Fiscal space over time. The line `Dit valg` is moved by the controls in the report."""
    base = own.get("space.growth")
    publication = data.latest("FM")
    label = f"{NAMES['FM']} ({month(publication)})"
    other = data.get(publication, "space.growth")
    people = own.get("space.demography")
    needed = people + own.get("space.defence")
    free = own.get("space.free")
    fig = go.Figure(
        [
            go.Bar(
                x=free.index,
                y=free,
                name="Frit til nye prioriteringer",
                marker={"color": PARTS[1], "cornerradius": 4},
                hovertemplate="%{y:.0f}",
            ),
            _line(other, label, COLOURS["FM"], 0),
            _line(people, "Til flere ældre og børn", DATA, 0).update(line={"dash": "dash"}),
            _line(needed, "Til ældre, børn og forsvar", DATA, 0),
            _line(base, "Eget skøn", OWN, 0).update(line={"width": 2, "dash": "dot"}),
            _line(base, "Dit valg", OWN, 0).update(mode="lines+markers", marker={"size": 7}),
        ]
    )
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(range=[-20, 120])
    table = {
        "Eget skøn": base,
        "Flere ældre og børn": people,
        "Forsvar": own.get("space.defence"),
        "Frit til nye prioriteringer": free,
        label: other,
    }
    _layout(fig, WITH_MENU).update_layout(bargap=0.5)
    return fig, pd.DataFrame(table).rename_axis("year")


def defence(own: Results):
    """Defence by NATO's definition, split the way the national accounts see it."""
    part = {k: own.get(f"defence.{k}") for k in ("consumption", "investment", "abroad")}
    table = pd.DataFrame(
        {
            "Offentligt forbrug": part["consumption"],
            "Investeringer og støtte til Ukraine mv.": part["investment"] + part["abroad"],
            "Andet, som NATO tæller med": own.get("defence.definition") + own.get("defence.delay"),
        }
    )
    total = own.get("defence.nato")
    fig = go.Figure()
    _stack(fig, table, total, "I alt efter NATO's definition")
    fig.update_layout(height=WITH_MENU)
    fig.update_xaxes(dtick=2, tick0=2021)
    fig.update_yaxes(range=[0, 4.2])
    _projection(fig, int(own.get("defence.accounts").index[-1]) + 0.5)
    fig.update_annotations(y=1, yanchor="top")  # above the columns
    return fig, table.assign(**{"I alt (NATO)": total}).rename_axis("year")


def forecast_errors(own: Results) -> pd.DataFrame:
    """How well the rules for the main taxes would have done, pct. of GDP."""
    names = {
        "personal": "Personskat",
        "labour_market": "Arbejdsmarkedsbidrag",
        "vat": "Moms",
        "excise": "Punktafgifter",
        "corporate": "Selskabsskat",
        "share": "Aktieskat",
    }
    columns = {
        "Vores regel, et\u00a0år": "rule1",
        "Fast andel af BNP, et\u00a0år": "gdp1",
        "Vores regel, fem\u00a0år": "rule5",
        "Fast andel af BNP, fem\u00a0år": "gdp5",
    }
    return pd.DataFrame(
        {
            column: {
                name: number(rms(own.get(f"revenue.test.{item}.{test}")), 2)
                for item, name in names.items()
            }
            for column, test in columns.items()
        }
    )


def _wrap(name: str) -> str:
    """Breaks a label in two, so that it also fits on a phone."""
    for long, short in (("Pensionsafkast", "Pensions-<br>afkast"), ("Selskabs", "Selskabs-<br>")):
        name = name.replace(long, short)
    return name.replace(" ", "<br>")


def waterfall(own: Results):
    """From the actual to the structural balance in the latest year."""
    year = int(own.get("own.step.structural").index[-1])
    steps = pd.Series({label: own.get(f"own.{k}")[year] for k, label in STEPS.items()})
    shown = ["Konjunktur", "Pensionsafkastskat", "Selskabsskat", "Aktieskat"]
    amounts = -steps[shown]
    amounts["Andre poster"] = -steps.drop(shown).sum()
    start, end = own.get("own.step.actual")[year], own.get("own.step.structural")[year]
    table = pd.concat(
        [pd.Series({"Faktisk saldo": start}), amounts, pd.Series({"Strukturel saldo": end})]
    )
    labels = [
        number(start),
        *(("+" if v > 0.05 else "") + number(v) for v in amounts),
        number(end),
    ]
    fig = go.Figure(
        go.Waterfall(
            x=[_wrap(name) for name in table.index],
            y=table,
            measure=["absolute", *["relative"] * len(amounts), "total"],
            text=labels,
            textposition="outside",
            textfont={"color": INK, "size": 13},
            connector={"line": {"color": AXIS, "width": 1}},
            totals={"marker": {"color": OWN}},
            decreasing={"marker": {"color": PARTS[2]}},
            increasing={"marker": {"color": PARTS[1]}},
            hoverinfo="skip",
            cliponaxis=False,
        )
    )
    _layout(fig).update_layout(showlegend=False, margin={"t": 24}, hovermode=False)
    fig.update_yaxes(range=[0, max(start, end) * 1.15])
    return fig, table.to_frame(f"Pct. af BNP, {year}")


def employment(own: Results, data: Benchmarks, first: int = 2010):
    """Structural employment as the change since the first projected year."""
    start = int(own.get("labour.effect.population").index[0])
    every = own.variants("labour.employment")
    every = (every - every.loc[start]).loc[first:]
    series = every["labour.employment"]
    publication = data.latest("FM")
    ministry = data.get(publication, "employment.structural").loc[first : series.index[-1]]
    ministry = ministry - ministry[start]
    low, high = every.min(axis=1).loc[start:], every.max(axis=1).loc[start:]
    fig = go.Figure()
    _band(fig, low, high, "Spænd for fire varianter")
    label = f"{NAMES['FM']} ({month(publication)})"
    for values, name, colour in ((series, "Eget skøn", OWN), (ministry, label, COLOURS["FM"])):
        fig.add_trace(_line(values, name, colour, 0))
    _projection(fig, start)
    table = {"Eget skøn": series, "Laveste variant": low, "Højeste variant": high, label: ministry}
    return _layout(fig), pd.DataFrame(table).rename_axis("year")


def employment_drivers(own: Results):
    """What makes structural employment rise or fall from the first projected year."""
    names = {"pension": "Højere pensionsalder", "participation": "Højere deltagelse under 60 år"}
    names = {"population": "Befolkningens størrelse og alder"} | names
    table = pd.DataFrame({t: own.get(f"labour.effect.{k}") for k, t in names.items()}).iloc[1:]
    fig = go.Figure()
    total = table.sum(axis=1)
    _stack(fig, table, total, "I alt", 0)
    fig.update_xaxes(dtick=1)
    return fig, table.assign(**{"I alt": total}).rename_axis("year")


def base_year(own: Results) -> int:
    """The latest year with data in the macro path."""
    return int(own.get("macro.base_year").index[0])


def gdp(own: Results, data: Benchmarks, first: int = 2015):
    """Real GDP as an index, with the variants and what the others expect."""
    base = base_year(own)
    every = own.variants("macro.gdp.real")
    consensus = own.get("consensus.gdp.real")
    level = own.get("macro.gdp.real").loc[first:]
    scale = 100 / level[base]
    low, high = every.min(axis=1).loc[base:] * scale, every.max(axis=1).loc[base:] * scale
    fig = go.Figure()
    _band(fig, low, high, "Spænd for otte varianter")
    table = {"Eget skøn": level * scale, "Laveste variant": low, "Højeste variant": high}
    fig.add_trace(_line(table["Eget skøn"], "Eget skøn", OWN))
    name = "Eget skøn med de andres vækst på kort sigt"
    table[name] = consensus * scale
    fig.add_trace(_line(table[name], name, OWN).update(line={"width": 1.5, "dash": "dot"}))
    publication = data.latest("FM")
    label = f"{NAMES['FM']} ({month(publication)})"
    rates = data.get(publication, "growth.gdp").loc[base + 1 :]
    other = pd.concat([pd.Series({base: 100.0}), 100 * (1 + rates / 100).cumprod()])
    table[label] = other
    fig.add_trace(_line(other, label, COLOURS["FM"]))
    _projection(fig, base)
    return _layout(fig, WITH_MENU), pd.DataFrame(table).rename_axis("year")


def gdp_drivers(own: Results):
    """Real GDP growth split in structural employment, output per worker and the cycle."""
    base = base_year(own)
    total = own.get("macro.growth.gdp").loc[base + 1 :]
    people = 100 * own.get("labour.employment").pct_change().loc[total.index]
    cycle = total - own.get("macro.growth.potential").loc[total.index]
    table = pd.DataFrame(
        {
            "Produktion pr. beskæftiget": total - people - cycle,
            "Normal beskæftigelse": people,
            "Konjunktur": cycle,
        }
    )
    fig = go.Figure()
    _stack(fig, table, total, "BNP-vækst")
    fig.update_xaxes(dtick=1)
    return fig, table.assign(**{"BNP-vækst": total}).rename_axis("year")


def gap_path(own: Results, data: Benchmarks, first: int = 2015):
    """The weighted gap, history and projection."""
    publication = data.latest("FM")
    label = f"{NAMES['FM']} ({month(publication)})"
    ours = own.get("macro.gap.weighted").loc[first:]
    other = fm_gap(publication, data, "weighted").loc[first : ours.index[-1]]
    fig = go.Figure([_line(ours, "Eget skøn", OWN), _line(other, label, COLOURS["FM"])])
    _projection(fig, base_year(own))
    return _layout(fig), pd.DataFrame({"Eget skøn": ours, label: other}).rename_axis("year")


def prices(own: Results, data: Benchmarks, first: int = 2015):
    """Wages, the price of GDP and the bond yield, with a choice of variable."""
    publication = data.latest("FM")
    label = f"{NAMES['FM']} ({month(publication)})"
    nominal = 100 * data.get(publication, "gdp.nominal").pct_change().dropna()
    real = data.get(publication, "growth.gdp")
    chosen = {
        "Timeløn": ("macro.growth.wages", data.get(publication, "growth.wages")),
        "BNP-priser": (
            "macro.growth.gdp_price",
            (100 * ((1 + nominal / 100) / (1 + real / 100) - 1)).dropna(),
        ),
        "Lang rente": ("macro.rate.bond", data.get(publication, "rate.bond")),
    }
    base = base_year(own)
    fig, table = go.Figure(), {}
    for title, (variable, other) in chosen.items():
        ours = own.get(variable).loc[first:]
        other = other.loc[base : ours.index[-1]]
        fig.add_trace(_line(ours, "Eget skøn", OWN))
        fig.add_trace(_line(other, label, COLOURS["FM"]))
        table[f"{title}, eget skøn"] = ours
        table[f"{title}, {NAMES['FM']}"] = other
    _menu(fig, list(chosen))
    _projection(fig, base)
    return fig, pd.DataFrame(table).rename_axis("year")


def _cell(value: float) -> str:
    """One decimal, or whole numbers with a thousands separator."""
    if pd.isna(value):
        return "–"
    return f"{value:,.0f}".replace(",", ".") if value >= 1000 else number(value)


def macro_table(own: Results, data: Benchmarks) -> pd.DataFrame:
    """The main figures of the macro path in selected years."""
    base = base_year(own)
    years = [base, base + 1, base + 2, 2030, int(own.get("macro.gdp.real").index[-1])]
    fm, nb = data.latest("FM"), data.latest("NB")
    rows = {
        "Vækst i forhold til året før, pct.": None,
        "BNP i faste priser": own.get("macro.growth.gdp"),
        "Samme, Finansministeriet": data.get(fm, "growth.gdp"),
        "Samme, Nationalbanken": data.get(nb, "growth.gdp"),
        "Privatforbrug i faste priser": own.get("macro.growth.consumption"),
        "Forbrugerpriser": own.get("macro.growth.consumer_price"),
        "Timeløn": own.get("macro.growth.wages"),
        "Niveau, pct.": None,
        "Outputgab": own.get("macro.gap.output"),
        "Beskæftigelsesgab": own.get("macro.gap.employment"),
        "Nettoledighed": own.get("macro.unemployment"),
        "Tiårig statsrente": own.get("macro.rate.bond"),
        "Niveau, mia. kr.": None,
        "BNP i årets priser": own.get("macro.gdp.nominal"),
        "Samme, Finansministeriet ": data.get(fm, "gdp.nominal"),
    }
    table = {}
    for name, series in rows.items():
        if series is None:
            table[name] = pd.Series(None, index=years, dtype=object)
            continue
        table[name] = series.reindex(years).map(_cell)
    return pd.DataFrame(table).T


def rms(errors: pd.Series) -> float:
    """Typical size of forecast errors."""
    return float((errors**2).mean() ** 0.5)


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


# --- How it is done (the method chapter) ---------------------------------------------------

REVENUE_RULES = {
    "personal": ("Indkomstskat", "Løn, skattepligtige overførsler og private pensioner"),
    "labour_market": ("Arbejdsmarkedsbidrag", "Lønsummen"),
    "vat": ("Moms", "Privatforbruget"),
    "excise": ("Punktafgifter", "Uændret i kroner, fordi de fleste satser er et beløb pr. enhed"),
    "corporate": (
        "Selskabsskat",
        "Vender tilbage til normalt niveau. 30 pct. af afstanden om året",
    ),
    "share": ("Aktieskat", "Som selskabsskatten"),
    "pal": (
        "Pensionsafkastskat",
        "Normalt afkast på 4,5 pct. af pensionsformuen, skat på 15,3 pct.",
    ),
    "land": ("Grundskyld mv.", "Opgjort for indeværende år, derefter fast andel af BNP"),
    "registration": (
        "Registreringsafgift",
        "Fast andel af BNP og den vedtagne stigning for elbiler",
    ),
    "north_sea": ("Nordsøindtægter", "Fast andel af produktionsværdien i Nordsøen"),
    "other_personal": ("Andre skatter på personer", "Fast andel af BNP"),
    "other_indirect": ("Andre afgifter", "Fast andel af BNP"),
    "other_revenue": ("Andre indtægter", "Fast andel af BNP"),
}
EXPENDITURE_RULES = {
    "consumption": ("Offentligt forbrug", "Regeringens plan til 2030, derefter brugere og løn"),
    "transfers.pension": ("Folkepension", "Antal over pensionsalderen og satsregulering"),
    "transfers.disability": (
        "Førtidspension",
        "Antal fra 40 år til pensionsalderen og satsregulering",
    ),
    "transfers.civil_servants": ("Tjenestemandspension", "Satsregulering"),
    "transfers.early_retirement": ("Efterløn", "Satsregulering og 16 pct. færre om året"),
    "transfers.unemployment": ("Dagpenge mv.", "Antal ledige og satsregulering"),
    "transfers.cash": ("Kontanthjælp mv.", "Antal i den arbejdsdygtige alder og satsregulering"),
    "transfers.sickness": ("Syge- og barselsdagpenge", "Antal beskæftigede og satsregulering"),
    "transfers.students": ("SU", "Antal på 18–29 år, satsregulering og 2,5 pct. fald om året"),
    "transfers.children": ("Børneydelser", "Antal børn, satsregulering og 1,2 pct. fald om året"),
    "transfers.housing": ("Boligstøtte", "Befolkningen og satsregulering"),
    "transfers.other": ("Andre overførsler", "Fast andel af BNP"),
    "investment": (
        "Offentlige investeringer",
        "Regeringens plan til 2030, derefter fast andel af BNP",
    ),
    "subsidies": ("Subsidier", "Fast andel af BNP"),
    "abroad": ("Overførsler til udlandet", "Fast andel af BNP"),
    "ukraine": ("Donationer til Ukraine mv.", "Ukrainefondens rammer, som slutter i 2028"),
    "special": ("Specielle budgetposter", "Gennemsnit af tre år og kendte engangsbeløb"),
    "other_households": ("Andre udgifter til husholdninger", "Fast andel af BNP"),
}


def rules(own: Results, side: str, year: int) -> pd.DataFrame:
    """Each item with the rule that carries it forward, and what it comes to."""
    names = {"revenue": REVENUE_RULES, "expenditure": EXPENDITURE_RULES}[side]
    gdp = own.get("macro.gdp.nominal")
    end = int(own.get("balance.actual").index[-1])
    rows = {}
    for key, (name, rule) in names.items():
        amount = own.get(f"{side}.{key}")
        share = 100 * amount / gdp
        rows[name] = {
            "Følger": rule,
            f"Mia. kr. {year}": number(amount[year], 0),
            f"Pct. af BNP {year}": number(share[year]),
            f"Pct. af BNP {end}": number(share[end]),
        }
    return pd.DataFrame(rows).T


def worked_example(own: Results, budget_factor: pd.Series, year: int) -> pd.DataFrame:
    """Every step from the actual to the structural balance, with the numbers used."""
    step = {key: own.get(f"outlook.{key}")[year] for key in STEPS}
    gap = own.get("macro.gap.weighted")[year]
    factor = budget_factor[year]
    basic = factor * gap

    def row(how: str, value: float) -> dict:
        return {"Sådan": how, "Pct. af BNP": number(value, 2)}

    actual = own.get("outlook.step.actual")[year]
    rows = {
        "Faktisk saldo": row("Indtægter minus udgifter", actual),
        "Konjunktur": row(
            f"Gab på {number(gap, 2)} pct. × budgetfaktor på {number(factor, 2)}", -basic
        ),
        "Omregning": row("Fra faktisk til strukturelt BNP", basic - step["step.cyclical"]),
    }
    for item in ITEM_ORDER:
        level, normal = (
            own.get(f"outlook.item.{item}.{kind}")[year] for kind in ("actual", "structural")
        )
        how = f"Ventet {number(level, 2)}, normalt {number(normal, 2)}"
        rows[ITEM_NAMES[item]] = row(how, -step[f"step.{item}"])
    rows["Engangsforhold"] = row("Kendte enkeltstående beløb", -step["step.other"])
    result = own.get("outlook.step.structural")[year]
    rows["Strukturel saldo"] = row("Summen af linjerne ovenfor", result)
    return pd.DataFrame(rows).T


def spending_plan_table(own: Results, plan: pd.DataFrame, years: range) -> pd.DataFrame:
    """The government's plans as entered in the file, by year."""
    end = int(own.get("balance.actual").index[-1])
    shown = [*years, end]
    names = {
        "consumption_growth": ("Vækst i offentligt forbrug, pct.", 1),
        "investment": ("Offentlige investeringer, mia. kr.", 1),
        "defence": ("Forsvar, pct. af BNP (NATO)", 2),
        "ukraine": ("Donationer til Ukraine, mia. kr.", 1),
        "structural_target": ("Mål for strukturel saldo, pct. af BNP", 1),
    }
    rows = {}
    for key, (name, decimals) in names.items():
        given = policy.planned(plan, key)
        rows[name] = [number(given[y], decimals) if y in given.index else "–" for y in shown]
    return pd.DataFrame(rows, index=[str(y) for y in shown]).T


def use_of_services(own: Results):
    """Public spending per person by age, DKK thousand. Services used equally are left out."""
    profiles, weight = use_by_age()
    total = own.get("consumption.known")
    last = int(own.get("own.step.structural").index[-1])
    # Profiles are per thousand people and the total is in DKK billion
    amount = 1000 * profiles.mul(weight) * total[last]
    groups = {
        "Børn og uddannelse": ["day_care", "school", "upper_secondary", "university"],
        "Sygehus og læge": ["hospital", "doctor"],
        "Pleje og handicap": ["nursing", "home", "disability"],
    }
    table = pd.DataFrame({name: amount[parts].sum(axis=1) for name, parts in groups.items()})
    table = table.loc[:95]
    fig = go.Figure()
    _stack(fig, table, table.sum(axis=1), "I alt", 0)
    fig.data = fig.data[:-1]  # 96 circles would hide the columns
    fig.update_layout(bargap=0)
    fig.update_traces(marker={"line": {"width": 0}})
    fig.update_xaxes(title="Alder", dtick=10)
    shown = table.loc[::5]
    shown.index = [f"{age} år" for age in shown.index]
    return fig, shown


def equal_use(own: Results) -> float:
    """Public spending per person on what everyone uses equally, DKK thousand."""
    profiles, weight = use_by_age()
    last = int(own.get("own.step.structural").index[-1])
    total = own.get("consumption.known")[last]
    return float(1000 * profiles["everyone"].iloc[0] * weight["everyone"] * total)


# --- Robustness: the back-test -----------------------------------------------------------

ITEMS_TESTED = {
    "revenue.personal": "Indkomstskat",
    "revenue.labour_market": "Arbejdsmarkedsbidrag",
    "revenue.share": "Aktieskat",
    "revenue.corporate": "Selskabsskat",
    "revenue.pal": "Pensionsafkastskat",
    "revenue.vat": "Moms",
    "revenue.excise": "Punktafgifter",
    "revenue.registration": "Registreringsafgift",
    "revenue.land": "Grundskyld",
    "revenue.other_indirect": "Andre afgifter",
    "revenue.north_sea": "Nordsøindtægter",
    "revenue.other_personal": "Andre personskatter",
    "revenue.other_revenue": "Øvrige indtægter",
    "balance.interest": "Nettorenter",
    "expenditure.transfers.pension": "Folkepension",
    "expenditure.transfers.disability": "Førtidspension",
    "expenditure.transfers.civil_servants": "Tjenestemandspension",
    "expenditure.transfers.early_retirement": "Efterløn",
    "expenditure.transfers.unemployment": "Dagpenge mv.",
    "expenditure.transfers.cash": "Kontanthjælp mv.",
    "expenditure.transfers.sickness": "Sygedagpenge og barsel",
    "expenditure.transfers.students": "SU",
    "expenditure.transfers.children": "Børneydelser",
    "expenditure.transfers.housing": "Boligstøtte",
    "expenditure.transfers.other": "Andre overførsler",
    "expenditure.subsidies": "Subsidier",
    "expenditure.abroad": "Overførsler til udlandet",
    "expenditure.special": "Specielle udgifter",
    "expenditure.other_households": "Andre ydelser til borgere",
}
ECONOMY_TESTED = {
    "gdp_real": "BNP i faste priser",
    "gdp": "BNP i løbende priser",
    "employment": "Beskæftigelse",
    "wages": "Lønsum",
    "consumption": "Privat forbrug",
}
TESTED_BALANCE = "balance.actual"
SMALL = 0.1  # pct. of GDP; smaller average errors are not called systematic
SAME_SIDE = 0.8  # nor are errors that go the same way less often than this


def back_test_errors(test: pd.DataFrame, ahead: int) -> pd.DataFrame:
    """Errors by starting year (rows) and variable, so many years ahead.

    Budget items are in pct. of GDP and count as the effect on the balance: a positive
    error means that we expected a better balance than we got. The economy is in pct.
    """
    chosen = test[test["year"] - test["origin"] == ahead]
    wide = chosen.pivot(index="origin", columns="variable", values=["value", "actual"])
    value, actual = wide["value"], wide["actual"]
    errors = value - actual
    spending = [c for c in errors if c.startswith("expenditure.")]
    errors[spending] *= -1
    levels = list(ECONOMY_TESTED)
    errors[levels] = 100 * (value[levels] / actual[levels] - 1)
    return errors


def back_test_summary(test: pd.DataFrame, ahead: int) -> pd.DataFrame:
    """Average error, typical error and how often the errors have the same sign."""
    errors = back_test_errors(test, ahead)
    chosen = test[test["year"] - test["origin"] == ahead]
    constant = (chosen["constant"] - chosen["actual"]).groupby(chosen["variable"])
    frame = pd.DataFrame(
        {
            "mean": errors.mean(),
            "typical": errors.apply(rms),
            "constant": constant.agg(rms),
            "same": pd.concat([(errors > 0).sum(), (errors < 0).sum()], axis=1).max(axis=1),
            "count": errors.count(),
        }
    )
    one_way = frame["same"] >= SAME_SIDE * frame["count"]
    frame["systematic"] = one_way & (frame["mean"].abs() >= SMALL)
    return frame


def back_test_items(test: pd.DataFrame, ahead: int, shown: int = 14):
    """Average error for the items that matter most, and every single error as a dot."""
    errors = back_test_errors(test, ahead)[list(ITEMS_TESTED)]
    summary = back_test_summary(test, ahead).loc[list(ITEMS_TESTED)]
    order = summary["mean"].abs().sort_values(ascending=False).index[:shown][::-1]
    chosen = summary.loc[order]
    names = [ITEMS_TESTED[i] for i in order]
    fig = go.Figure()
    for flag, name, colour in (
        (True, "Gennemsnit, samme retning næsten hver gang", OWN),
        (False, "Gennemsnit, skiftende retning", PARTS[1]),
    ):
        fig.add_trace(
            go.Bar(
                y=names,
                x=chosen["mean"].where(chosen["systematic"] == flag),
                orientation="h",
                name=name,
                marker={"color": colour},
                hovertemplate="%{y}: %{x:.2f}<extra></extra>",
            )
        )
    points = errors[order].rename(columns=ITEMS_TESTED).stack()
    fig.add_trace(
        go.Scatter(
            y=points.index.get_level_values(1),
            x=points,
            mode="markers",
            name="Hvert startår",
            marker={"color": MUTED, "size": 7, "line": {"color": BOX, "width": 1}},
            customdata=points.index.get_level_values(0),
            hovertemplate="%{y}, start %{customdata}: %{x:.2f}<extra></extra>",
        )
    )
    _layout(fig, 560).update_layout(barmode="overlay", bargap=0.35, hovermode="closest")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=True, zerolinewidth=2)
    fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=names)
    table = errors.rename(columns=ITEMS_TESTED).T.map(lambda v: round(v, 2))
    table.insert(0, "Gennemsnit", summary["mean"].round(2).to_numpy())
    return fig, table.loc[[*names[::-1], *(n for n in table.index if n not in names)]]


def back_test_paths(test: pd.DataFrame, chosen: dict[str, str]):
    """What happened, and what we would have projected from each starting year."""
    fig, table = go.Figure(), {}
    origins = sorted(test["origin"].unique())
    for name, title in chosen.items():
        rows = test[test["variable"] == name]
        actual = rows.groupby("year")["actual"].first()
        first = rows.loc[rows["origin"] == origins[0], "constant"].iloc[0]
        actual = pd.concat([pd.Series({origins[0]: first}), actual])
        for i, origin in enumerate(origins):
            path = rows[rows["origin"] == origin].set_index("year")["value"]
            path = pd.concat([actual.loc[[origin]], path])
            trace = _line(path, "Vores metode fra hvert startår", PARTS[0])
            trace.update(
                line={"width": 1.2},
                opacity=0.75,
                showlegend=i == 0,
                legendgroup=name,
                hovertemplate=f"Start {origin}: %{{y:.1f}} i %{{x}}<extra></extra>",
            )
            fig.add_trace(trace)
        outcome = _line(actual, "Det, der skete", INK)
        outcome.update(line={"width": 3}, hovertemplate="%{x}: %{y:.1f}<extra></extra>")
        fig.add_trace(outcome)
        table[title] = actual
    _menu(fig, list(chosen.values()))
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(range=[origins[0] - 0.3, int(actual.index[-1]) + 0.3])
    return fig, pd.DataFrame(table).rename_axis("year")


def back_test_table(test: pd.DataFrame, ahead: int) -> pd.DataFrame:
    """The systematic errors, largest first, and the simplest alternative."""
    summary = back_test_summary(test, ahead).loc[list(ITEMS_TESTED)]
    summary = summary[summary["systematic"]]
    summary = summary.loc[summary["mean"].abs().sort_values(ascending=False).index]
    rows = {}
    for item, row in summary.iterrows():
        raw = -row["mean"] if item.startswith("expenditure.") else row["mean"]
        rows[ITEMS_TESTED[item]] = {
            "Vi skød": "for højt" if raw > 0 else "for lavt",
            "Samme retning": f"{row['same']:.0f} af {row['count']:.0f}",
            "Virkning på saldoen": number(row["mean"], 2),
            "Typisk fejl": number(row["typical"], 2),
            "Typisk fejl, uændret andel": number(row["constant"], 2),
        }
    return pd.DataFrame(rows).T


def back_test_economy(test: pd.DataFrame, spans: tuple[int, int] = (2, 5)) -> pd.DataFrame:
    table = {}
    for ahead in spans:
        summary = back_test_summary(test, ahead).loc[list(ECONOMY_TESTED)]
        table[f"Gennemsnit, {ahead} år frem"] = summary["mean"].map(number)
        table[f"Typisk, {ahead} år frem"] = summary["typical"].map(number)
    return pd.DataFrame(table).rename(index=ECONOMY_TESTED)
