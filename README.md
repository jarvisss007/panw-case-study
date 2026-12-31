# PANW case study: right stock, unproven reasons

On June 27, 2024 I recommended Palo Alto Networks (PANW) by email. By December 30, 2026 it had returned +207%, against +37% for the S&P 500. No money was invested. This project tests whether that result shows skill.

**Answer: the pick was right, but I find no evidence that the reasons behind it pick better stocks.** I tested them on S&P 500 companies in 15 separate years, under [rules written before the results](DESIGN.md).

| Question | Result |
|---|---|
| Did it beat the market? | Yes, +207% against +37% |
| Is the gap to its sector significant after adjusting for risk? | No, t = 0.56 |
| What drove the return? | About 73% came from a higher valuation, not business growth |
| Do the three reasons pick winners, 2011 to 2025? | No evidence of it. Companies meeting all three trailed the rest by 0.8 points a year (p = 0.62, 4,000 company-years) |
| Does that depend on my choices? | No. Five other versions of the test also show no significant advantage |

Read the paper: [PDF](paper/Right_Stock_Unproven_Reasons.pdf) or [Word](paper/Right_Stock_Unproven_Reasons.docx).

![Return gap by year for companies meeting all three reasons](results/multiyear.png)

Return gap in percentage points over the next 12 months, companies meeting all three reasons minus the rest.

## Run it

Needs Python 3.11 or later and an internet connection. The first run takes a few minutes. Downloads for the multi-year test are kept in `cache/`.

```bash
pip install lxml matplotlib numpy pandas scipy statsmodels pytest
python -m casestudy.run
python -m casestudy.multiyear
python -m pytest
```

The run downloads prices (Yahoo Finance), balance sheet data (SEC) and the June 2024 index list (Wikipedia), then rewrites `results/`. Later runs can differ slightly if a source revises its data.

## What is here

- `casestudy/metrics.py`: performance, attribution, alpha and the group test
- `casestudy/sources.py`: downloads
- `DESIGN.md`: the multi-year rules, written before the results, and every later change
- `casestudy/run.py`: the PANW case and the 2024 test
- `casestudy/multiyear.py`: the 15-year test
- `data/`: PANW inputs, the 15 index list versions, SEC tickers and excluded price histories
- `results/`: the computed numbers, the charts and the company tables

## Limits

The recommendation was chosen because it worked. The main test covers 53% of index member-years, because free data misses many companies. It would reliably detect only a gap of about 6 points a year, so a small advantage could exist. The paper lists the rest.

Code and drafting were done with the help of Claude (Anthropic). This is a review of a past call, not investment advice.
