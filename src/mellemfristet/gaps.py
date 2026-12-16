"""Structural output and employment, and the gaps to the actual levels (task 7).

Two methods on the same quarterly data from 1990:

* `model`: one common business cycle behind output, employment, hours,
  unemployment and capacity utilisation, separated from smooth trends with the
  Kalman filter. This is the headline method.
* `hp`: a Hodrick-Prescott filter on each series by itself.

Mining and pharmaceuticals are left out of output before the cycle is estimated.
Their output depends on oil fields and foreign factories, not on how busy the
Danish economy is, so their gap is set to zero. See docs/method.md section 3.2.
"""

import hashlib
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels
from statsmodels.tsa.filters.hp_filter import hpfilter
from statsmodels.tsa.statespace.initialization import Initialization
from statsmodels.tsa.statespace.mlemodel import MLEModel
from statsmodels.tsa.statespace.tools import (
    constrain_stationary_univariate,
    unconstrain_stationary_univariate,
)

from mellemfristet.config import ROOT, Config
from mellemfristet.statbank import is_cut_off, load_table
from mellemfristet.store import Store
from mellemfristet.structural import EMPLOYMENT_WEIGHT

SERIES = ["output", "employment", "hours", "unemployment", "capacity"]
TRENDING = SERIES[:4]  # capacity utilisation varies around a constant

# Standard deviation of the quarterly change in each trend's growth, in pct. (TRENDING).
# 0.03 means that yearly trend growth typically shifts by 3/4 pct. point in ten years.
# The data cannot settle this choice, so the others are run as alternatives.
FLEXIBILITY = {
    "medium": (0.03, 0.03, 0.02, 0.02),
    "stiff": (0.02, 0.02, 0.015, 0.01),
    "loose": (0.05, 0.05, 0.03, 0.03),
}
HEADLINE = "medium"
HP_LAMBDA = {"hp": 25_600, "hp_1600": 1_600}  # 25,600 equals 100 on annual data

PANDEMIC = slice("2020Q1", "2021Q2")  # left out when the parameters are estimated
FIRST_CUTOFF = 2005  # first year of the real-time test
PROJECTED_YEARS = 25  # how far ahead the model's own forecast is calculated
CACHE_DIR = ROOT / "cache"
LAST_QUARTER_IN_AUTUMN = 3  # the real-time test uses data up to the third quarter


# --- Data -----------------------------------------------------------------------------


def _table(key: str, columns: list[str], freq: str, **where: str) -> pd.DataFrame:
    """A stored table with periods as rows and the chosen codes as columns."""
    frame = load_table(key)
    for variable, code in where.items():
        frame = frame[frame[variable] == code]
    wide = frame.pivot(index="Tid", columns=columns, values="value")
    periods = [t.replace("K", "Q").replace("M", "-") for t in wide.index]
    wide.index = pd.PeriodIndex(periods, freq=freq)
    return wide.sort_index()


def _quarterly(monthly: pd.Series) -> pd.Series:
    """Quarterly averages of the quarters where all three months are known."""
    groups = monthly.dropna().groupby(monthly.dropna().index.asfreq("Q"))
    return groups.mean()[groups.size() == 3]


def spread_to_quarters(annual: pd.Series, indicator: pd.Series) -> pd.Series:
    """Quarterly series that averages to `annual` and otherwise moves like `indicator`.

    Proportional Denton method: the ratio to the indicator changes as little as
    possible from quarter to quarter. Beyond the last year the ratio is constant.
    """
    n = len(indicator)
    years = [y for y in annual.index if (indicator.index.year == y).sum() == 4]
    if not years:
        raise ValueError("No complete year in common")
    average = np.array([(indicator.index.year == y) / 4 * indicator.to_numpy() for y in years])
    change = np.diff(np.eye(n), axis=0)
    system = np.block([[change.T @ change, average.T], [average, np.zeros((len(years),) * 2)]])
    ratio = np.linalg.solve(system, np.concatenate([np.zeros(n), annual.loc[years]]))[:n]
    return indicator * ratio


