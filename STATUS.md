# Status and next steps, 16 December 2026

What we know about the projection's weak spots, and the plan to fix them. Background is in [CHECKPOINT.md](CHECKPOINT.md), methods in [docs/method.md](docs/method.md).

## 1. Status

- **The projection is complete and public as a draft.** It runs with one command and covers the actual and structural balance, debt and fiscal space to 2035. No expert has checked it.
- **We have tested it on the past.** The model was run from 15 earlier years with later data hidden. Over five years it was on average 1.1 pct. of GDP too pessimistic about the balance, mostly from the oldest starting years.
- **8 of 29 budget items are biased.** Corporate tax and share tax matter most.
- **No rule has been changed because of the test yet.** Today's figures still contain these biases.

| Planned policy | 2027 | 2030 | 2035 |
|---|---|---|---|
| Structural balance, pct. of GDP | −0.5 | −1.0 | −1.7 |
| Actual balance, pct. of GDP | 0.1 | −0.8 | −1.7 |
| Fiscal space since 2027, DKK billion | – | 23 | 38 |

## 2. What the fixes could mean

Effect on the balance in DKK billion if each rule is replaced by the simplest alternative. These are rough calculations outside the model, not new results.

| Item | Rule today | Simplest alternative | 2030 | 2035 |
|---|---|---|---|---|
| Corporate tax | Falls back to a smoothed level | Constant share of GDP | +13 | +17 |
| Share tax | Falls back to a smoothed level | Constant share of GDP | +3 | +4 |
| Other personal taxes | Grow with GDP | Constant in DKK | −6 | −12 |
| Subsidies | Grow with GDP | Constant in DKK from 2026, plus agreed measures | +5 | +13 |
| **Total** | | | **+16** | **+23** |

The total for 2035 is about 0.5 pct. of GDP.

## 3. Fixing the biased items

### Step 1: Corporate tax

**The problem.** Revenue rose from 1.9 pct. of GDP in 2010 to 3.8 in 2025. The smoothed level lags behind, so our projection fell too low from all 11 starting years. Today the rule takes revenue down to 3.4 pct. in 2035.

**What we found.** No simple rule removes the error in 2010–2020. Before 2010, a constant share of GDP was nearly unbiased, and continuing the trend made things worse. The rise therefore looks like a shift that we should keep, not a trend we should extend.

| Error five years ahead, pct. of GDP | Average | Typical |
|---|---|---|
| Today's rule, 2010–2020 | −0.82 | 0.89 |
| Constant share, 2010–2020 | −0.68 | 0.79 |
| Constant share, 1996–2009 | 0.11 | 0.68 |
| Ten-year trend, 1996–2009 | 0.45 | 0.85 |

**Do this:**

1. Use a constant share of GDP as the new starting point, with tax rates that are already adopted.
2. Split the tax by industry (SELSK3, 1996–2024) to see how much comes from pharmaceuticals, shipping, energy and banks.
3. Let the pharmaceutical part follow the pharmaceutical output we already project, if the split supports it.
4. Decide on the structural level separately. The actual revenue can stay high while part of it counts as temporary.

**Be careful:** FM also expects corporate tax to fall, to 3.1 pct. of GDP in 2035. A constant share would move us further from FM.

### Step 2: Share tax

**The problem.** Revenue rose from 0.7 to 1.5 pct. of GDP, and our projection was too low every time. Today the rule gives 1.4 pct. in 2035.

**What we found.** Unlike corporate tax, the share tax has risen since the 1990s, and continuing part of the trend helps in both periods. This is for tax paid by residents, which is most of it.

| Error five years ahead, pct. of GDP | Average | Typical |
|---|---|---|
| Constant share, 2010–2020 | −0.32 | 0.34 |
| Half the ten-year trend, 2010–2020 | −0.24 | 0.27 |
| Constant share, 1996–2009 | −0.12 | 0.26 |
| Half the ten-year trend, 1996–2009 | −0.04 | 0.24 |

**Do this:**

1. Use half the ten-year trend as the simple rule, and let it fade out so the share cannot rise without limit.
2. Build a better rule from wealth: households' shares times a normal return, the share that is paid out or sold, and the tax rate. Check first that the financial accounts in StatBank go far enough back.
3. Keep the wealth rule only if it beats the simple one in the back-test.
4. Keep tax paid by foreigners on dividends as its own item, following paid dividends (DNVPDKU).

### Step 3: Other personal taxes and subsidies

Change both together, since the errors pull in opposite directions.

- **Other personal taxes** should be constant in DKK. This cuts the average error from 0.37 to 0.08 pct. of GDP.
- **Subsidies** should be constant in DKK plus agreed measures. This cuts the average error from 0.30 to 0.03.
- **Check 2026 first.** Subsidies were 18 pct. higher in the first half of 2026 than the year before. We carry that rise forward to 2035, so we need to know whether it is temporary.

### Step 4: Private consumption and VAT

Consumption was too high every time, by 3.9 pct. on average, because we assume it returns to its average share of the economy. Test keeping the latest share, or a much slower return. VAT was hit less, so check that a lower path for consumption does not make VAT too low.

### Step 5: The smaller items

- **Excise duties** (0.18 too high): constant in DKK has been too high since 2016. Project fuel duties from the number of electric cars, and tobacco from falling sales.
- **Student grants** (0.19 too high): test the number of students instead of a fixed yearly decline.
- **Land tax** (0.12 too high): use the rules from 2024. The test does not support a higher level.
- **North Sea** (0.42 too high): leave it. Revenue is now below 0.1 pct. of GDP.

### How we decide

1. Change one rule at a time and run the back-test again.
2. Keep a change only if the error gets smaller five years ahead and no worse two years ahead.
3. Check on data from before 2010 where they exist. The 11 starting years overlap and are only two or three independent tests.
4. Prefer the simplest rule when results are close. Do not choose a rule because it brings us closer to FM.
5. Show the effect of each change on the balance and fiscal space in the report.

## 4. Everything else

| Priority | What | Why |
|---|---|---|
| 1 | Personal income tax: test against past tax reforms, then revise the rule | Largest tax. No clear bias, but a typical error of 0.7 pct. of GDP after five years |
| 2 | Pension yield tax for the current year from public data on returns | Puts 2026 about 1.2 pct. of GDP below FM. Affects the actual balance only |
| 3 | Uncertainty ranges from the back-test's errors (task 16) | A single line suggests more precision than we have |
| 4 | Better indicators for growth in the first two years | We expect 0.1 pct. in 2027, FM 1.8 |
| 5 | Compare our past errors with FM's (rest of task 17) | Shows whether our errors are large or normal |
| 6 | Review the gaps, especially the treatment of pharmaceuticals | They explain 0.6 of the 0.9 points between us and FM in 2025 |
| 7 | Use the adopted expenditure ceilings for 2029–2030 | Consumption and investment in those years come from FM |
| 8 | Agreements: amounts before and after tax, and optional effects on labour supply | Some amounts may be counted wrongly |
| 9 | A variant with healthier ageing | We assume unchanged use of care at each age |
| 10 | Automatic updating, and an explanation of changes between runs (tasks 19 and 20) | Needed for the June 2027 data |
| 11 | A shorter version of the report | It now has nine chapters |
| 12 | Back up `data/benchmarks/` and `data/local/` | They exist on one computer only |

**Postponed:** projections of house prices, since the test does not point to them, and long-term sustainability.

## 5. Suggested order

1. Steps 1–3 together with new back-test results.
2. Steps 4 and 5.
3. Personal income tax and the pension yield tax.
4. Uncertainty ranges, after the rules have settled.
5. Automatic updating before the June 2027 data.
