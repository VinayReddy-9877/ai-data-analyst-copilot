#  AI Data Analyst Copilot

An end-to-end analytics application that combines **data ingestion, SQL analysis, data quality, statistical testing, forecasting, visualization, and AI-assisted natural-language querying** in one auditable Streamlit workspace.

The application accepts **CSV, Excel, and Parquet** files, registers them as queryable DuckDB tables, validates SQL with SQLGlot, and uses the **Gemini API** to translate business questions into structured SQL. Statistical calculations and forecasting remain deterministic Python workflows so the analytical logic stays explainable and reproducible.

---

## Application Preview

![ AI Data Analyst Copilot](docs/screenshots/copilot_home.png)

### SQL Lab

![SQL Lab](docs/screenshots/SQL%20Lab.png)

### Forecasting

![Forecasting](docs/screenshots/ForeCasting.png)

---

## Project Highlights

- Upload and analyze **CSV, XLSX, XLS, and Parquet** files.
- Load **multi-sheet Excel workbooks** as separate queryable tables.
- Handle common spreadsheet issues such as blank rows, blank columns, report-title rows, messy headers, and special characters.
- Profile datasets for **missing values, duplicates, cardinality, data types, completeness, and numeric outliers**.
- Use **DuckDB** for fast in-process SQL analysis.
- Use **SQLGlot AST parsing** to validate SQL before execution.
- Block unsafe **DDL/DML**, multi-statement SQL, external file scans, and unregistered table references.
- Use the **Gemini API** for natural-language-to-SQL generation and grounded result summaries.
- Show generated SQL alongside results for auditability.
- Use lexical schema retrieval and reusable metric definitions to reduce schema ambiguity.
- Run deterministic **correlation analysis, Welch's t-test, two-proportion z-test, and time-series forecasting**.
- Visualize analytical results in Streamlit.
- Track query activity through a session audit trail.
- Export analytical results for further analysis.
- Include Pytest coverage, GitHub Actions CI, and Docker packaging.
- Include a reproducible **Olist e-commerce case study** with real business findings.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| File Handling | openpyxl, xlrd, PyArrow |
| SQL Engine | DuckDB |
| SQL Validation | SQLGlot |
| AI | Gemini API |
| Statistics | SciPy |
| Forecasting | Statsmodels |
| Visualization | Streamlit, Plotly |
| Testing | Pytest |
| CI | GitHub Actions |
| Deployment | Docker, Docker Compose |

---

## How the Application Works

```text
CSV / Excel / Parquet
        |
        v
   Data Loader
   - file detection
   - multi-sheet Excel
   - header detection
   - identifier cleanup
        |
        v
  Pandas DataFrames
     |             |
     |             +----------------------+
     v                                    v
Data Profiling                       DuckDB Engine
Data Quality                         SQLGlot Validator
     |                                    ^
     v                                    |
Schema Catalog                           |
     |                                    |
Lexical Schema Retrieval                 |
     |                                    |
Semantic Metric Context                  |
     |                                    |
     +--------> Gemini SQL Plan ----------+
                    |
                    v
               Visible SQL
                    |
                    v
               DuckDB Query
                    |
                    v
                Results
               /       \
              v         v
         Visualization  Gemini Summary

Deterministic analytics:
Correlation | Welch t-test | Two-proportion z-test | Forecasting
```

---

# Application Workspaces

## 1. Ask Copilot

The main workspace lets users ask business questions in plain English.

Example questions:

```text
Which state has the highest late-delivery rate?
Which product category generated the highest order value?
How do review scores differ between late and on-time deliveries?
Show the monthly order trend.
```

Typical flow:

```text
Business Question
      |
      v
Question Router
      |
      v
Relevant Schema Retrieval
      |
      v
Semantic Metric Context
      |
      v
Gemini SQL Generation
      |
      v
SQLGlot Safety Validation
      |
      v
DuckDB Execution
      |
      v
Result + Chart + Narrative
```

Generated SQL remains visible so the analysis can be reviewed, explained, and reproduced.

---

## 2. Executive Dashboard

The dashboard provides a quick analytical overview of the active dataset.

Depending on the available fields, it can surface:

- total rows or orders
- number of columns
- data quality score
- average review score
- late-delivery rate
- monthly order trends
- state-level delivery risk
- business value metrics

