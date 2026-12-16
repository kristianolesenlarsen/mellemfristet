# Checkpoint, 16 December 2026

Where the project stands, what is missing, and what would improve it most. Goals and task list are in [PROJECT.md](PROJECT.md), methods in [docs/method.md](docs/method.md).

## 1. In short

- **The first complete projection works.** One command takes public data to a Danish report with actual and structural balance to 2035 in three scenarios.
- **14 of 20 tasks are done** (1–4 and 6–15), and task 5 is partly done.
- **The biggest weakness is public revenue.** Ours is constant as a share of GDP from 2027 to 2035, while the Ministry of Finance (FM) and the Economic Councils (DØRS) expect it to rise by about 2 pct. of GDP. We now know which items the difference is in, but not who is right. Until that is settled, our fiscal space and our deficits after 2027 should be read with caution.
- **The project is public as a draft.** The report has not been approved or checked by an expert, and says so.

## 2. Results now

Pct. of GDP. FM and DØRS are their October 2026 projections.

| | 2025 | 2026 | 2027 | 2030 | 2035 |
|---|---|---|---|---|---|
| **Structural balance** | | | | | |
| Ours, planned policy (headline) | 2.2 | 0.7 | −0.5 | −1.0 | −1.7 |
| Ours, neutral policy | 2.2 | 0.7 | 0.9 | 1.2 | 0.8 |
| FM | 1.3 | −0.7 | −0.9 | −0.5 | −0.6 |
| DØRS | 1.8 | −0.9 | −1.0 | −0.2 | 0.0 |
| **Actual balance** | | | | | |
| Ours, planned policy | 2.9 | 1.5 | 0.1 | −0.8 | −1.7 |
| FM | 2.9 | 1.2 | −0.1 | 0.0 | −0.4 |
| DØRS | 2.9 | 1.3 | 0.1 | 0.3 | −0.3 |
| **EMU debt** | | | | | |
| Ours, planned policy | 27.2 | 25.3 | 25.0 | 25.6 | 30.5 |
| FM | 27.2 | 26.8 | 25.1 | 24.7 | 26.2 |

**Fiscal space 2027–2035:** DKK 38 billion (2027 prices) against 104½ at FM. About 27 billion is needed to keep services unchanged as the population changes, and 13 billion to hold defence at 3.5 pct. of GDP. Together that is about 2 billion more than there is room for.

Under planned policy, the structural deficit passes the Budget Law limit of 1 pct. in 2032. It is only just inside the limit in 2030 and 2031.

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

- **Policy can be changed in two files** without touching code: `data/manual/policy_measures.csv` and `data/manual/spending_plan.csv`. The tax reform and the 2027 budget are included, along with six earlier agreements.
- **Defence is an explicit item**: 3.4 pct. of GDP in 2027 and 3.5 permanently from 2030 (NATO definition).
- **Interactive fiscal space figure** with seven sliders that phase in gradually and a box for each agreement, and a figure of the money free for new priorities.
- **Back-test** of the whole chain from 15 earlier years, with a chapter on robustness in the report.
- **Report** in Danish with own layout, the projection first, and colours for each institution taken from its own publications.
- **149 automatic tests**, all passing.

## 4. What is missing

| Task | Content | Size |
|---|---|---|
| 5 (rest) | Oil and gas production, oil price, foreign growth, and a licence check for new sources | M |
| 16 | Uncertainty: ranges around the projection, ranked drivers, and the probability of breaching the Budget Law limit | M |
| 17 (rest) | Historical test: compare our errors with those of FM's old forecasts | M |
| 18 (rest) | Report: ranges in the figures, print check, full review on a phone, and your editing | M |
| 19 | Automatic updating: scheduled run, warnings for overdue manual files, annual checklist | M |
| 20 | First live update, June 2027 data | S |

The stored tables from FM, DØRS and Nationalbanken are not in the public repository. Others can run the projection, but not build the report, without adding them.

## 5. How we can improve it

Ordered by how much we expect each point to matter.

### First

**Act on the back-test.** Run from the years 2010–2020, the method was on average 1.1 pct. of GDP too pessimistic about the balance five years ahead, mostly from the oldest starting years. The rules for corporate tax (−0.8) and share tax (−0.5) were too low every time and did worse than a constant share of GDP. Other personal taxes and subsidies were too high every time, because they have been nearly constant in DKK. Private consumption was also too high every time. Property tax was not too low. Each rule change should be tested the same way before it is used. Details are in docs/method.md section 3.10.

1. **Continue with revenue.** The difference to FM in the change from 2027 to 2035 is now 1.9 pct. of GDP, of which 0.4 is depreciation and has no effect on the balance. On 16 December 2026 we corrected the wage share, added the phase-in of the registration tax on electric cars and other adopted duties, and used the published land tax for 2026. Still open:
   - **Property taxes:** project them from property values and the rules from 2024.
   - **Share tax:** tie it to household share wealth. DØRS has a constant share of GDP, as we do.
   - **Wage share:** FM and DØRS expect it to rise, while our own data put it at its normal level.
   - **Personal tax rule:** worse than a simple constant share five years ahead. Correct the test for past tax reforms, then revise the rule.
2. **Estimate this year's pension yield tax.** We assume a normal return, which puts 2026 about 1.2 pct. of GDP below FM's October figure. Public data on returns could give an own estimate. This affects the actual balance, not the structural.
3. **Improve growth in the short run.** We expect 0.1 pct. in 2027 against FM's 1.8. Our method is no better for output than a ten-year average, so the first two years need better indicators.

### Next

4. **Add uncertainty (task 16).** The back-test gives typical errors that the ranges can be built on. A single line to 2035 suggests more precision than we have. Our own structural balance for a known year typically moves by 0.8 pct. of GDP when later data arrive.
5. **Add a variant with healthier ageing.** Care for old people now comes from the municipal accounts, which raised the pull in 2035 from DKK 17 to 27 billion. We still assume unchanged use at each age.
6. **Treat agreements more carefully.** Check which amounts are before and after tax, and add effects on labour supply as a separate, optional assumption.
7. **Reduce dependence on FM's plan for 2029–2030.** Consumption and investment in those years come from FM's projection. They could be replaced with the adopted expenditure ceilings.
8. **Review the gaps.** They explain 0.6 of the 0.9 points between our structural balance and FM's in 2025. The treatment of pharmaceuticals matters most.

### Operation and presentation

9. **Explain changes between runs.** Split each update into new data, new policy and new method. Task 20 needs this anyway.
10. **Store FM's December 2026 survey as a benchmark.** It covers only a few years and is mentioned in a note now.
11. **Shorten the report.** It has nine chapters, and the method chapter is now long. A two-page version with the main results would suit most readers.
12. **Back up the files that are not on GitHub.** The others' projections (`data/benchmarks/`) and the original files (`data/local/`) exist only on one computer.

## 6. Suggested next step

Revise the rules that the back-test points to (corporate and share tax, other personal taxes and subsidies), then tasks 16 and 19, so everything is ready for the June 2027 data. Long-term projections (fiscal sustainability) have been discussed and are postponed.

## 7. Decisions for you

| Question | Our suggestion |
|---|---|
| Should agreements without final design, such as lower VAT on food, count in the headline scenario? | Yes, while marked as agreed |
| Is planned policy the right headline, or should all three scenarios be shown as equals? | Keep planned policy, since it answers where current plans lead |
