# How the structural balance is calculated

This note documents how the Ministry of Finance (FM) and the Economic Councils (DØRS) calculate the structural balance, and what we do for each line. It follows the lines of FM's table 1.A.1 (October 2026). Reviewed 16 December 2026.

Source codes such as [M17] are listed at the end. Uncertain points are numbered Q1–Q18 and collected in section 7. "Our choice" is a proposal until the task in question is done.

## 1. Summary

- **FM publishes the structure but not a full recipe.** Definitions, gap models and averaging rules are documented. The smoothing of corporate and share tax, the structural registration tax and the exact content of some items are not.
- **The 2017 note is superseded** for corporate tax and share tax (2019, then 2025), registration tax (2019, then yearly estimates) and the gap models (2020).
- **The calculation itself can be reproduced.** With one term that is easy to miss (section 2), it agrees with every line of FM's four latest tables, apart from rounding.
- **Our own structural balance** for 2001–2025 is in section 4a: 2.2 pct. of GDP in 2025, against 1.3 at FM and 1.8 at DØRS.
- **Our projection** to 2035 is in sections 3.3–3.10.
- **The main unknowns** are the gaps (section 3.2) and the smoothing parameter for corporate and share tax (Q1).

| Line | Structural level at FM | Status | Our data |
|---|---|---|---|
| 1 Actual balance | – | – | OFF3 |
| 2 Cyclical correction | Budget factor × weighted gap, plus conversion to structural GDP | Documented; parameters from 2015 | Own gaps (section 3.2) |
| 3 Corporate tax excl. North Sea | HP trend on history and projection | Principle only | SKAT 1.2 less 1.2.05 |
| 4 Registration tax | Estimate from car sales and tax rules | Result only | SKAT 5.3.02, BIL5 |
| 5 Share tax | HP trend on history and projection | Principle only | PSKAT1, DNVPDKU (Q2) |
| 6 Pension yield tax | Smoothed wealth × 4½ pct. × 15.3 pct. | Documented | PENFOR20, NASF |
| 7 North Sea | Seven-year average, then fixed for ceiling years | Documented | SKAT 1.2.05, OFF3 2.6 (Q7) |
| 8 Net interest and dividends | Seven-year centred average | Documented | OFF3 |
| 9 Special budget items | Seven-year centred average excl. one-offs | Content partly documented | OFF3 |
| 10 Other corrections | Listed one-offs | Listed, amounts rounded | By hand |

## 2. The calculation

All items are either *special* (lines 3–9, each with its own structural level) or *ordinary* (everything else, corrected by the gap).

For year *t*, let *B* be the actual balance and *Xᵢ* the special items in pct. of actual GDP, *Xᵢ\** the structural levels in pct. of structural GDP, *K* the other corrections (line 10), and *r* the percentage by which actual GDP exceeds structural GDP, as a fraction. Then:

```
ordinary items   O  = B − Σ Xᵢ
weighted gap     G  = 0.60 × employment gap + 0.40 × output gap
line 2           C  = budget factor × G − O × r
lines 3–9        Dᵢ = Xᵢ − Xᵢ*
line 11          S  = B − C − Σ Dᵢ − K
```

**The term −O × r is the conversion from actual to structural GDP.** FM mentions it only in a table note [F26]. Ordinary items are a deficit of about 5–7 pct. of GDP, because the special items are a large net revenue. In a boom the term therefore adds to the correction: about 0.07 pct. of GDP at an output gap of 1 pct.

The formula for *C* is our reading of that note. We tested it on the three FM tables we hold (18 year-columns), allowing for rounding in every input:

| Version of line 2 | Columns it can explain |
|---|---|
| Budget factor × gap only | 14 of 18 |
| With conversion, *r* = nominal GDP / structural GDP in the data sheet | 17 of 18 |
| With conversion, *r* = output gap | **18 of 18** |

**Our choice:** include the conversion and use the output gap for *r*. The choice of *r* matters by less than 0.05 pct. of GDP (Q3).

**The method changed in May 2025.** The 2023 and 2024 projections print the formula [F23], [F24]: *0.4 × output gap + 0.6 × employment gap*, times the budget factor, times *1 − output gap/100*. Ordinary items were not converted. That formula fits the 2024 table, while the one above fits all tables from May 2025. Structural balances from before and after the change are therefore not fully comparable; at an output gap of 1 pct. the difference is about 0.08 pct. of GDP.

### Test of the calculator (task 6)

`structural.py` implements the formula. We ran it on FM's own rounded figures in the tables from May 2025, August 2025, August 2026 and October 2026 (21 year-columns). The May 2025 table was not used when choosing the formula.

| Test | Result |
|---|---|
| Columns where unrounded figures exist that match *every* published line | **21 of 21** (17 without the conversion) |
| Line 2, largest error | 0.07 pct. of GDP |
| Structural balance, typical error (RMS) | 0.13, against 0.12 expected from rounding alone |
| Structural balance, largest error | 0.26 |
| Structural balance, average error | 0.01 |

The errors in the structural balance come from adding up some 17 rounded inputs. They will not be there when we use our own unrounded figures.

## 3. Line 2: cyclical correction

### 3.1 Weights and budget factor

| Parameter | Value | Source |
|---|---|---|
| Weight on employment gap (heads) | 0.60 | [M15], [M17] |
| Weight on output gap (real GVA) | 0.40 | [M15], [M17] |
| Budget factor, 2015 estimate | 0.77 | [M15] |
| Budget factor, recent tables | 0.71 (2025, December 2026 estimate), 0.70 (2026–29), 0.71 (2030, 2035) | [F25], [F26], Økonomisk Redegørelse December 2026 |

**Origin.** FM simulated two stylised business cycles over 24 years in the ADAM model and regressed the cyclical budget effect on the two gaps. The coefficients were 0.30 (output) and 0.47 (employment). Their sum is the budget factor and their shares are the weights.

**Still in use?** FM printed the weights in its tables in 2023 and 2024 [F23], [F24]. Later tables show only the result, which is consistent with 60/40, though rounding would allow any employment weight from 0.50 to 0.71 (Q4). DØRS documents the same weights and says it uses FM's budget factor [D16].

**Changes over time.** The factor varies because each item's sensitivity is multiplied by its share of GDP that year. FM published these sensitivities [M15, table 2]:

| Item | Share of GDP | Sensitivity | Contribution |
|---|---|---|---|
| Personal income taxes | 18.5 | 1.39 | 0.26 |
| Property value tax | 0.7 | 2.00 | 0.01 |
| Labour market contribution | 4.5 | 2.02 | 0.09 |
| Other direct taxes | 3.1 | 0.71 | 0.02 |
| Excise duties | 4.1 | 1.01 | 0.04 |
| VAT | 10.2 | 2.00 | 0.20 |
| Other indirect taxes | 2.3 | 0.93 | 0.02 |
| Compulsory social contributions | 0.1 | 0.95 | 0.00 |
| Unemployment benefits | −0.9 | −15.4 | 0.14 |
| Transfers to people in activation | −0.5 | −15.4 | 0.07 |
| Holiday benefits | 0.0 | −5.73 | 0.00 |
| Sickness benefits | −0.7 | 0.72 | −0.01 |
| Social assistance | −1.0 | −2.64 | 0.03 |
| Other transfers | −15.4 | 0.06 | −0.01 |
| Public consumption | −23.0 | 0.77 | −0.18 |
| Public investment | −3.9 | 0.35 | −0.01 |
| Wage subsidies | −0.6 | −13.8 | 0.09 |
| Other subsidies | −1.7 | 0.37 | −0.01 |
| **Total** | | | **0.77** |