Dashboard calculations are derived directly from the loaded data.

---

## 3. Data Quality

The Data Quality workspace profiles each uploaded table.

Checks include:

- row and column counts
- missing values
- duplicate rows
- data types
- cardinality
- completeness
- constant columns
- numeric outliers
- sample values
- schema catalog

The application also reports a transparent project-specific data-health score:

```text
0.60 × completeness
+ 0.25 × (100 - duplicate-row %)
+ 0.15 × (100 - constant-column %)
```

This score is used as an internal prioritization metric and is not presented as an external industry standard.

Boolean columns are profiled as categorical/binary fields and are not subjected to IQR arithmetic.

---

## 4. SQL Lab

The SQL Lab allows users to write manual DuckDB queries against uploaded tables.

Example:

```sql
SELECT
    customer_state,
    COUNT(DISTINCT order_id) AS total_orders
FROM olist_orders
GROUP BY customer_state
ORDER BY total_orders DESC;
```

Manual SQL uses the same safety layer as AI-generated SQL.

### Allowed

```sql
SELECT *
FROM orders
LIMIT 20;
```

### Blocked

```sql
DROP TABLE orders;

DELETE FROM orders;

UPDATE orders
SET review_score = 5;

SELECT *
FROM read_csv_auto('/tmp/private.csv');

SELECT 1;
SELECT 2;
```

---

# SQL Safety

The application uses **SQLGlot** to parse SQL into an Abstract Syntax Tree before DuckDB execution.

The validator checks for:

- multiple statements
- DDL operations
- DML operations
- unsafe commands
- external file-access functions
- references to tables that were not registered from uploaded data

This provides a structural safety gate rather than relying only on text matching.

---

# Gemini-Powered Natural Language to SQL

Gemini is used for two AI-assisted steps:

1. generating structured SQL from a business question
2. producing a plain-English narrative grounded in the query result

The model receives compact schema context and relevant metric definitions instead of unrestricted raw-data access.

```text
Question
  -> route
  -> retrieve relevant schema
  -> retrieve relevant metrics
  -> Gemini SQL plan
  -> SQLGlot validation
  -> DuckDB execution
  -> result
  -> grounded summary
```

The schema lookup is implemented as **lexical retrieval**.

---

# Statistical Analysis

## Correlation

The Statistics workspace supports:

- Pearson correlation
- Spearman correlation
- Kendall correlation

---

## Welch's Two-Sample t-Test

Used for comparing a numeric outcome across two groups without assuming equal variances or equal sample sizes.

The implementation returns:

- group sample sizes
- group means
- mean difference
- t-statistic
- p-value
- degrees of freedom
- confidence interval
- Cohen's d

---

## Two-Proportion z-Test

Used for comparing rates such as:

- conversion rate
- click-through rate
- success rate
- experiment response rate

The hypothesis test uses a pooled standard error under the null hypothesis:

```text
p_pool = (xA + xB) / (nA + nB)

SE_test =
sqrt(
    p_pool × (1 - p_pool) ×
    (1/nA + 1/nB)
)

z = (pB - pA) / SE_test
```

The confidence interval uses the unpooled standard error:

```text
SE_CI =
sqrt(
    pA × (1 - pA) / nA
    +
    pB × (1 - pB) / nB
)
```

---

# Forecasting

The forecasting workspace builds an exponential-smoothing baseline from a validated time series.

Workflow:

```text
Time-Series Data
      |
      v
Date / Frequency Validation
      |
      v
Complete-Series Preparation
      |
      v
Trend / Seasonal Configuration
      |
      v
Forecast
      |
      v
Approximate Residual Band
```

The displayed interval is based on:

```text
forecast ± z × residual standard deviation
```

It is presented as an approximate residual-based band rather than a calibrated probabilistic interval.

---

# Real-Data Case Study — Olist E-commerce

The project includes a reproducible case study using the public Brazilian Olist e-commerce dataset.

## Dataset Scale

```text
Total orders:      99,441
Delivered orders:  96,470
Late orders:        7,826
```

---

## Key Findings

### Late Delivery

```text
Late-delivery rate: 8.11%
```

7,826 of 96,470 delivered orders arrived after the estimated delivery date.

---

### Review Score Difference

Average review score:

```text
Late deliveries:     2.57 / 5
On-time deliveries:  4.29 / 5
```

