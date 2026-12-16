# Checkpoint, 16 December 2026

Where the project stands, what is missing, and what would improve it most. Goals and task list are in [PROJECT.md](PROJECT.md), methods in [docs/method.md](docs/method.md).

## 1. In short

- **The first complete projection works.** One command takes public data to a Danish report with actual and structural balance to 2035 in three scenarios.
- **14 of 20 tasks are done** (1–4 and 6–15), and task 5 is partly done.
- **The biggest weakness is public revenue.** Ours falls slightly as a share of GDP, while the Ministry of Finance (FM) and the Economic Councils (DØRS) expect it to rise by about 2 pct. of GDP from 2027 to 2035. We can explain less than half of the difference to FM. Until that is settled, our fiscal space and our deficits after 2027 should be read with caution.
- **The project is public as a draft.** The report has not been approved or checked by an expert, and says so.

## 2. Results now

Pct. of GDP. FM and DØRS are their October 2026 projections.

| | 2025 | 2026 | 2027 | 2030 | 2035 |
|---|---|---|---|---|---|
| **Structural balance** | | | | | |
| Ours, planned policy (headline) | 2.2 | 0.6 | −0.6 | −1.1 | −1.7 |
| Ours, neutral policy | 2.2 | 0.7 | 0.8 | 1.3 | 0.9 |
| FM | 1.3 | −0.7 | −0.9 | −0.5 | −0.6 |
| DØRS | 1.8 | −0.9 | −1.0 | −0.2 | 0.0 |
| **Actual balance** | | | | | |
| Ours, planned policy | 2.9 | 1.4 | 0.0 | −1.0 | −1.7 |
| FM | 2.9 | 1.2 | −0.1 | 0.0 | −0.4 |
| DØRS | 2.9 | 1.3 | 0.1 | 0.3 | −0.3 |
| **EMU debt** | | | | | |
| Ours, planned policy | 27.2 | 25.3 | 25.1 | 26.1 | 31.3 |
| FM | 27.2 | 26.8 | 25.1 | 24.7 | 26.2 |

**Fiscal space 2027–2035:** DKK 32 billion (2027 prices) against 104½ at FM. About 17 billion is needed to keep services unchanged as the population changes, and 14 billion to hold defence at 3.5 pct. of GDP. That leaves about 1 billion.

Under planned policy, the structural deficit passes the Budget Law limit of 1 pct. in 2029.

## 3. What we have done

| Tasks | Result |
|---|---|
| 1, 3 Setup and data | Tables from Statistics Denmark fetched through the official API, with dated copies, checks and a traceable folder per run |
| 2, 6 Method and calculator | Method note with sources. The calculator reproduces FM's structural balance from FM's own figures, apart from rounding |
| 4 Benchmarks | Projections from FM (six vintages with a structural balance), DØRS and Nationalbanken. The code blocks them from being used as input to the projection |
| 7, 8, 9 History | Own gaps and structural balance 2001–2025, with nine variants and a test without later data |
| 10, 11 Economy | Own employment, GDP, wages, prices and interest rate to 2035 |
| 12 Revenue | 13 items, each with a rule, and tests since 2006 for the six main taxes |
| 13 Expenditure | Transfers in 11 groups, investment, subsidies and more, and the demographic pull on services |
| 14 Debt | Interest, debt and net wealth; accounts add up in every year |
| 15 Scenarios | Planned, neutral and target-consistent policy, and fiscal space |

Also in place:

- **Policy can be changed in two files** without touching code: `data/manual/policy_measures.csv` and `data/manual/spending_plan.csv`. The tax reform and the 2027 budget are included, along with three earlier agreements.
- **Defence is an explicit item**: 3.4 pct. of GDP in 2027 and 3.5 permanently from 2030 (NATO definition).
- **Interactive fiscal space figure** with seven sliders and a box for each agreement.
- **Report** in Danish with own layout, the projection first, and colours for each institution taken from its own publications.
- **130 automatic tests**, all passing.

## 4. What is missing

| Task | Content | Size |
|---|---|---|
| 5 (rest) | Oil and gas production, oil price, foreign growth, and a licence check for new sources | M |
| 16 | Uncertainty: ranges around the projection, ranked drivers, and the probability of breaching the Budget Law limit | M |
| 17 | Historical test: run the method on old data and compare with outcomes and FM's forecasts | L |
| 18 (rest) | Report: ranges in the figures, print check, full review on a phone, and your editing | M |
| 19 | Automatic updating: scheduled run, warnings for overdue manual files, annual checklist | M |
| 20 | First live update, June 2027 data | S |

The stored tables from FM, DØRS and Nationalbanken are not in the public repository. Others can run the projection, but not build the report, without adding them.

## 5. How we can improve it

Ordered by how much we expect each point to matter.

### First

1. **Find out why our revenue does not rise.** FM and we differ by 2.4 pct. of GDP in the change from 2027 to 2035, about the whole gap in fiscal space.
   - Personal tax, VAT, corporate tax and pension yield tax explain 0.9. The remaining 1.5 is in items FM does not publish separately.
   - Our own choices to check: excise duties are constant in DKK, and land tax and other revenue keep a constant share of GDP.
   - Go through adopted taxes that start or rise after 2027, such as green taxes, and add any that are missing to the policy file.
   - The rule for personal tax is worse than a simple constant share five years ahead. Correct the test for past tax reforms, then revise the rule.
2. **Estimate this year's pension yield tax.** We assume a normal return, which puts 2026 about 1.2 pct. of GDP below FM's October figure. Public data on returns could give an own estimate. This affects the actual balance, not the structural.
3. **Improve growth in the short run.** We expect 0.1 pct. in 2027 against FM's 1.8. Our method is no better for output than a ten-year average, so the first two years need better indicators.

### Next

4. **Add uncertainty (tasks 16 and 17).** A single line to 2035 suggests more precision than we have. Our own structural balance for a known year typically moves by 0.8 pct. of GDP when later data arrive.
5. **Correct the demographic pull.** Care for old people looks too small in our profiles, because much of it is counted under health. The need in 2035 could be DKK 24–30 billion rather than 17. Municipal accounts could settle it. A variant with healthier ageing would pull the other way.
6. **Treat agreements more carefully.** Check which amounts are before and after tax, and add effects on labour supply as a separate, optional assumption.
7. **Reduce dependence on FM's plan for 2029–2030.** Consumption and investment in those years come from FM's projection. They could be replaced with the adopted expenditure ceilings.
8. **Review the gaps.** They explain 0.6 of the 0.9 points between our structural balance and FM's in 2025. The treatment of pharmaceuticals matters most.

### Operation and presentation

9. **Explain changes between runs.** Split each update into new data, new policy and new method. Task 20 needs this anyway.
10. **Store FM's December 2026 survey as a benchmark.** It covers only a few years and is mentioned in a note now.
11. **Shorten the report.** It has eight chapters, and the method chapter is now long. A two-page version with the main results would suit most readers.
12. **Back up the files that are not on GitHub.** The others' projections (`data/benchmarks/`) and the original files (`data/local/`) exist only on one computer.

## 6. Suggested next step

Point 1 before task 16. It is more useful to correct the revenue path than to put a range around one we doubt. After that: task 16, task 17 and task 19, so everything is ready for the June 2027 data.

## 7. Decisions for you

| Question | Our suggestion |
|---|---|
| Should agreements without final design, such as lower VAT on food, count in the headline scenario? | Yes, while marked as agreed |
| Is planned policy the right headline, or should all three scenarios be shown as equals? | Keep planned policy, since it answers where current plans lead |