Expenditure shares are negative. For unemployment-related items FM keeps the share fixed over time, since lower structural unemployment does not make the cyclical swings smaller.

**Our choice:** weights 0.60/0.40 and the budget factor FM has published for each year: 0.77 to 2019, 0.75 in 2020, 0.74 in 2021–24 and 0.73 in 2025. For the projection 0.70 is planned. All are labelled *parameter*. Sensitivity range 0.65–0.77. Recalculating the factor from the table with current shares is a possible refinement.

### 3.2 The gaps

FM estimates three linked models with the Kalman filter on quarterly data [G20]. Lower-case letters are logs, * is the structural level and ᶜ is the gap.

**Step 1: gross unemployment gap (μᶜ)**, from a wage Phillips curve with capacity utilisation (CU) as a leading indicator:

```
Δwₜ − Δpₜ = α₁ + α₂(Δwₜ₋₁ − Δpₜ₋₁) + α₃(Δpᵉₜ − Δpₜ) + β₁μᶜₜ + ε
μᶜₜ = λ₁μᶜₜ₋₁ + λ₂μᶜₜ₋₂ + λcu·CUₜ₋₁ + ε        Δμ*ₜ = ρΔμ*ₜ₋₁ + ε*
```

α₁ 0.006, α₂ 0.505, α₃ 0.706, β₁ −0.412, ρ 0.931, λ₁ 1.672, λ₂ −0.730, λcu −0.009 (not significant). Expected inflation is the growth in HP-filtered prices. The standard deviation of the structural shock is fixed at 0.20 of that of the gap shock.

**Net unemployment gap** = gross gap − activation gap, where the activation gap comes from an HP filter on the share of unemployed in activation.

**Step 2: labour force gap (uaᶜ)**, for participation at ages 15–64, standardised for demographics and adjusted for breaks in RAS in 2002 and 2008:

```
ua*ₜ = ua*ₜ₋₁ − Δstrukturₜ + ε          uaᶜₜ = −(USᶜₜ + aᶜₜ + rᶜₜ)
rᶜₜ = 0.752·rᶜₜ₋₁ + 0.018·μᶜₜ₋₄ − 0.212·Δbₜ₋₂ + ε
```

*struktur* is the share on early retirement, disability pension and similar schemes. USᶜ and aᶜ are the gaps in students and people in activation outside the labour force, *r* is the rest and *b* the employment rate. Student gap: USᶜₜ = 0.749·USᶜₜ₋₁ + 0.083·μᶜₜ₋₂.

**Employment gap** = labour force gap − net unemployment gap, in heads.

**Step 3: output gap (yᶜ)**, for real GVA excluding raw materials, with the actual capital stock treated as structural:

```
yᶜₜ = fᶜₜ + α·qᶜₜ                     (f = TFP, q = employment, α = wage share)
qᶜₜ = 1.613·qᶜₜ₋₁ − 0.702·qᶜₜ₋₂ + 0.084·yᶜₜ₋₂ + ε
CUₜ = 0.745·CUₜ₋₁ + 0.821·fᶜₜ + ε     fᶜₜ = 1.624·fᶜₜ₋₁ − 0.736·fᶜₜ₋₂ + ε
```

Cyclical variation in working hours is not modelled and ends up in the TFP gap.

**DØRS** calculates its own gaps in a different way, which it calls a main reason for getting a different structural balance than FM [D16].

**Our choice (task 7), in `gaps.py`:** a simpler model with the same idea, estimated on quarterly data from 1990. FM's coefficients and gaps are not inputs.

```
series(t) = smooth trend(t) + loading × common cycle + short-term noise
```

- **Five series:** output, employment (heads), hours per person, net unemployment and capacity utilisation in manufacturing. They share one AR(2) cycle. Employment and unemployment may respond two quarters later. The gap is the actual value minus the trend.
- **Output** is real GVA excluding mining and pharmaceuticals. Pharmaceuticals rose from 1.5 pct. of GVA in 2000 to about 10 pct. in 2025 with only 1.5 pct. of hours worked. Both industries get a gap of zero, so the output gap for the whole economy is the core gap times the core's share of GVA (88 pct. in 2026). Pharmaceutical GVA is only published annually. The production index gives the movement within the year and after the last annual figure.
- **Not separated:** merchanting and processing in other industries, because no quarterly figures are published by industry.
- **Trends** can only change their growth rate gradually. The size of those changes is our choice, see below.
- **The pandemic** (2020Q1–2021Q2) is left out when parameters are estimated, but the gaps are calculated for it.
- **Second method:** a Hodrick-Prescott filter on each series (λ = 25,600, equal to 100 on annual data; and 1,600).

**Parameters.** The cycle has coefficients 1.83 and −0.85 (FM: 1.67 and −0.73 for unemployment). A 1 pct. higher cycle raises employment by 1.0 pct. and lowers unemployment by 0.6 points, mostly two quarters later. Hours per person show no link to the cycle.

**How smooth the trends should be is a judgement.** The three settings fit almost equally well (log-likelihood −742.8, −744.9 and −742.4 for medium, stiff and loose). Letting the data decide fits a little better (−736.8 with four more parameters), but gives an almost straight employment trend and an employment gap of −4 to −5 pct. in 2012–2015. We use the middle setting and show the others as a range. We had seen FM's gaps when choosing. The loose setting comes closer to FM in the 2010s, so closeness to FM was not the criterion.

#### Results (data of November 2026)

| Weighted gap, pct. | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|
| Ours | −0.2 | −2.7 | −0.2 | 0.9 | 0.2 | 0.1 | 0.4 | 1.0 |
| FM, October 2026 | 0.0 | −1.5 | 0.9 | 1.7 | 1.4 | 1.3 | 1.2 | 1.1 |

**Real-time test.** The model is estimated again for every year from 2005 with data to the third quarter only. The table shows the typical (RMS) change from that estimate to today's, 2005–2023:

| Pct. points | Our model | HP filter |
|---|---|---|
| Output gap | 1.0 | 1.6 |
| Employment gap | 0.7 | 1.7 |
| Weighted gap | 0.8 | 1.5 |

With a budget factor of 0.70, 0.8 in the weighted gap is about **0.5 pct. of GDP in the structural balance**. The largest change is 1.4 points (2010). The test uses today's data, so it leaves out revisions of the national accounts and understates the uncertainty. FM's own gaps have also changed: its weighted estimate for 2023 was 1.4 points higher in August 2023 than in October 2026.

**Independent check on wages.** The model does not use wages. In 1992–2019, a 1 pct. higher employment gap went with 0.3 points higher growth in hourly wage costs (t = 3.4). Over 2000–2019 the correlation with wage growth is the same as for FM's employment gap (0.7).

#### Why we differ from FM and DØRS

The gaps follow FM's closely in 2000–2026 (correlation 0.92 for output, 0.96 for employment) but are on average 0.3 points lower.

| Period | Difference, output / employment | Explanation |
|---|---|---|
| 2000–2008 | +0.3 / +0.3 | Small |
| 2013–2018 | −0.9 / −0.6 | Our trends are smooth through the crisis, so more of the weakness counts as cyclical. The HP filter gives gaps *above* FM's in the same years, so the level depends on method |
| 2019–2021 | −0.2 / −1.3 | Our structural employment rises by 65,000 in 2018–2020, FM's by 16,000 |
| 2022–2026 | −0.9 / −0.7 | Excluding pharmaceuticals, output fell in 2022 and 2023. In 2026 the difference in the weighted gap is only 0.1 |

