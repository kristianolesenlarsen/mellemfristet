# Mellemfristet

An independent medium-term projection of Danish public finances, based on public data. The key output is the actual and structural balance of general government.

The purpose, method and task list are in [PROJECT.md](PROJECT.md). **Status:** project setup is done (task 1). There are no results yet.

## Use

Requires [uv](https://docs.astral.sh/uv/) and [Quarto](https://quarto.org).

```
uv sync                              # install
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
| `src/mellemfristet/store.py` | Labelled series and the independence rule |
| `src/mellemfristet/pipeline.py` | The calculation steps in order |
| `src/mellemfristet/runs.py` | Saving a run |
| `report/` | The Danish report (Quarto) |
| `data/raw/` | Dated copies of downloaded data |
| `data/manual/` | Hand-entered inputs, such as one-offs and PDF tables |
| `data/benchmarks/` | Others' projections, for comparison only |
| `runs/` | Output, not under version control |

## Independence rule

Every input is labelled data, parameter, policy or benchmark. A projection step that tries to read a benchmark stops with an error. A temporary exception must be declared with a reason in `config.toml`; everything calculated from it is then marked in the results.
