"""Fetch and store tables from Statistics Denmark's open API.

Terms (https://www.dst.dk/da/presse/kildeangivelse): free use with attribution,
equivalent to CC BY 4.0. The API (https://www.dst.dk/da/Statistik/hjaelp-til-
statistikbanken/api) needs no key and is meant for programmatic access.

A table is only downloaded when its `updated` time has changed since the last
stored copy. Responses are treated as untrusted: only one host over https, a size
limit, and the content must match the table's own description before it is saved.
"""

import csv
import hashlib
import io
import json
import math
import re
import time
import tomllib
import urllib.error
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from mellemfristet.config import ROOT

API = "https://api.statbank.dk/v1"
LICENCE = "Danmarks Statistik, fri brug med kildeangivelse (svarer til CC BY 4.0)"
RAW_DIR = ROOT / "data" / "raw" / "statbank"
SPEC_FILE = ROOT / "statbank.toml"

PAUSE_SECONDS = 1.0
ATTEMPTS = 3
# Our own limit. The API caps ordinary formats at 1 million cells, but not the bulk
# format used here, which it offers for larger extracts.
MAX_CELLS = 2_000_000
MAX_BYTES = 100_000_000
MISSING = {"..", ".", "...", "…"}


class StatbankError(Exception):
    """The API could not deliver a table we are willing to store."""


@dataclass(frozen=True)
class TableSpec:
    key: str
    table: str | None = None
    pattern: str | None = None
    select: dict[str, list[str]] = field(default_factory=dict)
    inputs: bool = False
    first_year: int | None = None

    def __post_init__(self):
        if (self.table is None) == (self.pattern is None):
            raise ValueError(f"{self.key}: give either `table` or `pattern`")


def load_specs(path: Path = SPEC_FILE) -> list[TableSpec]:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    return [TableSpec(key=key, **values) for key, values in raw.items()]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise StatbankError(f"Unexpected redirect to {newurl}")


class Client:
    """Minimal, patient client: one request at a time with a pause in between."""

    def __init__(self, pause: float = PAUSE_SECONDS):
        self._pause = pause
        self._opener = urllib.request.build_opener(_NoRedirect)

    def _request(self, path: str, body: dict | None = None) -> bytes:
        data = None if body is None else json.dumps(body).encode()
        headers = {"Content-Type": "application/json"} if data else {}
        for attempt in range(1, ATTEMPTS + 1):
            time.sleep(self._pause)
            request = urllib.request.Request(f"{API}/{path}", data=data, headers=headers)
            try:
                with self._opener.open(request, timeout=120) as response:
                    content = response.read(MAX_BYTES + 1)
            except urllib.error.HTTPError as error:
                # Only temporary refusals are retried, and we wait as long as asked.
                if error.code not in (429, 502, 503, 504) or attempt == ATTEMPTS:
                    detail = error.read(500).decode("utf-8", "replace")
                    raise StatbankError(f"{path}: HTTP {error.code} {detail}") from error
                wait = error.headers.get("Retry-After", "")
                time.sleep(min(int(wait), 300) if wait.isdigit() else 10 * attempt)
            except OSError as error:  # connection problems and timeouts
                if attempt == ATTEMPTS:
                    raise StatbankError(f"{path}: {error}") from error
                time.sleep(10 * attempt)
            else:
                if len(content) > MAX_BYTES:
                    raise StatbankError(f"{path}: response is larger than {MAX_BYTES} bytes")
                return content
        raise AssertionError("unreachable")

    def tables(self) -> list[dict]:
        return json.loads(self._request("tables?lang=da&format=JSON"))

    def info(self, table: str) -> dict:
        return json.loads(self._request(f"tableinfo/{table}?lang=da&format=JSON"))

    def data(self, query: dict) -> bytes:
        return self._request("data", query)


def resolve_table(spec: TableSpec, tables: list[dict]) -> str:
    """Return the table code, choosing the newest when the code changes yearly."""
    if spec.table:
        return spec.table
    codes = sorted(t["id"] for t in tables if re.fullmatch(spec.pattern, t["id"]))
    if not codes:
        raise StatbankError(f"{spec.key}: no active table matches {spec.pattern}")
    return codes[-1]