def unemployment() -> pd.Series:
    """Net unemployment, pct. of the labour force, chained from four tables."""
    share = {"PERPCT": "L10"}
    old = pd.concat(
        [
            _table("ab611x", ["KAL"], "M", **share)["L3"],
            _table("ab612", ["OMRÅDE"], "M", **share)["000"],
            _table("aus01", ["KAL"], "M", **share)["TOT"],
        ]
    )
    # January to March 2000 was never published seasonally adjusted.
    old = old.reindex(pd.period_range(old.index[0], old.index[-1], freq="M")).interpolate()
    annual = _table("aulaar", ["KØN"], "Y", **share)["TOT"]
    annual.index = annual.index.year
    new = _quarterly(_table("aus07", ["YD"], "M", SAESONFAK="9")["NET"])
    return pd.concat([spread_to_quarters(annual.loc[:2006], _quarterly(old)), new])


def capacity() -> pd.Series:
    """Capacity utilisation in manufacturing, pct.

    The survey asks about the end of the quarter before, so it is moved one back.
    """
    newest = _table("kbi04", ["BRANCHEDB25UDVALG"], "Q")["C"]
    middle = _table("kbi4", ["BRANCHE07"], "Q")["C"]
    oldest = _table("baro4x", ["ERHVERV"], "Q")["2"]
    return newest.combine_first(middle).combine_first(oldest).shift(-1).dropna()


def pharma(quarters: pd.PeriodIndex) -> pd.DataFrame:
    """Quarterly value added in pharmaceuticals, DKK million, current and 2020 prices.

    Only annual figures are published. The production index gives the movement
    within the year, and after the last annual figure.
    """
    new = _quarterly(_table("ipop21", ["BRANCHEDB25UDVALG"], "M")["C21"])
    old = _quarterly(_table("ipop2021", ["BRANCHE07"], "M")["CF"])
    old = old[old.index < new.index[0]] * new.loc["2021"].mean() / old.loc["2021"].mean()
    indicator = pd.concat([old, new]).reindex(quarters).bfill()
    annual = _table("nabp36", ["BRANCHE", "PRISENHED"], "Y", TRANSAKT="B1GD")["VCF"]
    annual.index = annual.index.year
    return pd.DataFrame(
        {
            "nominal": spread_to_quarters(annual["V"] / 4, indicator),
            "real": spread_to_quarters(annual["LAN"] / 4, indicator),
        }
    )


@cache
def quarterly_data() -> pd.DataFrame:
    """The series behind the gaps. Levels are 100 × log, so differences are in pct."""
    accounts = _table("nkbp10", ["BRANCHE", "PRISENHED"], "Q", TRANSAKT="B1GD")
    work = _table("nkbb10", ["SOCIO", "BRANCHE"], "Q")
    drugs = pharma(accounts.index)

    total, mining = accounts["V"], accounts["VB"]
    share = pd.DataFrame(
        {"mining": mining["V"] / total["V"], "pharma": drugs["nominal"] / total["V"]}
    )
    weight = share.rolling(2).mean()  # average of this quarter and the one before
    growth = np.log(
        pd.DataFrame({"mining": mining["LKV"], "pharma": drugs["real"], "total": total["LKV"]})
    ).diff()
    core = (growth["total"] - (weight * growth[["mining", "pharma"]]).sum(axis=1)) / (
        1 - weight.sum(axis=1)
    )
    # Chained volumes cannot be subtracted, so the level follows from the growth rates.
    # It is set so that 2020, the base year, matches the value in current prices. The
    # back-test may end earlier and then uses its last complete year.
    output = core.cumsum()
    year = str(min(2020, output.index[-1].year - 1))
    base = ((1 - share.sum(axis=1)) * total["V"]).loc[year].mean()
    output += np.log(base / np.exp(output.loc[year]).mean())

    heads, hours = work["EMPM_DC", "V"], work["EMPH_DC", "V"]
    return pd.DataFrame(
        {
            "output": 100 * output,
            "employment": 100 * np.log(heads),
            "hours": 100 * np.log(hours / heads),  # 1,000 hours per person and quarter
            "unemployment": unemployment(),
            "capacity": capacity(),
            "core_share": 1 - share.sum(axis=1),
            "pharma_share": share["pharma"],
            "total_output": 100 * np.log(total["LKV"]),
        }
    ).loc[accounts.index]


# --- Method 1: common cycle -------------------------------------------------------------