- **Pharmaceuticals.** With total GVA instead, the 2026 output gap would be 2.5 rather than 1.6, and the 2021 gap −0.3 rather than 1.9. We do not know how FM treats this in its current estimates (Q8).
- **Structural employment.** FM builds it from participation, demographics and reforms. For the past we only use a smooth trend (section 3.3). This probably explains part of the employment difference, but we have not tested it.
- **DØRS** does not state its gaps in the tables we hold, only the resulting cyclical correction: 0.3 pct. of GDP in 2025 and 0.6 in 2026. Our weighted gap times 0.70 gives 0.3 and 0.7. FM has 0.8 for 2026.

### 3.3 Structural employment to 2035

`labour_force.py` (task 10). FM builds employment from a register of the population by age, sex, origin and source of income, with education and reforms added from separate estimates. We use a simpler version with public tables:

```
employment = Σ people(age, sex, origin) × employment rate(age, sex, origin)
structural employment(t) = level in 2026 from section 3.2 × employment(t) / employment(2026)
```

- **People:** the official projection FRDK126. Statistics Denmark makes it with DREAM, and it is labelled *data*.
- **Rates:** employment at the end of November 2025, by single year of age (RAS210), scaled to the rate of each origin in its age group (RAS201).
- **Pension age:** 67 today, 68 from 2030 (born 1963–66) and 69 from 2035 (born 1967–70). When a cohort's pension age rises by one year, rates at ages 61–70 move one year.
- **Participation at ages 16–59:** the yearly change in each group's rate since 2019, corrected for our employment gap, continues but shrinks by a fifth each year. 2019 is used because 2020 was a pandemic year.
- **Labour force:** structural employment divided by one minus structural unemployment, which stays at its latest level (3.1 pct., net).

**Tests**

| Assumption | Test | Result |
|---|---|---|
| Pension age moves rates one for one | Employment by age in 2025 (pension age 67) against 2018 (65) | The two-year rise moved rates at ages 65–68 by 1.8–2.5 years. At 65, 51 pct. worked in 2025, against 52 pct. of those aged 63 in 2018 |
| Participation keeps rising for a while | Seven overlapping five-year forecasts ending in 2019–2025, ages 16–59, with the population known | Typical error 2.3 pct., against 2.7 with constant rates. Both were too low in every window, by 1.9 and 2.5 pct. on average |

The second test is weak evidence: the windows overlap, there is a jump in the statistics in 2021, and 2022 brought many refugees from Ukraine. An error of 2 pct. equals about 65,000 people, as much as the whole projected rise.

**Results, change from 2026 in thousands**

| | 2030 | 2035 |
|---|---|---|
| Population size and age | −28 | −52 |
| Higher pension age | +30 | +74 |
| Higher participation | +26 | +38 |
| **Ours** | **+28** | **+60** |
| FM, October 2026 | +38 | +61 |
| Variants: constant participation / half pension effect / slower fading | +2 / +13 / +38 | +22 / +26 / +86 |

**Compared with FM**

- **The rise to 2035 is almost the same.** We had seen FM's figures before choosing. The choice between constant and rising participation was made on the test above, but with constant rates we would have been 39,000 below FM.
- **The content differs.** FM names reforms, education, the pension age and foreign labour, and finds the population effect neutral. We have no separate effect of education or of reforms other than the pension age.
- **FM rises faster at first** (+16 in 2027, ours +6). The official projection has a fall in the population during 2027, which holds us back.
- **The level differs by about 4 pct.** Ours is 3.26 million in 2026, FM's 3.13. The actual figures differ by as much, so it is a matter of who is counted. Only changes are compared.

**Not done:** the gaps in section 3.2 still use a smooth trend for employment and not the population by age. Employment by single year of age is only published from 2008.

### 3.4 Macro path to 2035

`macro.py` (task 11). Output is set by supply and the business cycle. Public demand, exports and investment are not modelled, so the path does not depend on the policy scenario.

| Variable | Rule | Basis |
|---|---|---|
| Gaps | Forecast of the cycle model in section 3.2, which fades by itself | Parameters estimated from 1990 |
| Structural employment | Section 3.3 | – |
| Hours per person, productivity | From the latest trend growth (−0.2 and 0.85 pct.) towards the 2000–2025 average (−0.23 and 0.93). A fifth of the distance closes each year | Speed is our choice |
| Pharmaceuticals | Grows like the rest of the economy from the latest quarter, also in prices | Our choice; variants ±5 points a year |
| Mining | Constant volume | Placeholder until task 12 |
| GDP | Grows like value added (core, pharmaceuticals, mining), weighted with the year before | – |
| Hourly wages | 2.0 + productivity + 0.35 × employment gap | 1994–2025: constant 1.96, gap 0.34 (t = 3.3) |
| Prices (core value added) | 2.0 + 0.2 × employment gap + 0.22 × (wage share − average) | 1996–2025 without 2020–23: 1.75, 0.24 (t = 3.2), 0.22 (t = 2.1) |
| Consumer prices | Core prices − 0.24 | Average difference 2000–2025 |
| Private consumption | Share of core value added returns to its 2000–2025 average, 12 pct. of the distance a year | Estimated 1995–2025 |
| Ten-year bond yield | Latest month | See tests |

**Wage share.** Wages and value added both leave out pharmaceuticals and mining. Until 16 December 2026 all wages were compared with value added outside the two industries. As pharmaceutical wages grew, that put the 2025 wage share 1.0 points above its average instead of 0.3, and pushed wages and income tax down to 2035. The correction raises revenue in 2035 by about 0.1 pct. of GDP.

The constants in wages and prices are set to 2.0, the ECB's inflation target, and not to the estimates. With 2020–23 included, the price equation explains almost nothing (R² 0.07), because prices then followed energy and freight.

**The latest year.** 2026 has three published quarters. The fourth uses the cycle model for core output and the rates of the first projected year for the rest.

**Tests**

| Forecast, typical (RMS) error in growth, points | Our model | Average of the last ten years |
|---|---|---|
| Core output, one year ahead | 2.2 | 2.4 |
| Core output, two years ahead | 2.4 | 2.3 |
| Employment, one year ahead | 1.1 | 1.7 |
| Employment, two years ahead | 1.6 | 1.7 |

- Forecasts made with data to the third quarter of 2005–2025, with parameters estimated again each year but today's revised data. The trend is the model's own and not the labour force projection, so the test covers the cycle more than the full method.
- **For output the model is barely better than a simple average, and worse two years ahead.** Its output forecasts were on average 0.4 and 0.7 points too high. The low growth in 2027 is therefore neither confirmed nor ruled out by the test.
- Interest rate: yields in the two following years were off by 0.55 and 0.98 points when the latest month was used, against 0.72 and 1.09 with the last 12 months.

**Results (data of November 2026)**

| | 2026 | 2027 | 2028 | 2030 | 2035 |
|---|---|---|---|---|---|
| Real GDP growth | 4.0 | 0.1 | 0.3 | 0.8 | 0.8 |
| FM, October 2026 | 3.7 | 1.8 | 1.5 | 1.2 | 1.3 |
| Nationalbanken, September 2026 | 4.0 | 2.3 | 2.0 | – | – |
| Weighted gap | 1.0 | 0.7 | 0.5 | 0.1 | 0.0 |
| FM | 1.1 | 1.0 | 0.8 | 0.5 | 0.4 |
| Hourly wages | 2.3 | 3.1 | 3.1 | 3.0 | 2.9 |
| FM | 3.5 | 3.2 | 3.2 | 3.5 | 3.1 |
| Nominal GDP, DKK billion | 3,222 | 3,305 | 3,395 | 3,614 | 4,205 |
| FM | 3,187 | 3,309 | 3,426 | 3,644 | 4,282 |

