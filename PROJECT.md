# Mellemfristet: an independent medium-term projection of Danish public finances

Status: tasks 1–4 and 6–15 done, task 5 partly. The first complete projection to 2035 runs in three scenarios, with fiscal space. Where we are, what is missing and what to improve is in [CHECKPOINT.md](CHECKPOINT.md). Source facts and figures checked 16 December 2026.

## 1. Purpose

Build an independent, reproducible counterpart to the Ministry of Finance's (FM) *mellemfristede fremskrivning*, using only publicly available data. It must be re-runnable at least once a year with little manual work.

**Key output:** the actual balance (*faktisk saldo*) and structural balance (*strukturel saldo*) of general government, in pct. of GDP, for each year to the planning horizon (currently 2035), with:

- a breakdown of the step from actual to structural balance
- an uncertainty range
- a comparison with FM, De Økonomiske Råd (DØRS) and Danmarks Nationalbank
- an assessment against the Budget Law limit (structural deficit of at most 1 pct. of GDP) and the government's own targets (-0.5 pct. in 2030, -0.6 pct. in 2035)

**Supporting outputs:** GDP and potential output, output and employment gaps, main revenue and expenditure items, EMU debt, and an estimate of the fiscal space (*råderum*).

**Out of scope for the first version:** long-run sustainability (HBI) beyond the horizon, a general equilibrium model, effects of individual policy proposals, and separate budgets for municipalities and regions.

## 2. What we are comparing against

The current FM projection is *Opdateret 2035-forløb: Grundlag for udgiftslofter 2030*, **October 2026**. It replaced an August version that was based on a technical budget bill.

| Pct. of GDP | 2025 | 2026 | 2027 | 2030 | 2035 |
|---|---|---|---|---|---|
| Actual balance, FM (Oct 2026) | 2.9 | 1.2 | -0.1 | 0.0 | -0.4 |
| Actual balance, DØRS (autumn 2026) | 2.9 | 1.3 | 0.1 | 0.3 | -0.3 |
| Structural balance, FM (Oct 2026) | 1.3 | -0.7 | -0.9 | -0.5 | -0.6 |
| Structural balance, DØRS (autumn 2026) | 1.8 | -0.9 | -1.0 | -0.2 | 0.0 |

Nationalbanken (September 2026) forecasts the actual balance at 1.3 pct. in 2026 and 0.5 pct. in 2027. It quotes FM's structural balance rather than publishing one of its own in that report.

Two lessons from this table shape the project:

1. **The policy assumption drives the end point.** FM sets public consumption as high as its 2035 target allows, so -0.6 pct. in 2035 is an assumption, not a finding. DØRS lets consumption follow demographics and prosperity after 2030 and ends at balance. We need explicit policy scenarios (section 3.4).
2. **The gap between actual and structural is large and concentrated in a few items.** In 2026 it is about 2 pct. of GDP, of which pension yield tax (PAL) alone is 1.2. Those items deserve the most modelling effort.

## 3. Approach

### 3.1 Overall design

A transparent accounting-based projection, not a full macroeconomic model:

> population → labour force → potential output → cyclical gaps and GDP → revenue and expenditure items → actual balance → corrections → structural balance

Each step is a separate module with defined inputs and outputs, so it can be improved without touching the rest.

FM and DØRS both use the MAKRO model. Its code is public (DREAM-DK/MAKRO on GitHub), but running it requires paid GAMS and CONOPT licences, and its documentation says the included baseline should not be used as a forecast. We use MAKRO as documentation and a source of parameters, not as an engine.

### 3.2 What "independent" means

Every input carries one of four labels, stored with the data:

| Label | Meaning | Allowed in the main projection? |
|---|---|---|
| **Data** | Observed statistics, and the official population projection from Statistics Denmark and DREAM | Yes |
| **Parameter** | Published method choice, e.g. FM's budget factor | Yes, if documented and sensitivity-tested |
| **Policy** | Adopted or proposed policy, e.g. expenditure ceilings, tax rates | Yes, by scenario |
| **Benchmark** | Others' *forecasts or estimates*, e.g. FM's gaps or balances | **No**, comparison only |

Where a benchmark must temporarily fill a hole, the output must say so. The results always report how much of the projection rests on borrowed estimates.

### 3.3 Structural balance method

We follow the structure FM publishes, so results can be compared line by line. Formulas, sources and open questions are in [docs/method.md](docs/method.md); this is the short version:

> structural balance = actual balance − cyclical correction − corrections for special items − one-offs