class CommonCycle(MLEModel):
    """Each series is trend + its share of the common cycle + its own short-term noise.

    The cycle is an AR(2) measured in pct. of output. Employment and unemployment
    may respond up to two quarters later, capacity utilisation earlier. Trends are
    smooth: only their growth rates change at random. States, in order: the cycle now
    and three quarters back, level and growth of the four trends, average capacity
    utilisation, noise in the five series.
    """

    _TREND, _MEAN, _NOISE, _STATES = 4, 12, 13, 18
    _NAMES = [
        *("cycle.ar1", "cycle.ar2", "cycle.log_sd"),
        *("employment.now", "employment.lag2", "hours.now"),
        *("unemployment.now", "unemployment.lag2", "capacity.now", "capacity.lag2"),
        *(f"{s}.noise_ar" for s in SERIES),
        *(f"{s}.noise_log_sd" for s in SERIES),
    ]
    _START = [
        *unconstrain_stationary_univariate(np.array([1.6, -0.67])),
        *(-0.4, 0.2, 0.3, 0.1, -0.1, -0.2, 0.5, -0.2),
        *(0.0, 1.0, 0.0, 1.0, 1.0),
        *(-0.5, -1.0, -0.3, -2.0, 0.0),
    ]

    def __init__(self, data: pd.DataFrame, flexibility: tuple[float, ...]):
        super().__init__(data[SERIES], k_states=self._STATES, k_posdef=10)
        self._growth_sd = np.array(flexibility)
        transition = np.zeros((self._STATES, self._STATES))
        transition[[1, 2, 3], [0, 1, 2]] = 1
        selection = np.zeros((self._STATES, 10))
        selection[0, 0] = 1
        design = np.zeros((5, self._STATES))
        design[0, 0] = 1
        for i in range(4):
            level = self._TREND + 2 * i
            transition[level, [level, level + 1]] = 1
            transition[level + 1, level + 1] = 1
            selection[level + 1, 1 + i] = 1
            design[i, level] = 1
        transition[self._MEAN, self._MEAN] = 1
        design[4, self._MEAN] = 1
        for i in range(5):
            selection[self._NOISE + i, 5 + i] = 1
            design[i, self._NOISE + i] = 1
        self["transition"], self["selection"], self["design"] = transition, selection, design

    @property
    def param_names(self):
        return self._NAMES

    @property
    def start_params(self):
        return np.array(self._START)

    def update(self, params, **kwargs):
        params = super().update(params, **kwargs)
        self["transition", 0, :2] = constrain_stationary_univariate(params[:2])
        self["design", 1, 0], self["design", 1, 2], self["design", 2, 0] = params[3:6]
        self["design", 3, 0], self["design", 3, 2] = params[6:8]
        self["design", 4, 0], self["design", 4, 2] = params[8:10]
        for i, value in enumerate(0.97 / (1 + np.exp(-params[10:15]))):
            self["transition", self._NOISE + i, self._NOISE + i] = value
        sd = np.concatenate([[np.exp(params[2])], self._growth_sd, np.exp(params[15:20])])
        self["state_cov"] = np.diag(sd**2)
        start = Initialization(self._STATES)
        start.set((0, self._TREND), "stationary")
        start.set((self._TREND, self._NOISE), "approximate_diffuse")
        start.set((self._NOISE, self._STATES), "stationary")
        self.ssm.initialization = start


def to_year_end(data: pd.DataFrame, last_year: int | None = None) -> pd.DataFrame:
    """Add empty quarters to the end of the last, or a later, year. The model fills them in."""
    last = pd.Period(year=last_year or data.index[-1].year, quarter=4, freq="Q")
    return data.reindex(pd.period_range(data.index[0], last, freq="Q"))


def estimate(data: pd.DataFrame, flexibility: tuple, start=None) -> pd.Series:
    """Parameters by maximum likelihood, without the pandemic quarters."""
    sample = (data[SERIES] - data[SERIES].mean()).copy()
    sample.loc[PANDEMIC] = np.nan
    result = CommonCycle(sample, flexibility).fit(start, method="lbfgs", maxiter=500, disp=0)
    if not result.mle_retvals["converged"]:
        raise RuntimeError("The estimation of the business cycle model did not converge")
    return pd.Series(np.asarray(result.params), CommonCycle._NAMES)


