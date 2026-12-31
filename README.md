# PANW case study: right stock, unproven reasons

On June 27, 2024 I recommended Palo Alto Networks (PANW) by email. By December 30, 2026 it had returned +207%, against +37% for the S&P 500. No money was invested. This project tests whether that result shows skill.

**Answer: the pick was right, but there is no evidence the reasons were why.**

| Question | Result |
|---|---|
| Did it beat the market? | Yes, +207% against +37% |
| Is the gap to its sector significant after adjusting for risk? | No, t = 0.56 |
| What drove the return? | About 73% came from a higher valuation, not business growth |
| Did the two balance sheet reasons pick winners across the S&P 500? | No, median +27% for stocks that met both, +29% for the rest |

Read the paper: [PDF](paper/Right_Stock_Unproven_Reasons.pdf) or [Word](paper/Right_Stock_Unproven_Reasons.docx).

![Value of $100,000](results/growth.png)

## Run it

Needs Python 3.11 or later and an internet connection. A full run takes about a minute.

```bash
pip install lxml matplotlib numpy pandas statsmodels pytest
python -m casestudy.run
python -m pytest
```

The run downloads prices (Yahoo Finance), balance sheet data (SEC) and the June 2024 index list (Wikipedia), then rewrites `results/`. Later runs can differ slightly if a source revises its data.

## What is here

- `casestudy/metrics.py`: performance, attribution, alpha and the group test
- `casestudy/sources.py`: downloads
- `casestudy/run.py`: runs the study
- `data/company_inputs.json`: PANW sales, shares and cash flow at three dates
- `results/`: the computed numbers, the charts and the 348-company table

## Limits

One recommendation, chosen because it worked, over one 30-month period. 25 of 503 index members lack a full price history. The paper lists the rest.

Code and drafting were done with the help of Claude (Anthropic). This is a review of a past call, not investment advice.