def build_query(table: str, spec: TableSpec, info: dict) -> dict:
    """Ask for all codes, or the selected ones, for every variable in the table."""
    available = {v["id"]: {x["id"] for x in v["values"]} for v in info["variables"]}
    for variable, codes in spec.select.items():
        if not set(codes) <= available.get(variable, set()):
            raise StatbankError(f"{table}: {variable}={codes} no longer exists")
    counts = [len(spec.select.get(v, codes)) for v, codes in available.items()]
    cells = math.prod(counts) * (len(counts) + 1)
    if cells > MAX_CELLS:
        raise StatbankError(f"{table}: {cells} cells requested; select fewer codes")
    return {
        "table": table,
        "format": "BULK",
        "lang": "da",
        "valuePresentation": "Code",
        "variables": [{"code": v, "values": spec.select.get(v, ["*"])} for v in available],
    }


def parse_data(content: bytes, spec: TableSpec, info: dict) -> list[list[str]]:
    """Check the response against the table description and return sorted rows."""
    table = info["id"]
    try:
        rows = list(csv.reader(io.StringIO(content.decode("utf-8-sig")), delimiter=";"))
    except UnicodeDecodeError as error:
        raise StatbankError(f"{table}: response is not text") from error
    variables = info["variables"]
    expected = [v["id"].upper() for v in variables] + ["INDHOLD"]
    if not rows or [name.upper() for name in rows[0]] != expected:
        raise StatbankError(f"{table}: unexpected columns {rows[0] if rows else 'none'}")
    if len(rows) == 1:
        raise StatbankError(f"{table}: no data")
    allowed = [set(spec.select.get(v["id"]) or (x["id"] for x in v["values"])) for v in variables]
    seen = set()
    for row in rows[1:]:
        key = tuple(row[:-1])
        if len(row) != len(expected) or any(
            c not in ok for c, ok in zip(key, allowed, strict=True)
        ):
            raise StatbankError(f"{table}: unexpected row {row}")
        if key in seen:
            raise StatbankError(f"{table}: repeated row {row}")
        seen.add(key)
        if row[-1] not in MISSING and not re.fullmatch(r"-?\d+(,\d+)?", row[-1]):
            raise StatbankError(f"{table}: not a number: {row}")
    # The API does not guarantee an order for bulk extracts.
    return [[v["id"] for v in variables] + ["INDHOLD"], *sorted(rows[1:])]


def fetch(spec: TableSpec, client: Client, tables: list[dict], raw_dir: Path = RAW_DIR):
    """Store the table if it is new. Returns the metadata path and whether it is new."""
    table = resolve_table(spec, tables)
    info = client.info(table)
    query = build_query(table, spec, info)
    if info["suppressedDataValue"] != "0":
        raise StatbankError(f"{table}: omitted cells no longer mean zero")
    stamp = datetime.fromisoformat(info["updated"]).strftime("%Y-%m-%dT%H%M")
    meta_path = raw_dir / spec.key / f"{stamp}_{table}.json"
    data_path = meta_path.with_suffix(".csv")
    if meta_path.exists() and json.loads(meta_path.read_text("utf-8"))["query"] == query:
        return meta_path, False

    rows = parse_data(client.data(query), spec, info)
    buffer = io.StringIO()
    csv.writer(buffer, delimiter=";", lineterminator="\n").writerows(rows)
    content = buffer.getvalue().encode()
    meta = {
        "table": table,
        "title": info["text"],
        "unit": info["unit"],
        "updated": info["updated"],
        "retrieved": datetime.now(UTC).isoformat(timespec="seconds"),
        "source": f"https://www.statistikbanken.dk/{table}",
        "licence": LICENCE,
        "note": "Rows are sorted after download; values are unchanged. Omitted cells are zero.",
        "sha256": hashlib.sha256(content).hexdigest(),
        "query": query,
        "footnote": info.get("footnote"),
        "variables": {
            v["id"]: {"text": v["text"], "values": {x["id"]: x["text"] for x in v["values"]}}
            for v in info["variables"]
        },
    }
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.write_bytes(content)
    meta_path.write_bytes((json.dumps(meta, indent=1, ensure_ascii=False) + "\n").encode())
    return meta_path, True