**Cyclical correction** = budget factor × (0.60 × employment gap + 0.40 × output gap). FM's current budget factor is about 0.70. The weights date from 2015; FM's current tables are consistent with them. The correction also includes converting ordinary items from actual to structural GDP.

**Special items**, each corrected by actual minus structural level:

| Item | Structural level (starting point) |
|---|---|
| Pension yield tax (PAL) | Five-year average of pension wealth (share of GDP) × 4.5 pct. × 15.3 pct. |
| Corporate tax excl. North Sea | Heavily smoothed HP trend (method updated 2025) |
| Share income tax (*aktieskat*) | Heavily smoothed HP trend (method updated 2025) |
| Vehicle registration tax | Trend car sales at current tax rules (FM publishes only its result) |
| North Sea revenue | Seven-year centred moving average; FM's special rule for ceiling years is not copied |
| Net interest and dividends | Seven-year centred moving average |
| Special budget items (net) | Seven-year centred moving average, excluding one-offs |
| One-offs | Documented list, e.g. mink compensation, housing tax repayments |

Details that are easy to get wrong: actual levels are measured against actual GDP, but structural levels against *structural* GDP. Moving averages also need projected values beyond the year being calculated.

The 2017 note is out of date on several items, so the latest projection's appendix 1.A and later method papers take precedence.

### 3.4 Scenarios

- **A. Planned policy:** expenditure ceilings and adopted policy through the ceiling years, then a neutral rule. *Headline case.*
- **B. Neutral policy:** public consumption follows demographics and prosperity from the first projection year.
- **C. Target-consistent:** consumption is solved so the structural balance meets the government's target. This gives our own estimate of the *råderum*, comparable with FM's.

Scenarios A and B tell us something about the structural balance. C tells us about fiscal space.

### 3.5 Uncertainty

The structural balance is never observed, so a point estimate alone would mislead. We report a range built from the size of past data revisions, historical forecast errors, and alternative methods for the gaps and key parameters.

## 4. Data

### 4.1 Core sources

Statistics Denmark's StatBank has a free API that needs no key. The tables below were confirmed to exist, except where marked.

| Need | Source |
|---|---|
| Public revenue, expenditure and balance | StatBank OFF3 (annual, from 1971); OFF3K (quarterly) |
| Taxes by type | OFF12, SKAT |
| Transfers, consumption, interest, financial accounts | OFF10, OFF26, OFF18, OFF13 |
| EMU debt and deficit | EDP1 |
| GDP and demand components | NAN1; NKN1 (quarterly) |
| Employment and hours by industry | NABB10 |
| Unemployment, labour market status | AUS07, RAS201; before 2007 AB611X, AB612, AUS01, AULAAR |
| Output, hours and employment by industry | NKBP10, NKBB10 (quarterly); NABP36, NABB36 (annual) |
| Pharmaceutical production, capacity utilisation | IPOP21, IPOP2021; KBI04, KBI4, BARO4X |
| Employment by single year of age | RAS210 |
| Population projection by age and origin | FRDK126; assumptions in FRDK326, FRDK426, FRDK526 |
| Pension wealth | PENFOR20 (from 2014); NASF before that |
| Share income tax | PSKAT1 (residents) and DNVPDKU (dividends paid abroad) |
| New cars | BIL5 |
| Capacity utilisation, wages, long unemployment series | See section 6 of the method note |
| **Earlier data vintages** | VOFF3, VOFF12, VNAN1, VNABB10 (oldest versions seen from around 2014) |
| Oil and gas production, car fleet and energy | Danish Energy Agency projections *(to be confirmed)* |
| Interest rates, oil futures, exchange rates, foreign growth | Nationalbanken, ECB, IMF, OECD, European Commission *(to be confirmed)* |
| Expenditure ceilings and tax rates | Finance bill, ceiling legislation, Ministry of Taxation *(to be confirmed)* |

### 4.2 Benchmarks

| Source | Format | Frequency |
|---|---|---|
| FM medium-term projection | Excel data sheet (annual data 2000–2129), figure data, PDF | Typically August, plus extra updates |
| Økonomisk Redegørelse / Økonomiske udsigter | PDF | About three times a year |
| DØRS *Dansk Økonomi* | Excel per chapter; background note on public finances with corrections by item | Spring and autumn |
| Nationalbanken forecast | PDF; other formats to be checked | Typically March and September |
| European Commission, OECD, IMF | Databases *(to be confirmed)* | Twice a year or more |

### 4.3 Known obstacles

