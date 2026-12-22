# Beginner's guide to this project

This guide explains every phase: what we built, why, how to run it, what you should see, and what to do when something goes wrong. Keep the code open beside it.

**Before every session**, open PowerShell in the project folder and activate the environment:

```powershell
cd C:\path\to\ecommerce-sales-analysis
.\.venv\Scripts\Activate.ps1
```

`(.venv)` at the start of the line means it worked.

**How data flows through the project**

```
UCI website → data/raw → cleaning → data/processed → analysis + RFM → notebook
                                                                    → report
                                                                    → dashboard
```

---

## Phase 1: Setup and data

**What and why.** A folder structure, a virtual environment and the raw data. A virtual environment keeps this project's packages apart from other projects, so an update elsewhere cannot break it.

**Files:** `src/config.py`, `src/download_data.py`, `requirements.txt`, `.gitignore`

**Run:** `python -m src.download_data`

**Expected:** `Rows: 541,909`, `Columns: 8`, then `Phase 1 check passed`.

**Key idea.** `PROJECT_ROOT = Path(__file__).resolve().parents[1]` finds the project folder from the file's own location. A path such as `C:\Users\me\...` would fail on every other computer.

---

## Phase 2: Cleaning

**What and why.** Turn raw data into data we can trust. Every later number depends on this step.

**File:** `src/data_cleaning.py`

**Run:** `python -m src.data_cleaning`

**Expected:** a table of cleaning steps, four `PASS` lines, `Clean rows: 519,750` and `Revenue: £9,824,081.92`.

### Each decision and its effect

| Problem | Decision | Effect on the analysis |
|---|---|---|
| 135,080 rows have no customer ID | Keep them for sales, skip them for customers | Deleting them would lose 15.4% of revenue. Inventing IDs would create fake customers |
| Exact duplicates | Remove | Stops the same line being counted twice |
| Invoices starting with `C` | Move to `cancellations.parquet` | They are not sales, but we still need them for the cancellation rate |
| Sales that were later cancelled in full | Remove the original sale too | Removes £454K that was never kept |
| Quantity or price of zero or less | Remove | These are stock corrections, free items and bad debts |
| Postage, bank charges, Amazon fees, manual entries | Remove | "Postage" should not appear as a top product |
| Same product with several spellings | Use its most common name | One product gives one bar in a chart |

### Important code

- `find_reversed_sales()` is the most advanced part. `pd.merge_asof` joins each cancellation to the **latest earlier** sale with the same customer, product and quantity.
- `add_features()` creates `Revenue = Quantity × UnitPrice` and the year, month, day, weekday and hour columns.
- `check_clean()` stops the program if the result breaks a rule. Bad data fails loudly instead of silently producing wrong charts.
- We save as **Parquet**, not CSV. It is smaller, loads faster and remembers data types such as dates.

---

## Phase 3: Exploratory analysis

**What and why.** Answer the basic questions: how much, when, what, where and who.

**Files:** `src/analysis.py`, `notebooks/01_exploratory_analysis.ipynb`

**Run:** `jupyter notebook`, open the file in `notebooks`, then choose **Run → Run All Cells**.

**Expected:** every cell shows a number, table or chart, with no red error boxes.

### The formulas

| Metric | Formula | Meaning |
|---|---|---|
| Total revenue | sum of quantity × price | Money from products |
| Orders | number of different invoice numbers | One invoice has many rows, so counting rows would be wrong |
| Average order value | revenue ÷ orders | Typical basket size |
| Revenue per customer | revenue from known customers ÷ known customers | Average customer worth |
| Repeat rate | customers with 2+ orders ÷ all customers | Loyalty |
| Cumulative share | running total of revenue ÷ total revenue | Shows concentration |

**Key idea.** The notebook, report and dashboard all use the same functions in `analysis.py`. If a formula changes, it changes everywhere.

---

## Phase 4: RFM segmentation

**What and why.** Customers are not equally valuable. RFM groups them so each group can be treated differently.

**File:** `src/rfm.py` (results are shown in the notebook, report and dashboard)

### The mathematics