**Compared with FM.** Average growth 2027–2035 is 0.7 pct. a year against 1.4:

- **The cycle.** Our output gap falls from 1.6 to 0, FM's from 1.0 to 0.3. This costs us about 0.1 point a year more on average, and most of it comes in 2027 and 2028.
- **Output per worker** grows by 0.7 pct. a year with us. FM has hourly productivity growth of about 1.1 pct. and no visible fall in hours. This is the larger part.
- **Employment** adds about the same.
- **Nominal GDP** ends only 1.8 pct. below FM's, because we start higher in 2026 and have higher price growth.

The choices were made on the tests and averages above, but we had seen FM's figures. The price rule was changed once while building the model: a first version let prices alone restore the wage share, which gave consumer price growth of 3.5 pct. in 2027 and had no support in the data.

**Variants.** Productivity ±0.3 points, pharmaceuticals ±5 points, constant participation, and the two other trend settings from section 3.2. Real GDP in 2035 is between 4 pct. lower and 6 pct. higher than in the main path.

**Consensus test.** In the two first years our growth is replaced by the average of FM's and Nationalbanken's. The extra growth is treated as permanent productivity, since neither institution expects larger gaps than ours. It raises the level of GDP by 3.4 pct. in 2035. The step is a comparison step, so nothing in the projection can read it.

### 3.5 Assumed policy

Two files in `data/manual` hold all policy assumptions. A person edits them and runs `uv run mellemfristet run`; no code changes are needed. Each run keeps a copy.

**`policy_measures.csv`**: one row per measure, effect on the balance in DKK million (plus improves the balance).

| Column | Meaning |
|---|---|
| `active` | `yes` or `no`. Set to `no` to drop a measure but keep the row |
| `item` | Tax or expenditure item. Unknown names stop the run |
| `handling` | `add`: added to the rule for the item. `in_plan`: public consumption that is already part of the spending plan; shown but not added |
| `price_year` | Price level of the amounts |
| years | Effect per year. The last year is carried on as a constant share of GDP |

Only changes compared with the latest observed year are added, so a measure already visible in the accounts is not counted twice (`policy.effect`).

**`spending_plan.csv`**: real growth in public consumption and public investment to 2030, defence spending in pct. of GDP (NATO definition), donations to Ukraine, and the targets for the structural balance. The last value for defence is carried on.

Included now: the tax reform of November 2026, the budgets for 2026 and 2027, the last step of the 2023 income tax reform, the agreed frame for lower VAT on food from 2028, and what is still being phased in of the 2022 green tax reform, the 2024 diesel agreement and the passenger tax on flights. Sources are in the files.

**Independence.** The spending plan for 2027–2030 comes from the Ministry of Finance, because it is the government's own plan. It carries the label *policy*. The figures for 2029–2030 are derived from the fiscal space FM publishes, so in those two years the headline scenario partly reflects FM's own view of what there is room for. Scenario C uses the investment figures but solves consumption itself, and scenario B uses neither.

**Limits.** The effects are the authorities' own, after clawback and behaviour where the agreement says so. We have not tested them, and no effect on labour supply is added. The benefit increases in the 2027 budget are entered as stated in the agreement, and our model then also taxes them.

### 3.6 Public expenditure

`expenditure.py` (task 13). The latest accounts are moved to the current year with the published quarters. Afterwards:

| Item | Rule |
|---|---|
| Transfers, 10 groups | People in the relevant ages (pension age included) × wages two years earlier × a yearly drift for three groups |
| Other transfers, subsidies, transfers abroad | Constant share of GDP, plus agreed measures |
| Investment | Spending plan to 2030 (A and C), then a constant share of GDP |
| Ukraine | Spending plan |
| Special budget items | Average share of the latest three years, plus known one-offs |
| Public consumption | Set by the scenario (section 3.9) |

The drift is the 2015–2025 average: early retirement −16, students −2.5 and child benefits −1.2 pct. a year.

**Demographic pull.** Each service gets a profile of use by age (hospitals, doctors, nursing homes, home care, day care, education), weighted with public consumption by function. With unchanged use at each age, the need rises by 4.2 pct. from 2026 to 2035. We do not assume that people become healthier with age, so the pull may be too high.

**Care for old people (Q17, settled).** OFF25 has only DKK 12 billion under old age (10.2). The municipal accounts (REGK31, functions 53026–53029, 53031 and 53036) show DKK 60 billion net in 2025, of which nursing homes are 30. The health accounts (SHA1) show the same size and that nursing homes are part of 7.3. We therefore take nursing homes out of 7.3 and the home care not in 10.2 out of 7.1–7.2. The split between these is our interpretation. The total is unchanged. The pull in 2035 rises from DKK 17 to 27 billion.

**Defence** (`defence.py`). The government's goal is 3.5 pct. of GDP by NATO's definition, permanently from 2030. The path is 3.50 (2026), 3.41, 3.44, 3.47 and 3.50 (2030), from DK2035 (February 2026), figure 1.1. The October 2026 projection builds on the 2027 finance bill, which keeps large defence reserves and books them as public consumption.

| Step | Rule | Basis |
|---|---|---|
| Definition | NATO's figure is 0.2 pct. of GDP above the accounts (OFF25, function 2) | Average 2021–2022 |
| Delay | The extra distance in 2025 (1.0) closes in equal steps to zero in 2027 | FM books the reserves as consumption from 2027. Our interpretation |
| Investment | Same share of GDP as in 2025 (0.3) | Our choice; FM has not published a split |
| Support abroad | Ukraine rows in the spending plan | – |
| Public consumption | The rest: DKK 41 billion in 2025, 88 in 2027, 108 in 2030 | – |

- **To 2030 nothing is added.** The plan for total consumption and investment already includes the lift. The split only shows how much of it defence takes.
- **After 2030** defence keeps its share of GDP, and the rest of consumption follows the demographic pull and wages. Without this rule, defence would follow population and wages, which gives almost the same level: the balance in 2035 changes by 0.02 pct. of GDP.
- **Fiscal space:** defence takes DKK 11 billion in 2030 and 14 in 2035, in 2027 prices. If less is delivered in 2027 than assumed, more of the lift comes later and the claim is larger.
- **Sensitivity in the report:** the slider for defence changes the claim on fiscal space, phased in from 2028 to 2030. It does not change fiscal space itself.

**Test.** Typical error one year ahead, pct.: pensions 1.8, disability 3.7, civil servants 1.7, early retirement 9.8, unemployment 5.6, cash benefits 4.9, sickness 5.1, students 4.4, children 2.2, housing 1.6.

### 3.7 Public revenue

`revenue.py` (task 12).

| Item | Base |
|---|---|
| Personal tax | Wages after labour market contribution, taxable transfers and private pensions |
| Labour market contribution | Wages |
| VAT | Private consumption |
| Excise duties | Constant in DKK, since most are set per unit |
| Corporate and share tax | Return to the normal level; 70 pct. of the distance is left after a year |
| Pension yield tax | Normal return on pension wealth (section 4, line 6), also in the current year |
| Registration tax | Constant share of GDP, plus the phase-in for electric cars |
| Land tax | Published total for the current year (EJDSK1), then a constant share of GDP |
| Other taxes and revenue | Constant share of GDP |
| North Sea | Constant share of mining output |

For personal tax, labour market contribution and VAT, the current year is the average of the rule and the published quarters.

**Quarterly figures we do not use.** In OFF12K, the quarters for corporate tax, pension yield tax, land tax and social contributions are an assumed yearly figure split evenly. They are somebody's forecast rather than an observation.