def latest(key: str, raw_dir: Path = RAW_DIR) -> dict:
    """Metadata for the newest stored copy of a table."""
    paths = sorted((raw_dir / key).glob("*.json"))
    if not paths:
        raise FileNotFoundError(f"No stored copy of {key!r}. Run `mellemfristet fetch` first.")
    return json.loads(paths[-1].read_text("utf-8")) | {"path": paths[-1].with_suffix(".csv")}


def _add_omitted_zeros(frame: pd.DataFrame, meta: dict) -> pd.DataFrame:
    """Bulk extracts leave out cells that are 0 in the ordinary formats.

    They are only filled in for periods (and versions) that have data at all. An
    old version without figures for a later year must not appear to say zero.
    """
    names = list(meta["variables"])
    requested = {v["code"]: v["values"] for v in meta["query"]["variables"]}
    codes = {
        name: list(meta["variables"][name]["values"])
        if requested[name] == ["*"]
        else requested[name]
        for name in names
    }
    present = [name for name in names if name in ("VERSION", "Tid")]
    grid = frame[present].drop_duplicates()
    for name in names:
        if name not in present:
            grid = grid.merge(pd.DataFrame({name: codes[name]}), how="cross")
    full = grid.merge(frame, on=names, how="left", indicator="found")
    full.loc[full.pop("found") == "left_only", "value"] = 0.0
    return full.sort_values(names, ignore_index=True)[[*names, "value"]]


@dataclass(frozen=True)
class Cutoff:
    """What `load_table` hides while the back-test pretends to be in an earlier year."""

    years: int  # how far back
    whole: frozenset[str] = frozenset()  # tables that are shown in full
    replaced: dict[str, pd.DataFrame] = field(default_factory=dict)

    def apply(self, key: str, frame: pd.DataFrame) -> pd.DataFrame:
        """Each table ends `years` before its own end, so it keeps its publication lag."""
        frame = self.replaced.get(key, frame).copy()
        if key in self.whole:
            return frame
        newest = frame["Tid"].max()
        last = str(int(newest[:4]) - self.years) + newest[4:]
        return frame[frame["Tid"] <= last].reset_index(drop=True)


_cutoff: Cutoff | None = None


def is_cut_off() -> bool:
    return _cutoff is not None


@contextmanager
def cut_off(cutoff: Cutoff):
    """Every table read inside the block is cut off. Used by backtest.py only."""
    global _cutoff
    before, _cutoff = _cutoff, cutoff
    try:
        yield
    finally:
        _cutoff = before


def load_table(key: str, raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Newest stored copy: one column per variable (codes as text) and `value`."""
    meta = latest(key, raw_dir)
    content = meta["path"].read_bytes()
    if hashlib.sha256(content).hexdigest() != meta["sha256"]:
        raise StatbankError(f"{meta['path']} has been changed since it was downloaded")
    frame = pd.read_csv(io.BytesIO(content), sep=";", dtype=str, keep_default_na=False)
    value = frame.pop("INDHOLD")
    frame["value"] = pd.to_numeric(value.where(~value.isin(MISSING)).str.replace(",", "."))
    frame = _add_omitted_zeros(frame, meta)
    return frame if _cutoff is None else _cutoff.apply(key, frame)


def load_inputs(specs: list[TableSpec], raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Annual series in the common input format, for tables marked `inputs`."""
    from mellemfristet.store import INPUT_COLUMNS, Label, empty_inputs

    tables = []
    for spec in specs:
        if not spec.inputs:
            continue
        meta = latest(spec.key, raw_dir)
        frame = load_table(spec.key, raw_dir).dropna(subset="value")
        if spec.first_year:
            frame = frame[frame["Tid"].astype(int) >= spec.first_year]
        named = [
            c for c in frame.columns[:-1] if c != "Tid" and len(spec.select.get(c, ["", ""])) > 1
        ]
        units = meta["variables"].get("PRISENHED", {}).get("values", {})
        tables.append(
            pd.DataFrame(
                {
                    "variable": spec.key + "." + frame[named].agg(".".join, axis=1),
                    "year": frame["Tid"].astype(int),
                    "value": frame["value"],
                    "unit": frame["PRISENHED"].map(units) if units else meta["unit"],
                    "label": str(Label.DATA),
                    "source": f"{meta['source']} ({meta['updated'][:10]})",
                }
            )
        )
    if not tables:
        return empty_inputs()
    return pd.concat(tables, ignore_index=True)[INPUT_COLUMNS]
