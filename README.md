# Mellemfristet

An independent medium-term projection of Danish public finances, based on public data. The key output is the actual and structural balance of general government.

The purpose, method and task list are in [PROJECT.md](PROJECT.md). **Status:** project setup and data from Statistics Denmark are done (tasks 1 and 3). There are no results yet.

## Use

Requires [uv](https://docs.astral.sh/uv/) and [Quarto](https://quarto.org).

```
uv sync                              # install
uv run mellemfristet fetch           # download updated tables from Statistics Denmark
uv run mellemfristet run             # run the projection and build the report
uv run mellemfristet run --no-report # projection only
uv run pytest                        # tests
uv run ruff check                    # code style
```

Each run is saved in its own folder under `runs/` with inputs, results, settings, a manifest and the report. Open `report/index.html` in that folder. All runs are drafts until approved.

## Structure

| Path | Content |
|---|---|
| `config.toml` | Horizon, scenarios and declared exceptions |
| `statbank.toml` | Tables fetched from Statistics Denmark |
| `src/mellemfristet/statbank.py` | Download, stored copies and reading of tables |
| `src/mellemfristet/checks.py` | Accounting checks; a failed check stops the run |
| `src/mellemfristet/store.py` | Labelled series and the independence rule |
| `src/mellemfristet/pipeline.py` | The calculation steps in order |
| `src/mellemfristet/runs.py` | Saving a run |
| `report/` | The Danish report (Quarto) |
| `data/raw/` | Dated copies of downloaded data |
| `data/manual/` | Hand-entered inputs, such as one-offs and PDF tables |
| `data/benchmarks/` | Others' projections, for comparison only |
| `runs/` | Output, not under version control |

## Data

`fetch` only downloads tables that have been updated, and keeps the older copies. `run` never goes online; it uses the newest stored copies. Do not edit files in `data/raw/`: a changed file is detected and rejected. Download rules and terms of use are in [PROJECT.md](PROJECT.md), section 4.4.

Source: Statistics Denmark, [StatBank](https://www.statistikbanken.dk), used under its terms of free use with attribution.

## Independence rule

Every input is labelled data, parameter, policy or benchmark. A projection step that tries to read a benchmark stops with an error. A temporary exception must be declared with a reason in `config.toml`; everything calculated from it is then marked in the results.