**Test since 2006.** Typical error in pct. of GDP when the base is known, against a constant share of GDP:

| | Rule, 1 year | Share, 1 year | Rule, 5 years | Share, 5 years |
|---|---|---|---|---|
| Personal tax | 0.36 | 0.48 | 1.00 | 0.72 |
| Labour market contribution | 0.06 | 0.12 | 0.10 | 0.17 |
| VAT | 0.19 | 0.18 | 0.42 | 0.43 |
| Excise duties | 0.13 | 0.17 | 0.28 | 0.58 |
| Corporate tax | 0.39 | 0.45 | 0.60 | 0.81 |
| Share tax | 0.16 | 0.18 | 0.30 | 0.35 |

The rule for personal tax is worse than the simple alternative five years ahead. Past tax reforms are part of the error.

**Adopted changes in duties.**

- **Electric cars** pay 40 pct. of the registration tax in 2025 and 2026, and 100 from 2036. One step of 8 points is worth DKK 825 million a year after behaviour (Skatteministeriet, bill L 105, November 2026). An estimate from the year before was twice as high, since fewer cars are now above the tax-free limit. The steps of 4 points from 2032 are set to a fifth of that, which follows from the average effect in the same ministry's method note. The delay to 2028 is a measure in the policy file.
- **Green tax reform, diesel, lorries and flights** are in the policy file as changes from 2025.
- **Left out:** the tax on emissions from livestock (DKK 0.4 billion in 2030, paid back as support until 2031) and income from the new EU quotas for fuel, where we have found no amount to use.

**Depreciation** is part of both revenue and expenditure and does not affect the balance. It is 5 pct. of the public capital stock (NASK), which grows with planned investment.

**Tested and rejected**

- *A drift in private pensions per person.* Adjusted for wages, pensions at given ages have not risen since 2010 (0.1 pct. a year). A drift based on the last ten years would have doubled the error ten years ahead.
- *Splitting the VAT base.* Only 54 pct. of VAT falls on private consumption; the rest falls on investment, public purchases and exempt industries. Splitting the base would move VAT very little to 2035, because faster growth in public purchases is offset by slower growth in the rest.

**The back-test** (section 3.10) shows that the rules for corporate and share tax have given too little every time.

**Remaining difference (Q16).** Change in primary revenue 2027–2035, pct. of GDP:

| | Ours | FM | Comment |
|---|---|---|---|
| Income tax and labour market contribution | −0.2 | 0.4 | FM expects a rising wage share. Ours is already slightly above its average |
| Excise and registration tax | 0.1 | 0.4 | Both keep excise constant in DKK |
| Share tax | 0.0 | 0.3 | DØRS also has a constant share of GDP |
| Property taxes | 0.0 | 0.3 | We have no projection of property values or of the rules from 2024 |
| VAT | 0.1 | 0.3 | Higher private consumption at FM |
| Pension yield tax | 0.0 | 0.2 | DØRS is also constant from 2029 |
| Corporate tax | −0.2 | −0.7 | |
| Other | 0.0 | 0.0 | |
| Depreciation | 0.3 | 0.7 | No effect on the balance |
| **Total** | **0.0** | **1.9** | |

FM's figures have one decimal, so each row is uncertain by about 0.1. This is still the main reason our fiscal space is smaller than FM's. Changes were only made where our own data or adopted law supported them, but we had seen FM's figures.

### 3.8 Interest, debt and wealth

`balance.py` (task 14). Interest is calculated on the stocks at the beginning of the year.

- **Debt:** EMU debt rises with the deficit and with new lending. An eighth of it gets the current bond yield each year.
- **Loans** grow with GDP and are financed with debt. **Shares** keep their share of GDP through higher prices. **Deposits and bonds** are constant in DKK.
- **Net wealth** changes with the balance and with gains on shares.

Tests check in every year that revenue minus expenditure plus net interest equals the balance, and that debt and wealth follow from it.

### 3.9 Scenarios and fiscal space

`outlook.py` (task 15).

| Scenario | Public consumption |
|---|---|
| A `planned` (headline) | Spending plan to 2030, then the demographic pull and wages, with defence at 3.5 pct. of GDP |
| B `neutral` | The demographic pull and wages from 2027; no plan for investment or defence, so the NATO goal is not met |
| C `target` | As A to 2027, then solved so the structural balance is −0.5 pct. in 2030 and −0.6 in 2035, with straight lines between |

**Fiscal space** is the growth in public consumption since 2027 in scenario C, in 2027 prices, which is FM's definition.

**Free money** is fiscal space less what demographics and defence need. It is a level compared with 2027, so a permanent measure must fit in every year. Services per user are held constant in fixed prices; if they follow prosperity, less is left.

**Sensitivity.** The model is run again for each assumption, with the target path kept fixed. Changes start in 2028 and grow in a straight line (`policy.phase_in`). Effect in DKK billion:

| Change | Full effect from | 2028 | 2030 | 2035 |
|---|---|---|---|---|
| Target 0.1 pct. of GDP weaker | 2035 | +0.4 | +1.2 | +3.2 |
| Productivity growth +0.1 points | Every year | +0.7 | +1.7 | +3.0 |
| 10,000 more in employment | 2035 | +0.4 | +1.3 | +3.2 |
| Tax cut of DKK 1 billion a year | 2030 | −0.3 | −1.0 | −1.0 |
| Public investment +0.1 pct. of GDP | 2030 | −1.1 | −3.3 | −3.4 |
| Bond yield +0.5 points | 2030 | −0.4 | −0.9 | −2.4 |

The report scales and adds these effects. With five large changes at the same time this is about DKK 1 billion from a full run (tested).

### 3.10 Back-test

`backtest.py` (part of task 17). The same steps are run as if it were an earlier autumn, for each year 2010–2024 as the latest year with accounts, and compared with the outcome to 2025. Results are in `back_test.csv` in each run and in the report's chapter on robustness.

**How later data are hidden.** Every table is read through `statbank.load_table`. Inside `statbank.cut_off`, each table ends as many years earlier as the test goes back, so publication lags are as today. Some tables are shown in full because they only link series or spread public consumption on ages, which is not tested. We checked that changing their later values does not change the projection, and that a test with no cutoff gives the normal path.

**Given as they turned out:** population by age (FOLK1A; old projections are not in StatBank), public consumption, public investment and donations to Ukraine. Origin is split with the employment statistics.

**Not given:** legislation after the starting year. Tax rates stay at the level of the starting year, and no measures from the policy file are used.

**Taken out as known one-offs:** tax on pension savings (2009, 2013–2015), tax on frozen holiday pay (2020–2021) and aid to firms during the pandemic.

**Differences from the headline method:** the trend in participation uses fewer than six years before 2014, because the statistics start in 2008. The drift in early retirement, student grants and child benefits is calculated from the ten years known at the time; for today it gives −15.9, −2.7 and −0.9 pct. against −16.0, −2.5 and −1.2 in the code.

**Results five years ahead** (11 starting years, 2010–2020, pct. of GDP, effect on the balance, so minus means that we were too pessimistic). An error is called systematic when it has the same sign in at least 80 pct. of the cases and averages at least 0.1.

| Item | Average | Same sign | Typical error | Constant share of GDP |
|---|---|---|---|---|
| Corporate tax | −0.82 | 11 of 11 | 0.89 | 0.79 |
| Share tax | −0.47 | 11 of 11 | 0.48 | 0.40 |
| North Sea | 0.42 | 11 of 11 | 0.57 | 0.73 |
| Other personal taxes | 0.37 | 11 of 11 | 0.38 | 0.38 |
| Subsidies | −0.30 | 11 of 11 | 0.32 | 0.37 |
| Student grants | −0.19 | 11 of 11 | 0.20 | 0.16 |
| Excise duties | 0.18 | 9 of 11 | 0.32 | 0.72 |
| Land tax | 0.12 | 9 of 11 | 0.20 | 0.21 |
| **Balance** | **−1.09** | 9 of 11 | 1.73 | |