Difference:

```text
1.73 review-score points lower for late deliveries
```

Welch's t-test:

```text
t-statistic = -89.38
p-value < 0.001
95% CI = [-1.767, -1.691]
Cohen's d = -1.45
```

The result shows a strong association between late delivery and lower customer review scores.

---

### State-Level Delivery Risk

Among states with at least 500 delivered orders:

```text
Maranhão (MA)
Late-delivery rate: 19.67%
Delivered orders:   717
```

This is more than twice the overall platform late-delivery rate.

---

### Seller-Level Delivery Risk

Among sellers with at least 100 delivered orders, the highest observed late-delivery rate was:

```text
Late-delivery rate:      23.14%
Delivered seller-orders: 389
```

This identifies a clear seller-level operational hotspot for further investigation.

---

### Product Category Value

Highest category by item price plus freight value:

```text
health_beauty
Value: 1,441,248.07 dataset currency units
```

---

### Peak Order Month

```text
November 2017
Orders: 7,544
```

---

## Six-Period Order Forecast

The monthly forecasting series uses complete observations through August 2018.

Sparse collection-boundary months are excluded from the training input so they do not dominate the estimated trend.

Training window:

```text
2016-10 to 2018-08
22 monthly observations
```

Forecast:

| Month | Forecast Orders |
|---|---:|
| 2018-09 | 6,087 |
| 2018-10 | 5,915 |
| 2018-11 | 5,743 |
| 2018-12 | 5,571 |
| 2019-01 | 5,400 |
| 2019-02 | 5,228 |

Because the training window contains fewer than 24 complete monthly observations, annual seasonality is not forced into the baseline model.

---

## Business Recommendation

The analysis suggests prioritizing operational investigation in the highest-risk states and sellers before applying platform-wide delivery changes.

Recommended next steps:

- review seller fulfillment performance
- investigate carrier and route-level delays
- compare delay patterns by geography
- monitor sellers with consistently high late-delivery rates
- track review-score changes after logistics interventions
- test more realistic delivery-date estimates where appropriate

The late-delivery and review-score relationship is described as an **association**, not proof of causality.

---

# Run the Olist Case Study

Download the public dataset:

```powershell
python scripts\download_olist.py
```

Prepare the order-level Streamlit demo:

```powershell
python scripts\prepare_olist_demo.py
```

Run the case study:

```powershell
python scripts\run_olist_case_study.py
```

Generated analytical outputs are written to:

```text
artifacts/
```

Typical outputs include:

```text
olist_findings.json
olist_order_forecast.csv
olist_state_delivery.csv
olist_seller_delivery.csv
olist_category_value.csv
```

---

# Project Structure

```text
ai-data-analyst-copilot/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── app/
│   └── streamlit_app.py
│
├── artifacts/
│
├── config/
│   └── metrics.yml
│
├── data/
│
├── docs/
│   └── screenshots/
│       ├── copilot_home.png
│       ├── SQL Lab.png
│       └── ForeCasting.png
│
├── evaluation/
│   └── questions.yml
│
├── sample_data/
│
├── scripts/
│   ├── download_olist.py
│   ├── prepare_olist_demo.py
│   ├── run_evaluation.py
│   └── run_olist_case_study.py
│
├── src/
│   ├── __init__.py
│   ├── audit.py
│   ├── data_loader.py
│   ├── data_quality.py
│   ├── experiment_analysis.py
│   ├── forecasting.py
│   ├── llm_agent.py
│   ├── orchestrator.py
│   ├── profiler.py
│   ├── router.py
│   ├── schema_retrieval.py
│   ├── semantic_layer.py
│   ├── sql_engine.py
│   ├── statistics.py
│   └── visualization.py
│
├── tests/
│
├── .env.example
├── .gitignore
├── case_study.md
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── README.md
└── requirements.txt
```

Local runtime folders such as `.venv/`, `.pytest_cache/`, and `__pycache__/` should remain outside Git version control.

---

# Setup

## Windows PowerShell

Open the folder that directly contains:

```text
app/
src/
scripts/
requirements.txt
```

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Upgrade pip:

```powershell
python -m pip install --upgrade pip
```

Install dependencies:

```powershell
python -m pip install -r requirements.txt --index-url https://pypi.org/simple
```

---

