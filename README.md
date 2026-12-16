# Mellemfristet

> [!WARNING]
> **This project is 100% vibe coded and 100% untested.** An AI assistant (Claude) wrote the code, the method notes and the report from a person's instructions. No expert has checked the method, the code or the results.
>
> The repository does have automatic tests, but the same AI wrote them. They show that the code does what the AI intended, not that the figures are right. There are also known weaknesses, listed in [CHECKPOINT.md](CHECKPOINT.md).
>
> **Do not use the figures for decisions, journalism or research.** For official projections, go to [Finansministeriet](https://fm.dk), [De Økonomiske Råd](https://dors.dk) or [Nationalbanken](https://www.nationalbanken.dk). This project has no connection to any of them.

An independent medium-term projection of Danish public finances, based on public data. The key output is the actual and structural balance of general government.

The purpose, method and task list are in [PROJECT.md](PROJECT.md). **Status:** tasks 1–4 and 6–15 are done: the projection runs to 2035 in three scenarios, with revenue, expenditure, debt, structural balance and fiscal space. See [CHECKPOINT.md](CHECKPOINT.md) for what is missing.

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

## Web page

The latest report (in Danish) is at <https://kristianolesenlarsen.github.io/mellemfristet/>. GitHub Pages serves it from `docs/index.html`. To update it:

```
uv run mellemfristet run             # 1. make a new report and read it
uv run mellemfristet publish         # 2. copy the newest report to docs/index.html
```

Then commit and push. `publish` only copies a file; nothing is online until you push.

## Structure

| Path | Content |
|---|---|
| `docs/index.html` | The published report (a copy, do not edit) |
| `docs/method.md` | How the structural balance is calculated, with sources and open questions |
| `config.toml` | Horizon, scenarios and declared exceptions |
| `statbank.toml` | Tables fetched from Statistics Denmark |
| `src/mellemfristet/statbank.py` | Download, stored copies and reading of tables |
| `src/mellemfristet/benchmarks.py` | Import and checks of others' projections |
| `src/mellemfristet/gaps.py` | Structural output and employment, and the gaps |
| `src/mellemfristet/manual.py` | Reading of tax rates, parameters and one-offs kept by hand |
| `src/mellemfristet/labour_force.py` | Structural employment and labour force to 2035 |
| `src/mellemfristet/macro.py` | GDP, wages, prices, interest rates and consumption to 2035 |
| `src/mellemfristet/policy.py` | Agreed measures and the spending plan |
| `src/mellemfristet/expenditure.py` | Public expenditure and the demographic pull |
| `src/mellemfristet/revenue.py` | Public revenue by tax |
| `src/mellemfristet/balance.py` | Interest, debt, wealth and the actual balance |
| `src/mellemfristet/outlook.py` | Scenarios, projected structural balance and fiscal space |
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
| `data/manual/` | Hand-kept policy measures, spending plan, one-offs, tax rates and parameters, each with a source |
| `data/benchmarks/` | List of others' projections used for comparison. The figures themselves are not included, see below |
| `data/local/` | Original files from others, not under version control |
| `cache/` | Slow intermediate results, rebuilt when needed (about one minute) |
| `runs/` | Output, not under version control |

## Data

`fetch` only downloads tables that have been updated, and keeps the older copies. `run` never goes online; it uses the newest stored copies. Do not edit files in `data/raw/`: a changed file is detected and rejected. Download rules and terms of use are in [PROJECT.md](PROJECT.md), section 4.4.

Source: Statistics Denmark, [StatBank](https://www.statistikbanken.dk), used under its terms of free use with attribution.

### Changing the assumed policy

1. Open `data/manual/policy_measures.csv`. Change an amount, set `active` to `no`, or add a row. Amounts are DKK million, and plus improves the balance.
2. Growth in public consumption, investment and the government's targets are in `data/manual/spending_plan.csv`.
3. Run `uv run mellemfristet run`. A spelling mistake stops the run with an explanation.

Columns and allowed values are explained in [docs/method.md](docs/method.md), section 3.5. To try out changes without a new run, use the sliders under the fiscal space figure in the report.

### Others' projections

The report compares our results with Finansministeriet, De Økonomiske Råd and Nationalbanken. Their tables are not in this repository, because we found no terms that clearly allow us to share copies. Without them:

- `uv run mellemfristet run` still makes the whole projection and saves the results, but no report.
- Tests that need the tables are skipped.

The publications, with links, are listed in `data/benchmarks/publications.toml`. Both folders with figures, `imported/` and `transcribed/`, are kept out of Git.

### Adding a new projection

1. Download the file yourself from the publication page and save it in `data/local/`.
2. Add the publication to `data/benchmarks/publications.toml`.
3. Ministry of Finance: `uv run mellemfristet import-fm fm-2027-08 data/local/<file>.xlsx`.
4. Type tables that only exist in PDF into `data/benchmarks/transcribed/<id>.csv`. Read them from the page itself, since copying the text scrambles the rows.

The figures are checked for consistency on every run, and a typing error normally stops it. The report always uses the newest publication from each institution.

## Independence rule

Every input is labelled data, parameter, policy or benchmark. A projection step that tries to read a benchmark stops with an error. A temporary exception must be declared with a reason in `config.toml`; everything calculated from it is then marked in the results.
