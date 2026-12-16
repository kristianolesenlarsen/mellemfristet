# How the structural balance is calculated

This note documents how the Ministry of Finance (FM) and the Economic Councils (DØRS) calculate the structural balance, and what we do for each line. It follows the lines of FM's table 1.A.1 (October 2026). Reviewed 16 December 2026.

Source codes such as [M17] are listed at the end. Uncertain points are numbered Q1–Q15 and collected in section 7. "Our choice" is a proposal until the task in question is done.

## 1. Summary

- **FM publishes the structure but not a full recipe.** Definitions, gap models and averaging rules are documented. The smoothing of corporate and share tax, the structural registration tax and the exact content of some items are not.
- **The 2017 note is superseded** for corporate tax and share tax (2019, then 2025), registration tax (2019, then yearly estimates) and the gap models (2020).
- **The calculation itself can be reproduced.** With one term that is easy to miss (section 2), it agrees with every line of FM's four latest tables, apart from rounding.
- **The main unknowns** are the smoothing parameter for corporate and share tax (Q1), a data source for share tax (Q2) and the pension wealth base (Q5).

| Line | Structural level at FM | Status | Our data |
|---|---|---|---|
| 1 Actual balance | – | – | OFF3 |
| 2 Cyclical correction | Budget factor × weighted gap, plus conversion to structural GDP | Documented; parameters from 2015 | Gaps from task 7 |
| 3 Corporate tax excl. North Sea | HP trend on history and projection | Principle only | SKAT 1.2.1 |
| 4 Registration tax | Estimate from car sales and tax rules | Result only | SKAT 5.3.2 |
| 5 Share tax | HP trend on history and projection | Principle only | **Incomplete** (Q2) |
| 6 Pension yield tax | Smoothed wealth × 4½ pct. × 15.3 pct. | Documented | PENFOR20 |
| 7 North Sea | Seven-year average, then fixed for ceiling years | Documented | Partly SKAT 1.2.5 (Q7) |
| 8 Net interest and dividends | Seven-year centred average | Documented | OFF3, OFF18 |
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
| Budget factor, recent tables | 0.73 (2025), 0.70 (2026–29), 0.71 (2030, 2035) | [F25], [F26] |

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

**Our choice:** weights 0.60/0.40 and a budget factor of 0.70, both labelled *parameter*. Sensitivity range 0.65–0.77. Recalculating the factor from the table with current shares is a possible refinement.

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

**Our choice (task 7):** estimate a simplified version ourselves and compare it with an HP-based alternative. FM's coefficients serve as a check, not as input. Capacity utilisation, wages and unemployment need several StatBank tables chained together (section 6). The 2020 models predate the merchanting and processing boom, so GVA needs separate treatment (Q8).

## 4. Lines 3–9: special items

### Line 3: corporate tax excl. North Sea (*selskabsskat*)

- **Now [R25]:** an HP filter with "a fairly high degree of smoothing", run on history *plus a long MAKRO projection* so that the end point is not distorted. Rule changes are added directly to the structural level.
- **Not published:** the smoothing parameter, sample and rule-change adjustments (Q1).
- **Superseded:** average revenue as a share of GVA in companies excl. raw materials, 2000–12 (4.4 pct.), then 1996–2016 adjusted for legislation (4.3–4.4 pct. of GVA, 2.4–2.5 pct. of GDP) [T19a]. FM dropped these because the level had to be revised up repeatedly.
- **DØRS:** same method [D26].
- **What we tested:** annual data from 2000 and FM's own projection to 2035, held constant afterwards, without rule-change adjustments. Of the values tried (6.25 to 10,000), 1,600 comes closest overall, but still misses FM's levels by up to 0.2 pct. of GDP. The figures do not identify FM's parameter. This was a one-off check.
- **Our choice (task 8):** HP filter with λ = 1,600 on history and our own projection, with 400 and 10,000 as sensitivity.

### Line 4: registration tax (*registreringsafgift*)

- **Now [F26]:** an estimate that FM updates, with the projection based on *Klimafremskrivning 2026*. Only the result is published, rounded: 0.2 pct. of GDP in all years.
- **Principle [T19b]:** new registrations × price × mix of size and fuel type × tax rules, projected component by component.
- **DØRS:** uses FM's figures for both actual and structural revenue [D26].
- **Our choice (task 8):** car sales at trend level with current tax rules, using the Danish Energy Agency's car projection. The item is now so small that an error is unlikely to exceed 0.1 pct. of GDP. We cannot use FM's figure in the main projection, as it is a benchmark (Q6).

### Line 5: share tax (*aktieskat*)

- **Now [R25]:** same HP method as corporate tax, also with undisclosed parameters (Q1).
- **Definition [T19c]:** tax on residents' share income *and* dividend tax from foreign investors.
- **Superseded:** seven-year average (2016–19), then 2019 formula: 0.12 × 2.0 pct. × foreign holdings + 0.39 × 2.7 pct. × household holdings + 0.39 pct. of GDP from main shareholders = 0.99 pct. of GDP.
- **DØRS:** same method as FM [D26].
- **Data problem (Q2):** StatBank table PSKAT1 has residents' assessed share tax from the final assessments, but not total revenue. It gives 1.5 pct. of GDP in 2024, against FM's 1.7. For 2025 it gives 1.3, against DØRS's 1.9.
- **Our choice (task 8):** as for corporate tax, once a full revenue series is found.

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