## Gemini API Configuration

Set the Gemini API key in the same PowerShell session:

```powershell
$env:GEMINI_API_KEY="your_api_key_here"
```

Optional model override:

```powershell
$env:GEMINI_MODEL="your_gemini_model"
```

Verify that the key is available:

```powershell
python -c "import os; print('Gemini configured:', bool(os.getenv('GEMINI_API_KEY')))"
```

Expected output:

```text
Gemini configured: True
```

Never commit a real API key to GitHub.

---

# Run the Streamlit App

From the project folder containing the `app` directory:

```powershell
python -m streamlit run app\streamlit_app.py
```

or:

```powershell
streamlit run app\streamlit_app.py
```

The application will normally be available at:

```text
http://localhost:8501
```

Stop it with:

```text
Ctrl + C
```

---

# Run Tests

```powershell
pytest -q
```

The test suite covers core project components including:

- SQL validation
- registered-table controls
- data ingestion
- Excel handling
- profiling
- data quality
- statistical functions
- forecasting
- experiment calculations
- schema retrieval
- routing
- visualization
- audit behavior

---

# Router Evaluation

Run:

```powershell
python scripts\run_evaluation.py
```

The evaluation question set is stored in:

```text
evaluation/questions.yml
```

This evaluation is used as regression testing for the deterministic question router.

---

# GitHub Actions

The repository includes a GitHub Actions workflow under:

```text
.github/workflows/
```

The workflow can run automated checks when code is pushed or a pull request is opened.

After publishing the repository, a CI badge can be added using the actual GitHub repository path:

```markdown
![tests](https://github.com/<username>/<repo>/actions/workflows/tests.yml/badge.svg)
```

---

# Docker

Run the application with Docker Compose:

```bash
docker compose up --build
```

Streamlit is exposed on:

```text
8501
```

---

# Why This Project Is Relevant to Data Analysis

The project combines core data analyst responsibilities in one workflow:

- data ingestion
- Excel handling
- data cleaning
- data profiling
- SQL analysis
- data quality
- statistical analysis
- KPI analysis
- business trend analysis
- forecasting
- visualization
- business insight generation
- result validation

Gemini acts as an analytical interface on top of these components rather than replacing the underlying analytical logic.

---

# Interview Summary

**Problem:** Analysts often move between spreadsheets, SQL, Python scripts, statistics, forecasting, and reporting. AI can accelerate that workflow, but analytical outputs are difficult to trust when generated SQL and calculations are hidden.

**Approach:** The application loads CSV, Excel, and Parquet data, profiles quality, registers tables in DuckDB, retrieves relevant schema context, and uses Gemini to generate structured SQL. Every query passes SQLGlot validation before execution, while statistics and forecasting remain deterministic Python functions.

**Result:** The Olist case study analyzed **99K+ real e-commerce orders**, identified an **8.1% late-delivery rate**, measured a **1.73-point lower review score for late orders**, identified state and seller delivery-risk hotspots, and generated a six-period order forecast from validated monthly data.

---

# Resume Summary

** AI Data Analyst Copilot** | Python, SQL, DuckDB, SQLGlot, Gemini API, Streamlit, Pandas, SciPy, Statsmodels

- Built an AI-assisted data analysis application for CSV, Excel, and Parquet with data profiling, SQL analysis, multi-sheet Excel ingestion, and auditable natural-language-to-SQL.
- Analyzed **99K+ Olist e-commerce orders** and identified an **8.1% late-delivery rate** associated with a **1.73-point lower review score** for late orders (**Cohen's d = -1.45**).
- Identified state- and seller-level delivery hotspots with approximately **2–3× the overall late-delivery rate** and generated a validated **6-period order forecast**.
- Added SQLGlot safety controls, automated tests, GitHub Actions CI, and Docker for reproducible analytical workflows.

---

# Analytical Boundaries

The project keeps its claims narrow and explainable:

- lexical schema retrieval is not presented as vector RAG
- the deterministic router is not presented as a multi-agent system
- the custom data-health score is not presented as an industry standard
- late delivery and review score are described as associated, not proven causal
- forecast residual bands are not presented as calibrated probabilistic intervals

---

## Author

**Vinay Reddy**  
Data Analyst | SQL | Python | Excel | Power BI | Tableau | AI-Assisted Analytics