1. **Recency** = (day after the last sale in the data) − (customer's last order). Lower is better.
2. **Frequency** = number of different invoices. Higher is better.
3. **Monetary** = total spent. Higher is better.
4. **Score** = ceil(percentile rank × 5). A customer ahead of 90% of others gets ceil(0.9 × 5) = 5.
5. **FM** = (F score + M score) ÷ 2.

| Segment | Rule, checked in this order | What to do |
|---|---|---|
| Champions | R ≥ 4 and FM ≥ 4 | Reward |
| Loyal Customers | R ≥ 3 and FM ≥ 3 | Recommend more |
| Potential Loyalists | R ≥ 3 | Encourage the next order |
| At Risk | FM ≥ 3 | Win back now |
| Hibernating | everyone else | Spend little |

**Worked example.** A customer with R = 2, F = 4, M = 5 has FM = 4.5. R is below 3, so the first three rules fail. FM is at least 3, so the customer is **At Risk**: valuable, but quiet lately.

**Why no customer has F = 2.** Customers with one order all share the same rank and get F = 1. The group is so large that the next customers already rank high enough for F = 3. Giving equal customers equal scores is fairer than splitting them at random.

---

## Phase 5: Dashboard

**What and why.** An interactive website that lets anyone explore the results without Python.

**Files:** everything in `dashboard/`, and the colours in `.streamlit/config.toml`

**Run:** `streamlit run dashboard/app.py`

**Expected:** your browser opens `http://localhost:8501`. Press `Ctrl+C` in PowerShell to stop.

**How to check it.** Choose **Germany** in the country filter. Total revenue should change to **£203,849** and orders to **443**.

### Important code

- Streamlit runs the whole script again after every click. `@st.cache_resource` keeps the data in memory, so it is loaded only once.
- `apply_filters()` in `ui.py` is the only place where filters are applied. Every page calls `page_view()`, so all pages follow the same filters.
- Each page asks `analysis.py` for numbers and `charts.py` for pictures. This is called *separation of concerns*.
- RFM segments always use the full history, so a customer keeps the same label when you change the dates.

---

## Phase 6: Business insights

**What and why.** Charts show what happened. Insights say what it means and what to do.

**Files:** `src/insights.py`, `src/make_report.py`

**Run:** `python -m src.make_report`

**Expected:** `Charts saved: 7` and a new `reports/business_insights.md`.

**Key idea.** The text contains no typed-in numbers. Python calculates each one, so the report is still right if the data changes.

---

## Phase 7: Tests and documentation

**What and why.** Tests check the code automatically, so you can change things without fear.

**Run:** `python -m pytest`

**Expected:** `26 passed`.

- `tests/test_pipeline.py` checks the cleaning rules on a few hand-made rows.
- `tests/test_dashboard.py` opens every page and checks that filters change the KPIs.

---

## Phase 8: Publish on GitHub and Streamlit Cloud

**Git** records versions of your project on your computer. **GitHub** stores a copy online. **Streamlit Community Cloud** runs the dashboard from GitHub for free.

### Step 1: Create an empty repository

1. Sign in at [github.com](https://github.com) and choose **New repository**.
2. Name it `ecommerce-sales-analysis` and select **Public**.
3. Do **not** add a README, .gitignore or licence, because the project already has its files.

### Step 2: Upload the project

The first version is already saved (committed). Replace `YOUR-USERNAME`:

```powershell
git remote add origin https://github.com/YOUR-USERNAME/ecommerce-sales-analysis.git
git push -u origin main
```

A browser window asks you to sign in. Refresh the GitHub page afterwards to see your files.

> Git commits contain your name and email address, and these become public. To hide your email, turn on **Settings → Emails → Keep my email addresses private** on GitHub and copy the `noreply` address shown there. Then, **before** you push, run:
>
> ```powershell
> git config user.email "YOUR-NOREPLY-ADDRESS"
> git rebase --root --exec "git commit --amend --reset-author --no-edit"
> ```

### Step 3: Deploy

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Choose **Create app**, then deploy from GitHub.
3. Select your repository, branch `main`, and main file `dashboard/app.py`.
4. In **Advanced settings**, choose Python **3.13**.
5. Choose **Deploy**. The first start takes a few minutes.

### Step 4: Add the link and update

Put the live link at the top of `README.md`, then save and upload the change:

```powershell
git add README.md
git commit -m "Add live dashboard link"
git push
```

Use the same three commands for every future change.

---

## Common errors

| Error | Cause | Solution |
|---|---|---|
| `running scripts is disabled on this system` | Windows blocks activation scripts | `Set-ExecutionPolicy -Scope Process Bypass`, then activate again |
| `No module named 'src'` | Wrong folder | `cd` to the project folder |
| `No module named 'pandas'` | Environment not active | Activate it, then `pip install -r requirements-dev.txt` |
| `Raw data not found` | Phase 1 was skipped | `python -m src.download_data` |
| `PermissionError` | The file is open in Excel | Close Excel |
| `Port 8501 is not available` | A dashboard is already running | Stop it with `Ctrl+C`, or add `--server.port 8502` |
| Dashboard shows an error after you edit a file in `dashboard` or `src` | Old code is still in memory | Stop with `Ctrl+C` and start again |
| `remote origin already exists` | The address was already added | `git remote set-url origin <address>` |
| Streamlit Cloud: `ModuleNotFoundError` | A package is missing | Add it to `requirements.txt`, commit and push |

---

## Interview practice

**"Tell me about this project."**
"I analysed 540,000 transactions from a UK online retailer. I built a cleaning pipeline, segmented customers with RFM and created an interactive dashboard. I found that the top 10% of customers bring in 60% of known-customer revenue, and that 551 previously valuable customers had gone quiet."

**"What was the hardest part?"**
"Cancellations. They are separate rows, so removing only them leaves the original sale. One order of £168,000 was cancelled after 12 minutes and would have looked like a top product. I matched cancellations to their sales by customer, product and quantity."

**"Why did you keep rows without a customer ID?"**
"They are real sales, worth 15% of revenue. I kept them for sales analysis and left them out of customer analysis."

**"Why RFM and not machine learning?"**
"RFM is easy to explain and act on. K-means clustering would be a good next step, to compare its groups with my rules."

**"What are the limits?"**
"One year cannot prove seasonality, there are no costs so I cannot measure profit, and partial returns are not deducted."

**"Did you use AI tools?"**
Answer honestly, and be ready to explain any part of the code. Before an interview, change something yourself: add a KPI, a chart or a segment rule.

## Ideas for your next version

- Deduct partial returns from revenue.
- Show monthly cohort retention: what share of new customers come back in later months.
- Compare RFM with K-means clustering.
- Find products that are often bought together.