def common_cycle(
    data: pd.DataFrame, params: pd.Series, flexibility: tuple, last_year: int | None = None
) -> pd.DataFrame:
    """Trends in the same units as the data, to the end of the year or of `last_year`.

    The columns `<series>` hold the trends and `<series>.level` the actual values,
    with the model's own forecast where a quarter is not yet published.
    """
    data = to_year_end(data[SERIES], last_year)
    mean = data.mean()
    model = CommonCycle(data - mean, flexibility)
    states = np.asarray(model.smooth(params.to_numpy()).smoothed_state)
    result = pd.DataFrame(index=data.index)
    fitted = model["design"] @ states
    for i, name in enumerate(TRENDING):
        result[name] = states[CommonCycle._TREND + 2 * i] + mean[name]
        result[f"{name}.level"] = data[name].fillna(
            pd.Series(fitted[i] + mean[name], index=data.index)
        )
    return result


# --- Method 2: Hodrick-Prescott filter --------------------------------------------------


def hp_filter(data: pd.DataFrame, smoothing: float) -> pd.DataFrame:
    """Trends from one filter per series, in the same layout as `common_cycle`."""
    result = {}
    for name in TRENDING:
        series = data[name].dropna()
        result[name] = hpfilter(series, smoothing)[1]
        result[f"{name}.level"] = series
    return pd.DataFrame(result)


# --- Annual results ---------------------------------------------------------------------


def _annual(quarterly: pd.Series, observed: pd.Series) -> pd.Series:
    """Yearly averages of years with at least three published quarters."""
    count = observed.notna().groupby(observed.index.year).sum()
    mean = quarterly.groupby(quarterly.index.year).mean()
    return mean[count[count >= 3].index]


def annual_gaps(trends: pd.DataFrame, data: pd.DataFrame, observed=None) -> pd.DataFrame:
    """Gaps in pct. of the structural level, unemployment in pct. of the labour force.

    `output` is for the whole economy: the gap outside pharmaceuticals and mining
    times the share of the economy that it covers. Years count when enough quarters are
    `observed`, which is the data themselves unless something else is given.
    """
    observed = data if observed is None else observed
    core = 100 * np.expm1((trends["output.level"] - trends["output"]) / 100)
    heads = 100 * np.expm1((trends["employment.level"] - trends["employment"]) / 100)
    share = data["core_share"].reindex(trends.index).ffill()
    gaps = pd.DataFrame(
        {
            "output": _annual(core * share, observed["output"]),
            "output_core": _annual(core, observed["output"]),
            "employment": _annual(heads, observed["employment"]),
            "unemployment": _annual(
                trends["unemployment.level"] - trends["unemployment"], observed["unemployment"]
            ),
        }
    )
    gaps["weighted"] = (
        EMPLOYMENT_WEIGHT * gaps["employment"] + (1 - EMPLOYMENT_WEIGHT) * gaps["output"]
    )
    return gaps


def growth_forecast(known: pd.DataFrame, params: pd.Series) -> pd.Series:
    """Forecasts of growth in output and employment (pct.) one and two years ahead.

    `model` is the common cycle model, `naive` the average of the last ten years.
    """
    year = known.index[-1].year
    path = common_cycle(known, params, FLEXIBILITY[HEADLINE], year + 2)
    result = {}
    for name in ("output", "employment"):
        level = path[f"{name}.level"].groupby(path.index.year).mean()
        for ahead in (1, 2):
            result[f"{name}.model{ahead}"] = level[year + ahead] - level[year + ahead - 1]
        result[f"{name}.naive"] = (level[year] - level[year - 10]) / 10
    return pd.Series(result)


_GAPS = ["output", "output_core", "employment", "unemployment", "weighted"]
REAL_TIME = [  # the columns of `real_time`
    *_GAPS,
    *(f"{name}.hp" for name in _GAPS),
    *(f"{s}.{m}" for s in ("output", "employment") for m in ("model1", "model2", "naive")),
]


