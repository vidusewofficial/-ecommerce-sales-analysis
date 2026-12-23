# E-Commerce Sales Analysis

An end-to-end data science project: it cleans 541,909 real retail transactions, analyses sales and customers, and presents the results in an interactive six-page dashboard.

**Live dashboard:** https://ecommerce-sales-analysis-vidusew.streamlit.app/

![Executive Overview](assets/screenshots/overview.png)

## Objectives

- Turn messy transaction data into a reliable dataset, with every cleaning decision recorded.
- Find what sells, when, where and to whom.
- Group customers by value using RFM segmentation.
- Turn the results into recommendations a business could act on.

## Key findings

All numbers come from the cleaned data. The [business insights report](reports/business_insights.md) has the full list with recommendations.

| Question | Finding |
|---|---|
| How big is the business? | £9.82M product revenue from 19,648 orders; average order £500 |
| When are sales highest? | November 2011: £1.44M, 84% above the average full month |
| What sells best? | REGENCY CAKESTAND 3 TIER by revenue (£170.2K); POPCORN HOLDER by units (56,676) |
| Is revenue concentrated? | 22% of products make 80% of revenue. The top 10% of customers bring in 60% of known-customer revenue |
| Which markets matter? | The UK brings in 84.7%, followed by the Netherlands (£283.4K) from only 9 known customers |
| Do customers return? | 65% ordered more than once, and they bring in 93% of known-customer revenue |
| Where is the opportunity? | 551 "At Risk" customers spent £801.9K in the past but have not ordered recently |

### A data problem that is easy to miss

Cancellations appear as separate rows, so deleting only those rows leaves the original sale behind. One order for 80,995 units (£168,470) was cancelled 12 minutes later. With simple cleaning, that item would rank as a top product although nobody kept one. This project matches cancellations to the original sales and removes both.

## Dashboard

| Page | What it answers |
|---|---|
| Executive Overview | How is the business doing overall? |
| Sales Performance | When do customers buy? |
| Product Analysis | What sells and what does not? |
| Customer Analysis | Who are the valuable customers, and who is leaving? |
| Geographic Analysis | Where do sales come from? |
| Business Insights | What should the business do next? |

Date, country and product filters apply to every page. You can also filter by customer segment, look up a single customer, and download the filtered data as CSV.

| | |
|---|---|
| ![Sales Performance](assets/screenshots/sales.png) | ![Product Analysis](assets/screenshots/products.png) |
| ![Customer Analysis](assets/screenshots/customers.png) | ![Geographic Analysis](assets/screenshots/geography.png) |

## Dataset

[Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) from the UCI Machine Learning Repository: transactions of a UK online gift retailer, many of whose customers are wholesalers, from 1 December 2010 to 9 December 2011. It has 541,909 rows and 8 columns.

## Technologies

Python, Pandas, NumPy, Matplotlib, Seaborn, Plotly, Streamlit, pytest, Git, GitHub and Streamlit Community Cloud.

## Run it on your computer

You need Python 3.12 or newer. These commands are for Windows PowerShell; on macOS or Linux, activate with `source .venv/bin/activate`.

```powershell
git clone <your-repository-url>
cd ecommerce-sales-analysis
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
streamlit run dashboard/app.py
```

The cleaned data is included, so the dashboard works straight away. To rebuild everything from the original file:

```powershell
python -m src.download_data    # download the raw data
python -m src.data_cleaning    # clean it
python -m src.make_report      # create the charts and report
python -m pytest               # run the tests
```

## Folder structure

```
ecommerce-sales-analysis/
├── .streamlit/config.toml     dashboard colours and fonts
├── assets/                    logo, design reference and screenshots
├── dashboard/
│   ├── app.py                 start here: sidebar, filters and navigation
│   ├── app_pages/             one file per page
│   ├── charts.py              Plotly charts
│   └── ui.py                  data loading, filters and cards
├── data/
│   ├── raw/                   original file (downloaded, not stored in Git)
│   └── processed/             cleaned data and cleaning log
├── docs/BEGINNER_GUIDE.md     step-by-step explanation of the whole project
├── notebooks/                 exploratory data analysis
├── reports/                   business insights report and charts
├── src/
│   ├── config.py              file paths and settings
│   ├── download_data.py       get the data
│   ├── data_cleaning.py       clean the data
│   ├── analysis.py            sales calculations
│   ├── rfm.py                 customer segments
│   ├── insights.py            findings and recommendations
│   └── make_report.py         static charts and report
├── tests/                     automatic checks
├── requirements.txt           packages for the dashboard
└── requirements-dev.txt       the same, plus notebook and testing tools
```

## Methodology

**Cleaning.** Each step and its effect is saved in [`cleaning_log.csv`](data/processed/cleaning_log.csv).

| Step | Rows removed | Why |
|---|---|---|
| Exact duplicates | 5,268 | Identical in every column, so most likely entered twice |
| Cancelled lines | 9,251 | Not sales; kept in a separate file for cancellation analysis |
| Zero or negative quantity or price | 2,512 | Stock corrections, free items and bad debts |
| Sales later cancelled in full | 2,895 | The money was not kept |
| Postage, fees and adjustments | 2,233 | Not products |

The 131,418 remaining rows without a customer ID are kept for sales analysis and left out of customer analysis.

**RFM segmentation.** Recency (days since the last order), frequency (number of orders) and monetary value (total spent) are each scored from 1 to 5 by percentile rank. Rules on the scores create five segments: Champions, Loyal Customers, Potential Loyalists, At Risk and Hibernating.

## Limitations

- One year of data can describe a seasonal pattern but cannot prove that it repeats.
- December 2011 has only 9 days, so it is left out of month comparisons.
- There are no costs in the data, so findings are about revenue, not profit.
- 15.4% of revenue has no customer ID and is missing from customer metrics.
- Partial returns are not deducted. Only sales cancelled in full are removed.
- RFM segments compare customers with each other and depend on the chosen rules.
- Recommendations are ideas to test, not proven effects.

## Credits

Created by Vidushi Sewmika.

Data: Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
