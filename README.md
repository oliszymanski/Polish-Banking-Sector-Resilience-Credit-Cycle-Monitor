# Poland Banking Sector Resilience & Credit Cycle Monitor

An end-to-end analytics engineering pipeline and executive Streamlit dashboard tracking the Polish banking sector's credit cycle, lending momentum, balance-sheet funding, asset quality, and supervisory capital/liquidity resilience[cite: 6, 7, 8, 9, 10]. Built with Python (`3.12`), SQL Server (`PolandBankingAnalytics`), `dbt Core` (`dbt-sqlserver`), `pytest`, and Streamlit/Plotly[cite: 6, 7, 8, 9, 10].

---

## Dashboard & Analytical Views

### 1. Executive Overview, KPI Strip & Credit Cycle Momentum
Tracks total sector loans (`PLN bn`), total deposits (`PLN bn`), loan-to-deposit ratio (`%`), NPL ratio (`%`), Total Capital Ratio (`TCR %`), and sector `ROE %` alongside YoY credit growth, 3-month annualized momentum, and balance-sheet funding[cite: 7].

![Credit Cycle & Lending Momentum](images/Pastedimage.png)

### 2. Capital & Liquidity Resilience (Supervisory Floors)
Monitors liquidity buffers (`LCR` and `NSFR` against the `100.0%` Basel III / KNF floor) alongside capital adequacy (`TCR`) and return on equity (`ROE`)[cite: 8].

![Capital & Liquidity Resilience](images/Pastedimage(2).png)

### 3. Asset Quality & Household Mortgage Exposure
Visualizes non-performing loan (`NPL`) trajectory alongside household mortgage stock (`PLN bn`) and share of total sector loans (`%`)[cite: 9].

![Asset Quality & Mortgage Exposure](images/Pastedimage(3).png)

### 4. Executive Ledger & CSV Export
Provides a filterable monthly reporting table with formatted financial metrics and one-click CSV export for risk and executive review[cite: 10].

![Executive Ledger & Export](images/Pastedimage(4).png)

---

## Project Structure

```text
Polish-Banking-Sector-Resilience-Credit-Cycle-Monitor/
├── app/
│   └── app.py                        # Streamlit + Plotly executive dashboard
├── images/
│   ├── Pasted image.png              # Credit Cycle & Lending Momentum tab
│   ├── Pasted image (2).png          # Capital & Liquidity Resilience tab
│   ├── Pasted image (3).png          # Asset Quality & Mortgage Exposure tab
│   └── Pasted image (4).png          # Executive Ledger & Export tab
├── logs/                             # Runtime & dbt logs
├── poland_banking_monitor/           # dbt Core project (staging, intermediate, marts)
│   ├── analyses/
│   ├── macros/
│   │   └── generate_schema_name.sql
│   ├── models/
│   │   ├── intermediate/
│   │   │   └── int_credit_cycle_metrics.sql
│   │   └── staging/
│   │       ├── schema.yml
│   │       ├── sources.yml
│   │       └── stg_knf_banking_sector.sql
│   ├── seeds/
│   ├── snapshots/
│   ├── tests/
│   └── dbt_project.yml
├── sql/
│   └── 00_init_database.sql          # Database & schema initialization script
├── src/
│   ├── extractors/
│   │   ├── base.py                   # Extractor base abstractions
│   │   └── finwire_extractor.py      # Market/financial extractor implementation
│   ├── __init__.py
│   ├── config.py                     # Environment-driven configuration
│   ├── database.py                   # SQL Server gateway & idempotent writes
│   ├── exceptions.py                 # Domain & ingestion exceptions
│   ├── orchestrator.py               # Pipeline orchestration
│   ├── ports.py                      # Interface / protocol definitions
│   └── seed_knf_sample.py            # KNF monthly sample/seed loader
├── tests/
│   ├── assert_supervisory_ratios_plausible.sql
│   └── test_extractors.py            # Unit tests for extractors
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Architecture & Data Flow

1. **Raw & Ingestion Layer (`raw` schema in `PolandBankingAnalytics`)**:
   - Populated via Python modules in `src/` (including `SQLServerGateway` and `seed_knf_sample.py`) writing to SQL Server on `localhost:1433`[cite: 6].
2. **Staging Layer (`staging` schema)**:
   - Views (`stg_knf_banking_sector`, etc.) that standardize dates, normalize metric codes/segments, deduplicate loads, and enforce financial precision (`DECIMAL(18, 4)`)[cite: 6].
3. **Intermediate Layer (`intermediate` schema)**:
   - Analytical tables (`int_credit_cycle_metrics`) computing window metrics (`LAG` over 3-month and 12-month horizons), loan-to-deposit ratios, mortgage share, and NPL changes[cite: 6, 7].
4. **Marts & Presentation Layer (`marts` schema + Streamlit)**:
   - Business-facing tables (`marts.credit_cycle`) classifying credit-cycle regimes and feeding the interactive Streamlit dashboard (`app/app.py`)[cite: 7, 10].

---

## Quickstart & Local Setup

### 1. Environment & Dependencies
Use a Python `3.12` virtual environment (recommended for `dbt-core` / `dbt-sqlserver` compatibility):

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and set your SQL Server credentials:
```bash
cp .env.example .env
export MSSQL_SA_PASSWORD="YourStrongPasswordHere"
```

### 3. Seed Data, Run `dbt`, and Launch the Dashboard
```bash
# Populate raw KNF banking metrics
python -m src.seed_knf_sample

# Build and test dbt models
cd poland_banking_monitor
dbt run
dbt test

# Launch Streamlit monitor from project root
cd ..
streamlit run app/app.py
```


## Testing
Run unit and data quality checks from the project root and `dbt` directory:
```bash
pytest
cd poland_banking_monitor && dbt test
```
