# Pre-analysis note

This note fixes the events, the firms, the measures, the windows and the tests before any return is looked at. It is only edited later to correct typos. If the analysis departs from it, the paper says so.

## Question

Around major AI events, did firms with high AI exposure earn abnormal returns relative to firms with low exposure, and which sectors gained or lost the most?

## Events

Day 0 is the first trading day on which the market could react to the news. All six dates are US trading days.

| # | Event | Day 0 | Why this day |
|---|---|---|---|
| 1 | ChatGPT released | Wed 30 Nov 2022 | OpenAI blog post dated 30 Nov. Time of day not verified. |
| 2 | GPT-4 released | Tue 14 Mar 2023 | OpenAI page dated 14 Mar. Time of day not verified. |
| 3 | Nvidia first-quarter results and guidance | Thu 25 May 2023 | Results came out after the close on 24 May. The first reaction is on 25 May. |
| 4 | DeepSeek-R1 sell-off | Mon 27 Jan 2025 | R1 was released on 20 Jan. The market reacted on the next Monday after the app topped download charts. This is a news-recognition date, not a release date. |
| 5 | Claude Cowork plugins | Tue 3 Feb 2026 | Plugins were released on Fri 30 Jan. The software sell-off was reported on Tue 3 Feb. This is also a news-recognition date. Mon 2 Feb is day -1 and sits in the wider window. |
| 6 | GPT-6 Astra released | Thu 3 Sep 2026 | Launch reported on 3 Sep. Time of day not verified. Sources on the market reaction are thin. |

Events 4 and 5 are dated by the market reaction, not the release. That means the date was picked partly because the market moved, which makes those two events more likely to show a response. The paper says this.

Known confounds, to be named in the paper

- Event 1 shares its day with a Federal Reserve chair speech that moved the whole market.
- Event 2 falls in the week after the Silicon Valley Bank failure.
- Event 3 is a company earnings release, not a model launch.
- Event 4 came with a very large one day fall in Nvidia shares, which are a large part of the index.
- Event 5 sits inside a long software sell-off that began in January 2026.
- Event 6 falls in the week of the US Labor Day weekend.

## Firms

- Universe frozen at the S&P 500 members on 1 Nov 2022, from the fja05680/sp500 file (MIT licence).
- Members must resolve to an SEC CIK and have Yahoo Finance prices that start before the first estimation window. The reason for each exclusion is logged in `data/universe_log.csv`.
- Sector is the GICS sector in the same repository for firms still in the index. For firms that left the index but still trade, sector is assigned by hand and logged.
- Sample is a stratified random draw of 200 firms by sector, proportional to sector size, with seed 20221101. Firms that later fail the price checks are dropped, not replaced, and listed in the log.
- The universe only contains firms that still exist, so it leaves out firms that were bought or delisted after 2022. This survivorship effect is a limitation.

## Market model

- Return is the simple daily return on the adjusted close. The market is the S&P 500 index (^GSPC).
- For each firm and event, regress the firm return on the market return over trading days -130 to -11 relative to day 0 (120 days).
- Estimation days that fall inside the window -1 to +5 of an earlier event are removed. At least 100 valid days are needed or the firm is dropped for that event.
- Abnormal return is the actual return minus the market model prediction.
- CAR is the sum of abnormal returns over a window.

## Windows

- Primary CAR window is day 0 to +3.
- Second window is day -1 to +5.
- Robustness window is day 0 to +1.

## Exposure measures

1. Main measure. The Language Modeling AI Industry Exposure (AIIE) score from Felten, Raj and Seamans, at NAICS 4 digit level. Each firm has an SEC SIC code. SIC is mapped to NAICS with the Census concordance. Where a SIC code maps to several NAICS industries, the firm takes the mean AIIE of the NAICS 4 digit industries it maps to. Where no match is found, the mapping is made by hand and logged in `data/exposure_decisions.csv`. The score is standardised across the sample before use.
2. Second measure. A 1 to 5 rating of each firm's business description from its last 10-K filed before 30 Nov 2022, made by Claude Sonnet 5.5. The model sees the text with the company name removed, and rates how much the firm's main activities consist of reading, writing, coding, analysing or advising on information (1 is mostly physical work or assets, 5 is mostly information work). Three runs per firm, the median is used. The model is told nothing about events or returns.
3. AI supplier flag. A hand-coded 0 or 1. It is 1 when the firm sells chips, servers, cloud computing or models that are used to build and run AI. The flag is coded from the business description before any return is calculated and is logged in `data/ai_suppliers.csv`.

High exposure is the top tercile of AIIE in the sample and low exposure is the bottom tercile. For the second measure, high is a rating of 4 or 5 and low is a rating of 1 or 2. If either group has fewer than 20 firms, only the regression is run.

## Tests, for every event and window

1. High minus low portfolio. Take the equal weighted mean CAR of the high group minus the mean CAR of the low group. The standard error comes from the estimation window. For each estimation day, compute the high minus low abnormal return, take its standard deviation s, and set the standard error to s times the square root of the window length. The t statistic is the CAR divided by this standard error, tested against a t distribution with (days used minus 1) degrees of freedom. This keeps the correlation between firms on the same day, which a plain cross-sectional t-test ignores.
2. Cross-sectional t-test. Welch t-test of the CAR of the high group against the low group. Reported, but not trusted on its own because firms react together.
3. Placebo. Draw 500 random non-event dates with a fixed seed, using only dates with a full estimation window and at least 10 trading days away from any event window. Compute the high minus low CAR on each. The placebo p value is the share of placebo CARs that are as large in size as the event CAR.
4. Regression. For each event, OLS of firm CAR on standardised AIIE, with HC3 standard errors. Three versions. AIIE alone. AIIE plus sector dummies. AIIE plus sector dummies and the AI supplier flag.
5. Sector chart. Mean CAR by sector for each event.
6. Sample checks. Repeat test 1 without financials, without Nvidia, and without AI suppliers.

Six events means six main tests. No correction is applied to the main p values, but the paper reports which ones pass a Bonferroni cut-off of 0.05 divided by 6.

## Expectations written down in advance

- Events 1 to 3 are good news for AI. If investors saw high exposure firms as winners, the high minus low CAR is positive.
- Events 4 to 6 are less clear. High exposure can mean a firm that gains from AI or a firm whose business AI can replace. The tests are two sided and no sign is assumed.
- A null result is a valid result and is reported as one.
