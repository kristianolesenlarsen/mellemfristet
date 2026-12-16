# Mellemfristet

An independent medium-term projection of Danish public finances, based on public data. The key output is the actual and structural balance of general government.

The purpose, method and task list are in [PROJECT.md](PROJECT.md). **Status:** tasks 1–4 and 6–11 are done. The report shows our own structural balance for 2001–2025 and the steps behind it, next to the Ministry of Finance's and the Economic Councils' figures. Of our own projection, employment, growth, wages and prices to 2035 are done. Revenue and expenditure are next.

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
| `docs/method.md` | How the structural balance is calculated, with sources and open questions |
| `config.toml` | Horizon, scenarios and declared exceptions |
| `statbank.toml` | Tables fetched from Statistics Denmark |
| `src/mellemfristet/statbank.py` | Download, stored copies and reading of tables |
| `src/mellemfristet/benchmarks.py` | Import and checks of others' projections |
| `src/mellemfristet/gaps.py` | Structural output and employment, and the gaps |
| `src/mellemfristet/manual.py` | Reading of tax rates, parameters and one-offs kept by hand |
| `src/mellemfristet/labour_force.py` | Structural employment and labour force to 2035 |
| `src/mellemfristet/macro.py` | GDP, wages, prices, interest rates and consumption to 2035 |
| `src/mellemfristet/special_items.py` | Actual and structural level of taxes and other special items |
| `src/mellemfristet/historical.py` | Our structural balance for past years, with variants and real-time test |
| `src/mellemfristet/structural.py` | From actual to structural balance |
| `src/mellemfristet/figures.py` | Figures and tables for the report |
| `src/mellemfristet/layout.py` | Cover, chapters, boxes and numbered exhibits |
| `src/mellemfristet/checks.py` | Accounting checks; a failed check stops the run |
| `src/mellemfristet/store.py` | Labelled series and the independence rule |
| `src/mellemfristet/pipeline.py` | The calculation steps in order |
| `src/mellemfristet/runs.py` | Saving a run |
| `report/` | The Danish report: text (`index.qmd`) and style sheet (`report.css`) |
| `data/raw/` | Dated copies of downloaded data |
| `data/manual/` | Hand-kept one-offs, tax rates and parameters, each with a source |
| `data/benchmarks/` | Others' projections, for comparison only |
| `data/local/` | Original files from others, not under version control |
| `cache/` | Slow intermediate results, rebuilt when needed (about one minute) |
| `runs/` | Output, not under version control |

## Data

`fetch` only downloads tables that have been updated, and keeps the older copies. `run` never goes online; it uses the newest stored copies. Do not edit files in `data/raw/`: a changed file is detected and rejected. Download rules and terms of use are in [PROJECT.md](PROJECT.md), section 4.4.

Source: Statistics Denmark, [StatBank](https://www.statistikbanken.dk), used under its terms of free use with attribution.

### Adding a new projection

1. Download the file yourself from the publication page and save it in `data/local/`.
2. Add the publication to `data/benchmarks/publications.toml`.
3. Ministry of Finance: `uv run mellemfristet import-fm fm-2027-08 data/local/<file>.xlsx`.
4. Type tables that only exist in PDF into `data/benchmarks/transcribed/<id>.csv`. Read them from the page itself, since copying the text scrambles the rows.

The figures are checked for consistency on every run, and a typing error normally stops it. The report always uses the newest publication from each institution.

## Independence rule

Every input is labelled data, parameter, policy or benchmark. A projection step that tries to read a benchmark stops with an error. A temporary exception must be declared with a reason in `config.toml`; everything calculated from it is then marked in the results.