- **FM file addresses are unpredictable** and publication pages move between months. Files must be found through the publication page, not a fixed link.
- **Some tables exist only in PDF**, and automatic extraction scrambles the rows of FM's key table 1.A.1. These are transcribed by hand into a checked file.
- **The Folketing website (ft.dk) refused automated downloads** when tested. Those documents are fetched manually.
- **The population projection changes table name every year** (FRDK125, FRDK126, …).
- **ADAM's databank is subscription-based**, so it is not used.
- **National accounts are revised every year**, sometimes fundamentally. Every run must store the data it used.

### 4.4 Rules for downloading

These apply to every source, and each new source is checked against them before any code is written.

1. **Read the terms first.** Record the licence or terms with the source. If automated access or reuse is not clearly allowed, fetch by hand or leave it out.
2. **Prefer official APIs and published data files** over reading web pages.
3. **Respect refusals.** Follow robots.txt, and never work around a block, login or rate limit. A site that refuses automated access is handled manually.
4. **Be light on the server.** One request at a time with a pause, few retries, and no download of anything we already have.
5. **Be honest and private.** No imitation of a browser, and no personal details in requests.
6. **Treat downloads as untrusted.** Fixed addresses over https, size limits, strict content checks, and nothing downloaded is ever executed.
7. **Credit the source** in the report. Check redistribution rights before the project becomes public, since stored copies are part of the repository.