Real GDP and employment show no bias on average (0.1 and −0.2 pct.). Private consumption was 3.9 pct. too high on average, and too high every time.

**What it tells us**

- **The return to a smoothed level is wrong for corporate and share tax.** Both did worse than a constant share of GDP. The smoothed level lags behind a rising trend.
- **Other personal taxes and subsidies follow kroner, not GDP.** The two errors partly cancel each other in the balance.
- **Land tax has been too high, not too low.** The test gives no support for a higher property tax, but says nothing about the rules from 2024.
- **Private consumption has not returned to its average share.** VAT was hit less, since it grew faster than consumption.

**Limits.** The starting years overlap and equal two or three independent tests, in a period that went from crisis to boom. Data are today's revised figures. Rules and parameters were chosen with knowledge of the period. No rule has been changed because of the test yet (Q18).

## 4. Lines 3–9: special items

Our rules are in `special_items.py`. Actual levels are in pct. of actual GDP and structural levels in pct. of structural GDP. The series start in 2001, when the pension yield tax got its present form. In all rules except the one for pension yield tax, the level for a year depends on later years:

- **Missing future years are set to the latest value** until tasks 12–14 give a projection of our own.
- **What we tested:** levels calculated with data cut off in 2000, 2006 and 2010–2022, compared with today's. For the averaged items, holding the latest value gave the smallest revisions (0.1–0.2 pct. of GDP). For the HP trends, adding no future years gave slightly smaller ones (corporate tax 0.29 against 0.35, share tax 0.11 against 0.17), but it assumes that the recent rise continues.
- **Our choice:** the latest value for all items, so that no item is assumed to keep rising. No future years is a variant: it raises the structural balance in 2025 by 0.4. We had seen FM's and DØRS's levels for corporate tax when choosing.

### Line 3: corporate tax excl. North Sea (*selskabsskat*)

- **Now [R25]:** an HP filter with "a fairly high degree of smoothing", run on history *plus a long MAKRO projection* so that the end point is not distorted. Rule changes are added directly to the structural level.
- **Not published:** the smoothing parameter, sample and rule-change adjustments (Q1).
- **Superseded:** average revenue as a share of GVA in companies excl. raw materials, 2000–12 (4.4 pct.), then 1996–2016 adjusted for legislation (4.3–4.4 pct. of GVA, 2.4–2.5 pct. of GDP) [T19a]. FM dropped these because the level had to be revised up repeatedly.
- **DØRS:** same method [D26].
- **What we tested:** annual data from 2000 and FM's own projection to 2035, held constant afterwards, without rule-change adjustments. Of the values tried (6.25 to 10,000), 1,600 comes closest overall, but still misses FM's levels by up to 0.2 pct. of GDP. The figures do not identify FM's parameter. This was a one-off check.
- **Our choice:** HP filter with λ = 1,600, and 400 and 10,000 as variants. The filter runs on revenue *per percentage point of the tax rate*, multiplied by the current rate, so a lower rate counts at once. Other rule changes are not adjusted for.
- **Data:** SKAT 1.2 less 1.2.05. SKAT 1.2 matches FM's total corporate tax.

### Line 4: registration tax (*registreringsafgift*)

- **Now [F26]:** an estimate that FM updates, with the projection based on *Klimafremskrivning 2026*. Only the result is published, rounded: 0.2 pct. of GDP in all years.
- **Principle [T19b]:** new registrations × price × mix of size and fuel type × tax rules, projected component by component.
- **DØRS:** uses FM's figures for both actual and structural revenue [D26].
- **Our choice:** actual revenue × seven-year average of new passenger cars (BIL5) / new cars that year. Price, size and fuel mix count as structural. We cannot use FM's figure, as it is a benchmark (Q6). In 2011–13 our level is about 0.7 pct. of GDP, while FM let its level fall gradually from 1.2 in 2007 to 0.9 in 2014 [M17]. Today the item is so small that the choice hardly matters.

### Line 5: share tax (*aktieskat*)

- **Now [R25]:** same HP method as corporate tax, also with undisclosed parameters (Q1).
- **Definition [T19c]:** tax on residents' share income *and* dividend tax from foreign investors.
- **Superseded:** seven-year average (2016–19), then 2019 formula: 0.12 × 2.0 pct. × foreign holdings + 0.39 × 2.7 pct. × household holdings + 0.39 pct. of GDP from main shareholders = 0.99 pct. of GDP.
- **DØRS:** same method as FM [D26].
- **Data (Q2):** no public series for total revenue was found, so we add two parts: residents' assessed share tax (PSKAT1) and 12 pct. of dividends paid to foreign holders of Danish shares (DNVPDKU). The 12 pct. is FM's average for 2004–2018 [T19c]. The sum is 1.7 pct. of GDP in 2024, as at FM.
- **2025 is probably too low:** 1.5, against 1.9 at FM and DØRS. We do not know why. With 1.9, our structural balance for 2025 would be about 0.2 lower.
- **Our choice:** HP filter as for corporate tax, on the share of GDP.

### Line 6: pension yield tax (*pensionsafkastskat*, PAL)

```
PAL*ₜ = average pension wealth (five years to t−1, share of GDP) × 4.5 pct. × 15.3 pct.
```

- **FM [M17]:** taxable pension wealth, five-year average at *t*−1, 4½ pct. normal return and 15.3 pct. tax. The return is repeated in the 2025 and 2026 projections.
- **DØRS [D26]:** seven-year average and a return of about 4.1 pct. Its structural level is 1.1 pct. of GDP in 2026 (actual revenue minus its correction), against FM's 1.2.
- **What we tested:** wealth from PENFOR20. FM does not say whether it averages kroner or shares of GDP. Only shares of GDP give FM's level:

| Structural level 2026, pct. of GDP | FM method | DØRS method |
|---|---|---|
| Average in kroner | 1.06 | 0.94 |
| Average as share of GDP | 1.18 | 1.11 |
| Published | 1.2 | 1.1 |

- **Our choice:** average as a share of GDP, five years, 4½ pct., with 4.1 pct. as a variant (0.1 pct. of GDP lower). The tax rate is 15 pct. until 2011 and 15.3 pct. after. PENFOR20 starts in 2014 and covers all wealth, not only the taxable part (Q5). Earlier years use households' pension and insurance claims in the financial accounts (NASF), scaled to PENFOR20 in 2014. Where the two overlap, their ratio is stable (0.85–0.88).

### Line 7: North Sea revenue (*nordsøindtægter*)

- **Content [M17]:** corporate tax on oil and gas companies, hydrocarbon tax, pipeline duty, and dividends from Nordsøfonden.
- **Normal rule [M17], [N16]:** seven-year average of actual and projected revenue.
- **Ceiling years:** once an expenditure ceiling is set, the level is only adjusted for the effect of new estimates on *long-run fiscal sustainability*, plus rule changes. It is frozen when the year becomes an accounting year.
- **DØRS:** plain seven-year average for all years.
- **Our choice:** plain seven-year centred average, as DØRS. FM's rule exists to keep its own targets stable between updates and needs its earlier estimates. The difference is now at most 0.1 pct. of GDP, but was larger after the fall in the oil price: for 2016 FM's level was 0.8 [M17] and ours is 0.4.
- **Data:** SKAT 1.2.05 plus OFF3 2.6 (rent). It matches FM's series within 0.25 pct. of GDP in every year, with the largest differences in 2004–2010. It includes about 0.1 of other rent (Q7).