def real_time(data: pd.DataFrame, params: pd.Series) -> pd.DataFrame:
    """The gaps for each year as they would have been estimated that same autumn.

    Everything after the third quarter of the year is hidden and the model is estimated
    again. The data themselves are today's, so later revisions of the national accounts
    are not part of the test.
    """
    flexibility = FLEXIBILITY[HEADLINE]
    rows = []
    for year in range(FIRST_CUTOFF, data.index[-1].year + 1):
        known = data.loc[: pd.Period(year=year, quarter=LAST_QUARTER_IN_AUTUMN, freq="Q")]
        then = estimate(known, flexibility, params.to_numpy())
        model = annual_gaps(common_cycle(known, then, flexibility), known).loc[year]
        simple = annual_gaps(hp_filter(known, HP_LAMBDA["hp"]), known).loc[year]
        ahead = growth_forecast(known, then)
        rows.append(pd.concat([model, simple.add_suffix(".hp"), ahead]).rename(year))
    return pd.DataFrame(rows)


def cached_real_time(data: pd.DataFrame, params: pd.Series, folder: Path = CACHE_DIR):
    """`real_time` takes about a minute, so the result is kept until something changes."""
    digest = hashlib.sha256(Path(__file__).read_bytes())
    digest.update(statsmodels.__version__.encode())
    digest.update(data.to_csv().encode())
    path = folder / f"real_time_{digest.hexdigest()[:16]}.csv"
    if not path.exists():
        result = real_time(data, params)
        folder.mkdir(exist_ok=True)
        for old in folder.glob("real_time_*.csv"):
            old.unlink()
        result.to_csv(path, index_label="year", lineterminator="\n")
    return pd.read_csv(path, index_col="year")


@cache
def all_estimates() -> dict[str, pd.DataFrame]:
    """Everything the report needs. Calculated once and shared by the scenarios.

    The back-test only needs the headline, and has no back-test of its own.
    """
    data = quarterly_data()
    chosen = {HEADLINE: FLEXIBILITY[HEADLINE]} if is_cut_off() else FLEXIBILITY
    trends, params = {}, {}
    for name, flexibility in chosen.items():
        params[name] = estimate(data, flexibility)
        trends[name] = common_cycle(data, params[name], flexibility)
    for name, smoothing in HP_LAMBDA.items():
        trends[name] = hp_filter(data, smoothing)
    last_year = data.index[-1].year + PROJECTED_YEARS
    return {
        "ahead": {
            name: common_cycle(data, params[name], flexibility, last_year)
            for name, flexibility in chosen.items()
        },
        "params": pd.DataFrame(params),
        "trends": trends[HEADLINE],
        "gaps": pd.concat({k: annual_gaps(v, data) for k, v in trends.items()}, axis=1),
        "real_time": pd.DataFrame(columns=REAL_TIME)
        if is_cut_off()
        else cached_real_time(data, params[HEADLINE]),
    }


def potential(store: Store, config: Config) -> None:
    """Structural levels and gaps, history only. The projection is in macro.py."""
    data, found = quarterly_data(), all_estimates()
    gaps, trends = found["gaps"], found["trends"]
    units = {
        "output": "Pct. af strukturelt BVT",
        "output_core": "Pct. af strukturelt BVT ekskl. medicinal og råstoffer",
        "employment": "Pct. af strukturel beskæftigelse",
        "unemployment": "Pct. af arbejdsstyrken",
        "weighted": "Pct.",
    }
    for name, unit in units.items():
        store.put(f"gap.{name}", gaps[HEADLINE][name].dropna(), unit)
        every = gaps.xs(name, axis=1, level=1).dropna()
        for alternative in every.columns.drop(HEADLINE):
            store.put(f"gap.{name}.{alternative}", every[alternative], unit)
        store.put(f"gap.{name}.real_time", found["real_time"][name], unit)
        store.put(f"gap.{name}.real_time_hp", found["real_time"][f"{name}.hp"], unit)

    heads = np.exp(trends["employment"] / 100) / 1000
    hours = np.exp(trends["hours"] / 100) * 1000
    output = np.exp(trends["output"] / 100) / 1000
    levels = {
        "employment": (heads, "1.000 personer", "employment"),
        "unemployment": (trends["unemployment"], "Pct. af arbejdsstyrken", "unemployment"),
        "hours": (4 * hours, "Timer pr. beskæftiget pr. år", "hours"),
        "output_core": (4 * output, "Mia. kr., 2020-priser", "output"),
        "productivity": (1000 * output / (heads * hours / 1000), "Kr. pr. time", "output"),
    }
    for name, (series, unit, source) in levels.items():
        store.put(f"structural.{name}", _annual(series, data[source]), unit)
