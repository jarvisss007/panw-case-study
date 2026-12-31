# Second round: rules written before the results

The first round ([DESIGN.md](DESIGN.md)) had three weak spots. It used figures from later filings, it could detect only a gap of about 6 points a year, and nobody could verify that its rules came first. This file is published before any second-round result is computed.

**What I already know.** I have seen the first-round results, and this round uses the same companies and years. It is a stricter version of the same test, not new evidence from new data.

**Feasibility check, December 31, 2026.** For a random 60 companies (501 company-years), the SEC's company history matched every first-round income and equity figure. Both years' income had been filed by June 30 in 97% of cases. Using the figures known then changed the earnings signal in 4 of 486 cases. I looked at no returns.

## Test A: only what was known on June 30

- Same companies, years, signals and returns as the first round.
- Every figure is the latest version filed with the SEC on or before June 30 of that year. This includes the year-earlier figures.
- A company with a missing figure on that date is left out for that year.
- Test: the 15 yearly gaps, as before.

Test A replaces the first-round main result in the paper, whatever it shows.

## Test B: monthly returns, adjusted for known patterns

- Same groups as Test A, formed each June 30 and held from July to the next June. Companies count equally each month.
- Each month's gap is the return of companies that meet a signal minus the return of the rest, from July 2011 to June 2026.
- The gaps are regressed on the five Fama-French factors and momentum, from Kenneth French's free data library. If the library ends earlier, the test ends there.
- Result: the average gap those factors do not explain, with Newey-West errors (six lags).

Removing market, size and value swings should make a real advantage easier to see. I will report how large a gap this test could detect.

## Test C: size of the earnings surprise (secondary)

- Surprise: March-quarter net income minus the same quarter a year earlier, divided by equity, all as known on June 30.
- Companies above that year's median are compared with the rest over the next 3 months and the next 12 months.
- This is closer to "beats estimates" than rising income, but still not analyst estimates.

## How I will judge it

- Tests A and B each cover four signals: debt falling, low debt-to-equity, earnings rising and all three. The bar is p below 0.0125.
- I will say a reason works only if it passes in both A and B, in the right direction.
- If it passes in one only, I will call the evidence mixed.
- Test C has two results, with a bar of p below 0.025. It cannot change the main conclusion alone.
- All results are reported. Any later change to these rules is logged below with its date and reason.

## Changes

None.