- **Our choice (task 8):** average as a share of GDP, five years, 4½ pct., with 4.1 pct. as sensitivity (0.1 pct. of GDP lower). PENFOR20 starts in 2014 and covers all wealth, not only the taxable part (Q5).

### Line 7: North Sea revenue (*nordsøindtægter*)

- **Content [M17]:** corporate tax on oil and gas companies, hydrocarbon tax, pipeline duty, and dividends from Nordsøfonden.
- **Normal rule [M17], [N16]:** seven-year average of actual and projected revenue.
- **Ceiling years:** once an expenditure ceiling is set, the level is only adjusted for the effect of new estimates on *long-run fiscal sustainability*, plus rule changes. It is frozen when the year becomes an accounting year.
- **DØRS:** plain seven-year average for all years.
- **Our choice (task 8):** plain seven-year centred average, as DØRS. FM's rule exists to keep its own targets stable between updates and needs its earlier estimates. The difference is now at most 0.1 pct. of GDP (Q7).

### Line 8: net interest and dividends excl. North Sea (*nettorenter*)

- **FM [M17], DØRS [D26]:** seven-year average of actual and projected values. [D16] specifies that it is *centred*.
- **What we tested:** FM's net interest series gives 0.67 for 2026 with a centred average and 0.56 with a trailing one. FM's level is 0.7, so it is centred.
- **Our choice (task 8):** same. The projection must therefore run three years beyond the last year shown (Q9).

### Line 9: special budget items, net (*specielle budgetposter*)

- **Method [M17]:** remove one-offs, then take a seven-year average. The correction is the actual level *including* one-offs minus the structural level.
- **Content:** FM lists items "among others" (Q10). Our mapping to OFF3:

| FM's description | OFF3 |
|---|---|
| Transfers to non-profit institutions | 1.7.3 |
| Net purchases of land and rights | 1.12 |
| Capital transfers | 1.14.1, 1.14.3, 1.14.4 |
| Net purchases of buildings and other existing assets | Not separate in OFF3 |
| Surplus of public enterprises | 2.4 (to be confirmed) |
| Transfers from domestic sectors | 2.12.2, 2.15.2 |
| Capital taxes | 2.14 |

- **Not smoothed:** transfers abroad under the state expenditure ceiling (Greenland, Faroe Islands, EU, aid) have counted directly since 2015 [M15]. So does Banedanmark's investment.
- **DØRS:** same seven-year average [D26].
- **Our choice (task 8):** the mapping above, checked against FM's level of −0.7 to −0.9 pct. of GDP.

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

**Our choice (task 5):** a hand-kept list in kroner with a source for each item. FM publishes rounded shares of GDP only (Q11).

## 6. Data still needed

| Need | Candidate | Note |
|---|---|---|
| Capacity utilisation, industry | BARO4X (1990–2008), KBI4 (2005–25), KBI04 (2015–) | Chain three tables; the first two are discontinued |
| Capacity utilisation, services | KBS3 (2011–25), KBS03 (2015–) | FM uses services from 2013 |
| Net unemployment, long series | AULAAR (1979–, annual) | AUS07 starts in 2007 |
| Wages | SBLON10 (2016–), ILON12 (2005–25) | Earlier years to be found; FM uses DA's statistics |
| Total share tax revenue | Ministry of Taxation | Q2 |
| Hydrocarbon tax, pipeline duty, Nordsøfonden | Ministry of Taxation, Danish Energy Agency | Q7 |
| Pension wealth before 2014 | To be found | Only matters for history |
| Fighter aircraft and air defence payments | Finance bill | Q11 |

## 7. Open questions

We do not contact FM, DØRS or other authorities. Every question is settled with public sources, our own estimate and a sensitivity test.

Effect is our judgement of how much the answer could move the structural balance in a single year, in pct. of GDP.

| No. | Question | Effect | How we handle it |
|---|---|---|---|
| Q1 | Smoothing parameter, sample and rule-change adjustments for corporate and share tax | Up to 0.3 | Own choice; sensitivity test; compare with the levels FM publishes |
| Q2 | Public series for total share tax incl. foreign dividend tax | Up to 0.3 | Search in task 5. Otherwise build it from PSKAT1 plus an estimate of foreign dividend tax, checked against FM's published level |
| Q3 | Output gap or nominal GDP ratio in the conversion | Below 0.05 | Output gap |
| Q4 | Were the 60/40 weights and the sensitivities re-estimated when FM moved to MAKRO? | Up to 0.1 | Keep; sensitivity test |
| Q5 | Which pension wealth and taxable share FM uses | About 0.1 | PENFOR20, which fits FM's level |
| Q6 | FM's calculation of structural registration tax | Below 0.1 | Own estimate |
| Q7 | Full North Sea series and FM's sustainability adjustment | Below 0.1 | Plain average |
| Q8 | Are the 2020 gap models still current, and how do they treat foreign production? | Up to 0.5 | Own gaps in task 7 |
| Q9 | How FM averages after the last ceiling year and at the 2035 horizon | Below 0.1 | Project to 2038 |
| Q10 | Complete list of special budget items | Up to 0.2 | Own mapping, checked against FM's level |
| Q11 | One-off amounts in kroner | Below 0.1 | Public sources in task 5 |
| Q12 | Frequency of growth rates in the Phillips curve | Task 7 only | Read as annual growth, since α₁/(1 − α₂) gives FM's stated 1.2 pct. a year |
| Q13 | Timing of unemployment in the student gap: text says *lead*, equation says lag | Task 7 only | Follow the equation |
| Q14 | Smoothing parameter for the activation gap | Below 0.1 | Own choice in task 7 |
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