### Line 8: net interest and dividends excl. North Sea (*nettorenter*)

- **FM [M17], DØRS [D26]:** seven-year average of actual and projected values. [D16] specifies that it is *centred*.
- **What we tested:** FM's net interest series gives 0.67 for 2026 with a centred average and 0.56 with a trailing one. FM's level is 0.7, so it is centred.
- **Our choice:** same. The projection must therefore run three years beyond the last year shown (Q9).
- **Data:** OFF3 2.5 less 1.5, which matches FM's net interest within rounding in every year from 2000.

### Line 9: special budget items, net (*specielle budgetposter*)

- **Method [M17]:** remove one-offs, then take a seven-year average. The correction is the actual level *including* one-offs minus the structural level.
- **Content:** FM lists items "among others" (Q10). Our mapping to OFF3:

| FM's description | OFF3 |
|---|---|
| Transfers to non-profit institutions | 1.7.3 |
| Net purchases of land and rights | 1.12 |
| Capital transfers to domestic recipients | 1.14.1, 1.14.3 |
| Net purchases of buildings and other existing assets | Not separate in OFF3 |
| Surplus of public enterprises | 2.4 |
| Transfers from domestic sectors | 2.12.2, 2.15.2 |
| Capital taxes | 2.14 |

- **Not smoothed:** transfers abroad under the state expenditure ceiling (Greenland, Faroe Islands, EU, aid) have counted directly since 2015 [M15]. So does Banedanmark's investment.
- **DØRS:** same seven-year average [D26].
- **Capital transfers abroad (1.14.4)** are left out. They are mostly aid to Ukraine in 2023–25, and transfers abroad count directly [M15], [R25].
- **Our choice:** the mapping above. The actual level is −0.6 to −0.7 pct. of GDP in 2023–25. FM has −1.0 in 2025, so the mapping probably misses something (Q10). The effect on the structural balance is much smaller, because only the gap between the actual and the average level is corrected.

## 4a. Our structural balance 2001–2025

| Pct. of structural GDP | 2005 | 2008 | 2010 | 2015 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ours | 2.6 | 0.7 | −0.8 | 1.0 | 2.4 | 3.6 | 3.6 | 3.9 | 3.4 | 3.2 | 2.2 |
| FM, October 2026 | 2.7 | 2.1 | −0.7 | 0.9 | 2.0 | 2.2 | 2.8 | 3.4 | 2.2 | 2.0 | 1.3 |

DØRS has 1.8 for 2025, the only historical year in the tables we hold.

**Range.** Nine variants give 2.0–2.7 in 2025. They change one choice at a time: the gap method (five), λ, the end point and the pension return. The range is not a confidence interval. In 2010–2016 it is wide (−2.3 to 0.1 in 2012) because the HP filter sees almost no slack in those years.

**Real-time test.** Calculated without later data, the estimates for 2005–2022 differ from today's by typically 0.8 pct. of GDP (RMS), at most 1.4 (2007 and 2015). Later revisions of the data, and the fact that the one-offs are known today, are not part of the test.

### Why we differ from FM

The correlation with FM is 0.9, the average difference is 0.1 and the typical difference 0.7. The actual balance is the same.

| Period | Difference | From the gaps | Other | Explanation |
|---|---|---|---|---|
| 2006–2008 | −0.9 | −0.6 | −0.3 | We see a stronger boom |
| 2012–2016 | 0.0 | +0.8 | −0.7 | **Two differences cancel out.** We see more slack. FM had higher structural revenue from the North Sea and the registration tax |
| 2020–2022 | +0.9 | +0.8 | +0.1 | Our gaps are lower (section 3.2) |
| 2023–2025 | +1.1 | +0.8 | +0.3 | Our gaps are lower; our structural share tax is also lower, which pulls the other way |

So the agreement in 2012–2016 is partly a coincidence. FM does not publish item levels for past years, so the column "Other" cannot be split further. For 2025, FM's latest item levels are from August 2025:

| Structural level 2025, pct. of GDP | Ours | FM, Aug 2025 | DØRS, Oct 2026 |
|---|---|---|---|
| Pension yield tax | 1.2 | 1.2 | 1.0 |
| Corporate tax | 3.5 | 3.4 | 3.4 |
| Share tax | 1.4 | 1.7 | 1.6 |
| Registration tax | 0.2 | 0.2 | – |
| North Sea | 0.1 | 0.1 | 0.1 |
| Net interest | 0.6 | 0.7 | – |
| Special budget items | −0.5 | −0.7 | – |

DØRS's levels are its actual levels minus its corrections. Our correction for the cycle is the same as DØRS's (0.3). Our difference to DØRS comes mainly from the pension yield tax and the share tax (0.2 each).

## 5. Line 10: other corrections and one-offs

FM's table 1.A.2 [F26] splits these in two. The first group is inside line 9 and must not be counted twice.

| Item | Where | 2026 | 2027 |
|---|---|---|---|
| Mink compensation | Line 9 | −0.2 | −0.1 |
| Repayment of overpaid housing tax | Line 9 | 0.0 | 0.0 |
| Mink compensation, other | Line 10 | 0.0 | 0.0 |
| Development aid: commitments vs. payments | Line 10 | 0.0 | 0.0 |
| Employers' training contribution (AUB) | Line 10 | 0.0 | −0.1 |
| Fighter aircraft and ground-based air defence | Line 10 | 0.1 | 0.1 |

Aircraft and air defence are not one-offs: FM spreads the investment with a seven-year average, so the correction is the difference between actual and smoothed spending.

**Our choice:** a hand-kept list in kroner with a source for each item, in `data/manual/one_offs.csv`. `special` items belong to line 9 and are only removed before the average is taken. `other` items are line 10.

- **Most amounts are our own estimates:** actual StatBank figures less a normal level from the years around. FM's documents confirm which events are one-offs, and the amounts for the conversion of capital pensions (2013–15) and frozen holiday pay (2020–21) are close to FM's.
- **Covid-19 amounts are before tax.** FM deducts the tax that flows back, about 0.3 pct. of GDP, so our structural balance for 2020–21 may be that much too high.
- **Health spending** of DKK 26.5 billion in 2021 and the first quarter of 2022 is published as one sum [S22]. We split it evenly over five quarters.
- **The payout of the Special Pension scheme in 2009** is our addition. We do not know how FM treats it.
- **Not included:** training contribution (AUB), timing of development aid, and fighter aircraft. Each is 0.0–0.1 pct. of GDP in FM's tables.

## 6. Data still needed

| Need | Candidate | Note |
|---|---|---|
| Capacity utilisation, industry | BARO4X (1990–2008), KBI4 (2005–25), KBI04 (2015–) | Done. The tables agree where they overlap |
| Capacity utilisation, services | KBS3 (2011–25), KBS03 (2015–) | FM uses services from 2013. Not used by us so far |
| Net unemployment, long series | AB611X, AB612, AUS01 (1988–2006), AULAAR (1979–, annual) | Done. The older tables are 0–9 pct. higher and are scaled to the annual series |
| Wages | Compensation per hour from NKBP10 and NKBB10 (1990–) | Done; starting point for wages in section 3.4 |
| Total share tax revenue | PSKAT1 and DNVPDKU | Done, as an estimate (Q2) |
| Hydrocarbon tax, pipeline duty, Nordsøfonden | SKAT 1.2.05, OFF3 2.6 | Done (Q7) |
| Pension wealth before 2014 | NASF (1994–) | Done, scaled to PENFOR20 |
| Fighter aircraft and air defence payments | Finance bill | Q11 |

