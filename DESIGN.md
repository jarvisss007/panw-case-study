# Test design for the multi-year study

Written before any multi-year result was computed. The 2024 result in `results/results.json` was already known.

**Question.** Do the three reasons in the June 27, 2024 email pick better stocks in general?

**Companies.** S&P 500 members at the end of June each year, from 2011 to 2025, using the version of the Wikipedia list that was live on that date.

**Signals, known by the end of June.** All use the quarter ending near March 31, from SEC filings.
1. Debt falling: total debt is lower than a year earlier.
2. Low debt-to-equity: below that year's median. Companies with negative equity are left out.
3. Earnings rising: net income is higher than in the same quarter a year earlier. This stands in for "beats estimates", because free historical estimates are not available.
4. All three together.

**Outcome.** Total return over the next 12 months, end of June to end of June. The 15 periods do not overlap.

**Main test.** Each year, take the average return of companies that meet the signal minus the average of those that do not. Then test whether the mean of the 15 yearly gaps differs from zero (t-test, 14 degrees of freedom). Four tests are run, so the bar is p < 0.0125.

**Second test.** The same, after subtracting each company's sector average for that year.

**Reported either way.** All four signals, both tests, every year, and the share of members with usable data each year.

**Known weakness.** Free price data drops many companies that were later acquired or failed. Coverage is reported by year.

## Changes

- December 30, 2026, before any result was computed: signal 3 uses net income, not earnings per share. The SEC data restates per-share figures after stock splits, and splits tend to follow price gains, so per-share figures would leak future information.
- December 30, 2026, after the first run: removed 22 company-years whose prices belong, or may belong, to a different company that took over the ticker (`data/excluded_prices.csv`). First-run result for all three reasons together: -1.0% a year, p = 0.58.
- December 30, 2026, after the first run: added a check that compares medians instead of averages, because a few stocks gained several hundred percent in the 2025 group. It is reported as an extra check, not as a main test.
- December 30, 2026, after the results: added a check on companies that have filings but no prices, to see what returns they would need to change the answer. It is reported as an extra check, not as a main test.
- December 30, 2026, after an independent review of the paper and code:
  - Rows with negative debt are treated as data errors and dropped (one row). Rows with no debt a year earlier were already left out; this rule was missing above.
  - The 2024 test now counts companies with two share classes once (345 companies, not 348).
  - Added four checks under other choices: without the 2025 group, extreme returns capped, unreported debt counted as zero, and the same debt definition in both years. All are reported.
  - "Known by the end of June" describes the period the figures cover. The SEC data gives the latest filed version of each figure, which is often from a later filing.