| Source | Terms | Status |
|---|---|---|
| Statistics Denmark | [Free use with attribution](https://www.dst.dk/da/presse/kildeangivelse), equivalent to CC BY 4.0. The API is open and needs no key. The logo may not be used, and own calculations must be marked as such | Checked 16 December 2026 |
| Danmarks Nationalbank | [Copying is allowed if the bank is named as source and the content is not altered](https://www.nationalbanken.dk/da/juridiske-oplysninger/ophavsret) | Checked 16 December 2026 |
| Ministry of Finance, DØRS | No terms of reuse found on either site; robots.txt allows the pages used. **Never fetched by the program.** A person downloads the file, and only the figures needed for comparison are stored. Original files stay in `data/local/`, outside the repository | Checked 16 December 2026. **Decide before the project becomes public** what may be shown without asking them (section 9) |
| Other external sources | Not yet checked | Task 5 |

## 5. Annual update cycle

| When | What | Our action |
|---|---|---|
| June | Annual national accounts, public finances and population projection | **Main annual run** |
| August–October | FM projection, finance bill, DØRS autumn report | Refresh policy inputs and benchmarks, publish comparison |
| Spring | Final outturn for the previous year, DØRS spring report | Optional refresh and forecast evaluation |

"Automatic" means one command, or a scheduled job, that fetches data, checks it, runs the projection and produces the report. Three things remain human decisions on a short annual checklist: new one-offs, new policy, and transcribed PDF tables. The run must warn, rather than silently continue, if these are not updated.

## 6. Tasks

Each task is meant to be handled on its own, in order unless noted. Size: S, M or L relative to each other.

### Phase 1: Foundation

**Task 1. Project setup (S)** · done 16 December 2026
Choose tools and create the folder structure, version control, configuration and input labels from section 3.2. Python, with files rather than a database.
*Done when:* an empty end-to-end run completes and the choices are documented.

**Task 2. Method review (M)** · done 16 December 2026 · result: [docs/method.md](docs/method.md)
Collect FM's and DØRS's current method papers. For every line in section 3.3, write down the exact formula, parameters, source and any open question. Establish the post-2017 changes, including corporate and share income tax.
*Done when:* a method note covers every line of table 1.A.1, with each remaining uncertainty listed.

**Task 3. Statistics Denmark data (M)** · needs 1 · done 16 December 2026
Fetch all StatBank tables in 4.1, store dated copies, and handle changing table names.
*Done when:* a repeated run gives identical data, and revenue minus expenditure equals the published balance for every year.

**Task 4. Benchmark data (M)** · needs 1 · done 16 December 2026
Collect FM, DØRS and Nationalbanken projections in one common format with publication dates, including older FM projections. Transcribe the correction tables.
*Done when:* the table in section 2 can be reproduced from stored data.

**Task 5. Other external data and policy inputs (M)** · needs 1 · *partly done: pension wealth, corporate and pension tax rates, one-offs, agreed policy and spending plan*
Oil and gas, interest rates, exchange rates, foreign growth, pension wealth, ceilings, tax rates, and the list of one-offs. Confirm the sources marked *to be confirmed*.
*Done when:* each input has a source, label, licence check and update instruction.

### Phase 2: Structural balance for known years

**Task 6. Structural balance calculator (M)** · needs 2, 4 · done 16 December 2026
Build the calculation in section 3.3 and test it on *FM's own* actual levels and gaps.
*Done when:* it reproduces FM's published structural balance within rounding. This separates errors in our calculation from genuine disagreements later.

**Task 7. Potential output and gaps (L)** · needs 2, 3 · **done**, see docs/method.md section 3.2
Estimate structural employment, trend hours and trend productivity, and from these the output and employment gaps. Compare at least two methods and test how much estimates change as new data arrive. Treat foreign-based production (merchanting and processing, notably pharmaceuticals) separately, since it raises GDP without matching domestic employment or tax.
*Done when:* gaps exist from about 1990, their real-time reliability is measured, and deviations from FM and DØRS are explained.

**Task 8. Structural levels for special items (L)** · needs 3, 5, 6 · **done** for history, see docs/method.md section 4
Estimate the structural level of each item in section 3.3. Start with PAL, then corporate tax, then share income tax.
*Done when:* each item has a historical series and a comparison with FM and DØRS.

**Task 9. Our own historical structural balance (S)** · needs 6, 7, 8 · **done**, see docs/method.md section 4a
*Done when:* we have a full series to the latest data year, decomposed, and compared with FM and DØRS. **First publishable result.**

### Phase 3: Projection

**Task 10. Population and labour force (M)** · needs 3 · **done**, see docs/method.md section 3.3
Project labour force and employment from the population projection, by age, sex and origin, including the rising pension age and adopted reforms.
*Done when:* structural employment to 2035 is projected and reconciled with FM's.

**Task 11. Macro path (L)** · needs 5, 7, 10 · **done**, see docs/method.md section 3.4
Short-term forecast for the first two years, then gradual closing of gaps towards potential. Includes prices, wages, interest rates, private consumption and nominal GDP.
*Done when:* a consistent path to 2035 exists and is compared with FM's. The short-term forecast must be our own in the main projection, with a consensus forecast as a sensitivity test.

**Task 12. Public revenue (L)** · needs 8, 11 · **done**, see docs/method.md section 3.7
Project each main tax from its tax base and adopted rules: personal taxes, VAT, excise duties, corporate tax, PAL, share income tax, North Sea, registration tax.
*Done when:* each item has a documented rule and a check against its historical behaviour.

**Task 13. Public expenditure (L)** · needs 5, 10, 11 · **done**, see docs/method.md section 3.6
Project consumption, investment, transfers by recipient group, subsidies and other spending for scenarios A and B. Includes the demographic pull on spending and the defence build-up.
*Done when:* both scenarios run and are compared item by item with FM and DØRS.

**Task 14. Interest, debt and actual balance (M)** · needs 12, 13 · **done**, see docs/method.md section 3.8
Combine the items, project interest income and expenditure, and roll debt and assets forward.
*Done when:* balance, debt and assets are consistent in every year.

**Task 15. Projected structural balance and fiscal space (M)** · needs 6, 14 · **done**, see docs/method.md section 3.9
Apply the calculator to all projection years and solve scenario C.
*Done when:* all three scenarios give actual and structural balance to 2035. **First complete projection.**

### Phase 4: Credibility

**Task 16. Uncertainty and sensitivity (M)** · needs 15
Ranges as described in 3.5, plus tests of budget factor, gap method, PAL return, employment, productivity, interest rates and migration.
*Done when:* the main drivers are ranked, and we can state how likely it is that the Budget Law limit is breached under our own assumptions.

**Task 17. Historical test (L)** · needs 15
Run the method on earlier data vintages and compare with the outcome and with FM's forecasts from the same time. Policy changes after each forecast date need separate treatment. The structural balance has no true outcome, so it is judged on how much it is later revised.
*Done when:* we have error measures for the actual balance and revision measures for the structural balance. These feed back into task 16.

### Phase 5: Output and operation

**Task 18. Interactive report in Danish (L)** · needs 15, 16
A web report laid out like a classic PDF report (numbered chapters, figures and tables, print-friendly), but with dynamic content: hover values, scenario switching and downloadable data behind each figure. Tables and figures carry the report; text is limited to a short headline assessment, figure titles that state the finding, and notes on sources and method. All numbers, including those in text, come from the results files. Suggested content: headline assessment, actual vs. structural balance, step from actual to structural, scenarios, comparison with FM and DØRS by item, revenue and expenditure, uncertainty, change since last run, method and limitations.
*Done when:* the report is generated from the results without manual editing, works on a phone, and prints cleanly.

**Task 19. Automated updating (M)** · needs 3, 4, 18
One command or scheduled job, data checks, stored vintages, warnings for overdue manual inputs, and the annual checklist.
*Done when:* a simulated new data year runs through from start to report.

**Task 20. First live update (S)** · needs 19
Run on the June 2027 data.
*Done when:* the update is published and changes from the previous run are split into new data, new policy and method changes.

### Suggested shortcut to an early result

Done with task 15: the first complete projection to 2035.

## 7. Main risks

| Risk | Response |
|---|---|
| Gaps are uncertain and drive the result | Several methods, real-time tests, ranges instead of single numbers |
| We drift into copying FM | Input labels, rule against benchmarks in the main projection |
| We confuse a policy target with a forecast | Separate scenarios A, B and C, clearly named in every chart |
| PAL, corporate and share taxes are volatile and concentrated | Model them separately and first; show their contribution |
| FM's method is only partly documented | Calculator test in task 6; undocumented points are listed in the method note, section 7 |
| Sources change format or address | Automatic checks, stored copies, manual fallback |
| Short history for pension wealth and some vintages | Document shortened samples; look for longer series in task 5 |

## 8. Success criteria

1. The calculator reproduces FM's structural balance from FM's inputs within rounding.
2. Every difference between our structural balance and FM's can be attributed to specific items or assumptions.
3. The main projection uses no benchmark estimates, or lists those it does use.
4. An annual update requires only the manual checklist.
5. Any earlier run can be reproduced exactly from stored data.

## 9. Decisions

**Decided**

| Decision | Choice |
|---|---|
| Tools | Python, with uv for packages and Quarto for the report (static pages, no server) |
| Contact with authorities | None. Gaps in documentation or data are handled with public sources, own estimates and sensitivity tests |
| Use of others' forecasts | Comparison only, never in the main projection |
| Publication | Private for now, public eventually. Check data licences before going public |
| Release of updates | Built automatically as a draft; nothing goes live without the owner's approval |
| Report format | Auto-updated interactive web report in the style of a PDF report |
| Report language and style | Danish; most important results first, figures and tables with short text that explains how the parts fit together |
| Report layout | Own design in the style of a Danish government report, with own colours, no logos and a clear statement that it is independent |
| Figure style | One shared style in `figures.py`. Petrol green is always our own estimate. Finansministeriet is navy and De Økonomiske Råd red, after their own publications |
| Headline scenario | A, planned policy |
| Policy assumptions | Two files a person can edit, `policy_measures.csv` and `spending_plan.csv`, see docs/method.md section 3.5 |
| Names of authorities | Always the full name, e.g. "Finansministeriet" |
| Level of interactivity | Basic: hover values, scenario switching, data downloads. More only where it serves a clear purpose |
| Code and documentation language | English, with Danish terms for official concepts |

**Open, with proposal**

| Decision | Proposal | Needed before |
|---|---|---|
| Horizon | 2035, following the official planning horizon when it moves | Task 10 |
| FM's and DØRS's figures in the public version | Show only the few figures needed for comparison, with source and link, and leave out stored copies of their tables | Going public |

## 10. Key references

- FM, [Opdateret 2035-forløb, October 2026](https://fm.dk/udgivelser/2026/oktober/opdateret-2035-forloeb-grundlag-for-udgiftslofter-2030/) (report and data sheets; structural balance in appendix 1.A)
- FM, [Metode til beregning af strukturel saldo](https://fm.dk/media/4y2nrlhb/finansministeriet_metode_til_beregning_af_strukturel_saldo_a.pdf) (2012, revised 2017; partly superseded)
- FM, [Opdatering af metoden til beregning af strukturel saldo](https://fm.dk/media/jk0facpv/opdatering_af_metoden_til_beregning_af_strukturel_saldo_a.pdf)
- [*Økonomisk Redegørelse, maj 2025*](https://oem.dk/media/hhtliyt0/oekonomisk-redegoerelse-maj-2025_web-a.pdf), box 2.1 (updated method for corporate and share income tax)
- All method papers: see [docs/method.md](docs/method.md), section 9
- DØRS, [Dansk Økonomi, efterår 2026](https://dors.dk/vismandsrapporter/dansk-oekonomi-efteraar-2026) (see the background note on public finances for chapter III)
- DØRS, [Latest assessment of fiscal targets](https://dors.dk/offentlige-finanser/finanspolitisk-vagthund/seneste-vurdering-finanspolitiske-maal)
- Danmarks Nationalbank, [Dansk økonomi trodser global uro, September 2026](https://www.nationalbanken.dk/media/puvbfjmm/dansk-oekonomi-trodser-global-uro.pdf)
- Statistics Denmark, [StatBank](https://www.statbank.dk)
- DREAM, [MAKRO model](https://github.com/DREAM-DK/MAKRO)