## 7. Open questions

We do not contact FM, DØRS or other authorities. Every question is settled with public sources, our own estimate and a sensitivity test.

Effect is our judgement of how much the answer could move the structural balance in a single year, in pct. of GDP.

| No. | Question | Effect | How we handle it |
|---|---|---|---|
| Q1 | Smoothing parameter, sample and rule-change adjustments for corporate and share tax | Up to 0.3 | Own choice; sensitivity test; compare with the levels FM publishes |
| Q2 | Public series for total share tax incl. foreign dividend tax | About 0.2 | Built from PSKAT1 plus 12 pct. of foreign dividends. Matches FM in 2024, but not 2025 (section 4, line 5) |
| Q3 | Output gap or nominal GDP ratio in the conversion | Below 0.05 | Output gap |
| Q4 | Were the 60/40 weights and the sensitivities re-estimated when FM moved to MAKRO? | Up to 0.1 | Keep; sensitivity test |
| Q5 | Which pension wealth and taxable share FM uses | About 0.1 | PENFOR20, which fits FM's level |
| Q6 | FM's calculation of structural registration tax | Below 0.1 | Own estimate |
| Q7 | Full North Sea series and FM's sustainability adjustment | Below 0.1 | Plain average |
| Q8 | Are the 2020 gap models still current, and how do they treat foreign production? | Up to 0.5 | Own gaps. Pharmaceuticals and mining get a gap of zero (section 3.2) |
| Q9 | How FM averages after the last ceiling year and at the 2035 horizon | Below 0.1 | Project to 2038 |
| Q10 | Complete list of special budget items | Up to 0.1 | Own mapping. Actual level is 0.3 above FM's in 2025 |
| Q11 | One-off amounts in kroner | Below 0.1; up to 0.3 in 2020–21 | Own estimates from StatBank and published sources (section 5) |
| Q12 | Frequency of growth rates in the Phillips curve | None | Our gap model has no wage equation |
| Q13 | Timing of unemployment in the student gap: text says *lead*, equation says lag | None | Not used in our model |
| Q14 | Smoothing parameter for the activation gap | None | Not used; we use net unemployment directly |
| Q16 | Why FM and DØRS expect revenue to rise by about 2 pct. of GDP to 2035 | Up to 1.5 in 2035 | Split by item and reported (section 3.7). Property tax and share tax are the main open items |
| Q17 | How much public consumption is care for old people | – | Settled with the municipal accounts: DKK 60 billion in 2025 (section 3.6) |
| Q18 | Which rules to change after the back-test | Corporate tax −0.8 and share tax −0.5 pct. of GDP five years ahead | Open. Candidates: no return to a smoothed level, and constant kroner for other personal taxes and subsidies (section 3.10) |
| Q15 | Whether DØRS also treats pandemic spending differently from FM | History only | Not checked in a primary source |

FM says a review of its methods was under way in May 2025 as part of the move to MAKRO [R25]. New method notes may follow, so this note should be checked at each annual update.

## 8. Changes since 2012

| Year | Change | Source |
|---|---|---|
| 2015 | Budget factor 0.77 and weights 60/40; ceiling-bound transfers abroad no longer smoothed | [M15] |
| 2016 | North Sea level fixed in ceiling years | [N16] |
| 2016 | Share tax moved to a seven-year average | [M17] |
| 2019 | New formulas for corporate, share and registration tax | [T19a–c] |
| 2020 | Gap models revised | [G20] |
| 2025 | Ordinary items converted to pct. of structural GDP in line 2 | Tables, see section 2 |
| 2025 | HP filter for corporate and share tax, raising structural revenue by 0.8–0.9 pct. of GDP | [R25] |

## 9. Sources

| Code | Document |
|---|---|
| [F23] | FM, [2030 projection, August 2023](https://fm.dk/udgivelser/2023/august/2030-planforloeb-grundlag-for-udgiftslofter-2027/), appendix table 1.1 |
| [F24] | FM, [2030 projection, August 2024](https://fm.dk/udgivelser/2024/august/opdateret-2030-forloeb-grundlag-for-udgiftslofter-2028/), appendix table 1.1 |
| [F25] | FM, [2030 projection, August 2025](https://fm.dk/media/2pgi3pzi/opdateret-2030-forloeb-grundlag-for-udgiftslofter-2029.pdf), appendix 1.A |
| [F26] | FM, [2035 projection, October 2026](https://fm.dk/media/35vcq2v4/opdateret-2035-forloeb-grundlag-for-udgiftslofter-2030-oktober-2026-a.pdf), appendix 1.A |
| [R25] | [*Økonomisk Redegørelse*, May 2025](https://oem.dk/media/hhtliyt0/oekonomisk-redegoerelse-maj-2025_web-a.pdf), box 2.1 (p. 35) and appendix A2 |
| [S22] | Statistics Denmark, [analysis 2022:10](https://www.dst.dk/da/Statistik/nyheder-analyser-publ/Analyser/visanalyse?cid=49837) on public spending during Covid-19 |
| [PA] | Pension ages: [borger.dk](https://www.borger.dk/pension-og-efterloen/folkepension-oversigt/foer-du-gaar-paa-folkepension) and [Ældre Sagen](https://www.aeldresagen.dk/viden-og-raadgivning/vaerd-at-vide/a/alder-for-tilbagetraekning) |
| [G20] | FM, [Beregning af gab og strukturelle niveauer](https://fm.dk/media/sgkmrk1d/finansministeriets-beregning-af-gab-og-strukturelle-niveauer_november-2020.pdf), November 2020 |
| [T19a] | FM, [Strukturelt provenu fra øvrig selskabsskat](https://fm.dk/media/ydclovhj/opdateret_strukturelt_provenu_fra_oevrig_selskabsskat_2019_a.pdf), 2019 |
| [T19b] | FM and Ministry of Taxation, [Strukturelt provenu fra registreringsafgiften](https://fm.dk/media/jaqj0gj1/strukturelt_provenu_fra_registreringsafgiften_2019_2035_a.pdf), 2019 |
| [T19c] | FM, [Strukturelt provenu fra aktieindkomstskat](https://fm.dk/media/5jplt5so/strukturelt_provenu_fra_aktieindkomstskat_a.pdf), 2019 |
| [M17] | FM, [Metode til beregning af strukturel saldo](https://fm.dk/media/4y2nrlhb/finansministeriet_metode_til_beregning_af_strukturel_saldo_a.pdf), 2012, revised 2017 |
| [N16] | FM, [Metodejustering for strukturelle indtægter fra Nordsøen](https://fm.dk/media/xwnf2khn/metodejustering_for_strukturelle_indtaegter_fra_nordsoeen_a.pdf), April 2016 |
| [M15] | FM, [Opdatering af metoden](https://fm.dk/media/jk0facpv/opdatering_af_metoden_til_beregning_af_strukturel_saldo_a.pdf), February 2015 |
| [D26] | DØRS, [background note on public finances](https://dors.dk/vismandsrapporter/dansk-oekonomi-efteraar-2026), October 2026 |
| [D16] | DØRS, [Strukturel saldo efter budgetlovens metode](https://dors.dk/files/media/offentlige_finanser/dokumentation_strukturelsaldo_top-down.pdf), April 2016 |

The tests in sections 2, 3.1 and 4 (lines 6 and 8) are reproduced by `tests/test_method.py`, and the test of the calculator by `tests/test_structural.py`.
