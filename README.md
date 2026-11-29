# How did the stock market price the AI boom?

An event study of six AI moments between 2022 and 2026. When big AI news arrived, did large US firms with high AI exposure earn different abnormal returns from firms with low exposure? And which sectors gained or lost the most?

The paper is in `paper/paper.pdf` (6 pages). A one page summary is in `site/index.html`.

## What was found

Only one event shows a clear gap. After the Claude Cowork plugins on 3 February 2026, the top third of firms by AI exposure earned 6.1 percentage points less than the bottom third over days 0 to +3. The portfolio test gives p below 0.001, and none of 500 random dates produced a gap that large. The other five events (ChatGPT, GPT-4, Nvidia results, DeepSeek-R1 and GPT-6 Astra) give gaps of about one point or less, apart from Nvidia at +2.2 points. Random dates can produce gaps like these. The Nvidia result has a portfolio p of 0.006 but a placebo p of 0.068, and it changes a lot when financials are dropped, so it is treated as suggestive only.

A second exposure measure, a 1 to 5 rating of each firm's business description by Claude Sonnet 5.5, gives the same picture, with a Cowork gap of 5.2 points. Exposure is not benefit. The Cowork gap says that investors treated information-heavy firms as more at risk on those days, and it does not show that AI hurt them.

All numbers come from the files in `data/`. The paper compares the work with Eisfeldt, Schubert, Zhang and Taska (*Journal of Finance*, 2026) and lists the limits in full.

## Method in short

1. Firms are S&P 500 members on 1 November 2022. A random sample of 200 was drawn, stratified by GICS sector with seed 20221101. Yahoo Finance had no usable prices for 2, so 198 are used.
2. For each firm and event, a market model (firm return on S&P 500 return) is fitted on trading days -130 to -11. Days inside earlier event windows are left out. Abnormal return is actual minus predicted. CAR is the sum over a window. The main window is day 0 to +3. The others are -1 to +5 and 0 to +1.
3. Exposure is the language modelling AIIE score of Felten, Raj and Seamans (2023), which builds on their 2021 industry method, mapped from each firm's SEC SIC code to NAICS. For 84 firms the NAICS industry was chosen by hand and logged.
4. The main test is the mean CAR of the top third by exposure minus the bottom third. Its standard error comes from the day to day spread of that gap in the estimation window. A placebo test runs the same thing on 500 random non-event dates.
5. Regressions of CAR on standardised exposure use HC3 standard errors, with and without sector dummies and an AI supplier flag.
6. Checks repeat the test without financials, without Nvidia and without AI suppliers, and with the language model measure.

The events, firms, measures, windows and tests are fixed in `docs/pre-analysis.md`, which was written before any return was looked at. The paper lists the departures from it. The small tests used while building (event window arithmetic, masking and placebo sampling) are not kept in the repository.

## Layout

```
docs/pre-analysis.md      events, windows, measures and tests, fixed before results
scripts/                  one script per step, run as python -m scripts.<name>
src/                      market model, portfolio test, placebo sampling, figures, tables
data/                     firm list, exposure scores, CARs, test results (no raw prices)
figures/                  figures from the notebook, light and dark
analysis.ipynb            rebuilds every figure and table from the CSV files in data/
paper/                    LaTeX source, tables, fonts and the PDF
site/                     the summary page (static HTML, no build step)
```

## Running it

This was written and tested on Python 3.14.5. Python 3.11 or newer is expected to work but has not been tried.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # then fill in the two values
```

`SEC_USER_AGENT` is a contact string for the SEC, which asks for one on every request. `ANTHROPIC_API_KEY` is only needed to rerun the language model step. The paper is built with [tectonic](https://tectonic-typesetting.github.io/), which can be installed with `brew install tectonic` on a Mac. It fetches its own LaTeX packages on first use.

To rebuild the results from the raw sources, run `scripts/run_all.sh` with the environment active. It downloads prices, the index member list, the SEC records and the two exposure files below, then runs every analysis step, executes the notebook, builds the PDF with tectonic and writes the summary page with `python -m scripts.make_site`. Add `--llm` to rerun the business text download and the language model ratings, which costs a few dollars. Without `--llm` the committed ratings are used.

To rebuild only the figures, tables and paper from the committed CSV files, run `analysis.ipynb`, then `tectonic paper.tex` inside `paper/`, then `python -m scripts.make_site`. Raw prices are not needed for that.

Two files are downloaded into `data/raw/` the first time `scripts/exposure.py` runs, if they are missing.

- AIIE scores, language modelling version: <https://raw.githubusercontent.com/AIOE-Data/AIOE/main/Language%20Modeling%20AIOE%20and%20AIIE.xlsx>
- 1987 SIC to 2002 NAICS concordance, US Census Bureau: <https://www.census.gov/naics/concordances/1987_SIC_to_2002_NAICS.xls>

## Data and licences

- Prices come from Yahoo Finance through `yfinance`. Yahoo's terms allow personal use only, so raw prices are not in this repository. The scripts cache them in `data/raw/`, which git ignores.
- S&P 500 members come from `fja05680/sp500` (MIT licence).
- AIIE scores come from the `AIOE-Data/AIOE` repository of Felten, Raj and Seamans, which has no licence file. Felten, Raj and Seamans (2023), "How will Language Modelers like ChatGPT Affect Occupations and Industries?" (arXiv:2303.01157), is the source of the language modelling scores, and their 2021 paper in the *Strategic Management Journal* (42(12), 2195-2217) is the source of the general method. Both should be cited when reusing the mapped scores in `data/exposure.csv`.
- The SIC to NAICS file is the 1987 SIC to 2002 NAICS concordance from the US Census Bureau.
- Business descriptions come from SEC filings. The text is cached in `data/raw/business/` and not committed.
- Fonts in `paper/fonts/` are Source Serif 4 and Inter, both under the SIL Open Font Licence. The licences are next to the files.

## Language model spend

The ratings use `claude-sonnet-5-5`, three runs per firm, median of the three. The final run was 576 calls and cost $2.93 (1.26 million input tokens and 41 thousand output tokens at $2 and $10 per million). A first attempt asked for free-text JSON, failed to parse on 56 of 576 calls, and was thrown away. Its cost is estimated at about $2.60 from its token counts, so the total is about $5.50. The API version in use does not accept a temperature setting, so the model ran with its defaults.

## Limits worth knowing before you use any number

- Six events is few and two of the dates (DeepSeek and Cowork) were picked as the days the market noticed.
- Other news landed on the same days. The paper lists the ones that are known.
- The firms are survivors, and the random draw left out Microsoft, Meta, Apple, AMD and Broadcom.
- The language model may recognise firms from their products even with names removed, which could leak hindsight. The ratings were not checked against human raters. The 30 firms where the two measures disagree most were read (`data/llm_disagreements.csv`).
- The times of day for ChatGPT, GPT-4 and GPT-6 Astra were not verified, and few reports were found of the market reaction to GPT-6 Astra.
- 6 firms (Consolidated Edison, Intel, MetLife, PulteGroup, Prudential and Valero) had no usable business text, so they have no language model rating.
