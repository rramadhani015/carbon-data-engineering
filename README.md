# **Carbon Data Engineering Pipeline (dbt \+ DuckDB \+ GitHub Actions)**

[![Carbon Data Pipeline CI](https://github.com/rramadhani015/carbon-data-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/rramadhani015/carbon-data-engineering/actions/workflows/ci.yml)

A reproducible, zero-cost ELT data pipeline that ingests global CO₂ and greenhouse gas emissions data, transforms it into an analytics-ready **Star Schema** using **dbt Core** and **DuckDB**, enforces automated data quality tests, and validates every change via **GitHub Actions CI**.

## **Snapshot**

* **Source Volume:** 56,269 raw rows ingested idempotently via Python (requests → DuckDB).  
* **Models Built:** 1 staging view (stg\_emissions), 1 dimension table (dim\_country), and 1 fact table (fct\_emissions).  
* **Data Quality:** 12 automated checks (not\_null, unique, referential integrity, and non-negative CO₂ assertions) passing in under 1 second.

## **Architecture**

* **Ingestion (ingestion/fetch\_emissions.py):** Downloads the public Our World in Data CO₂ CSV and loads it into DuckDB (raw.owid\_co2).  
* **Staging (stg\_emissions view):** Standardizes types, casts numeric metrics, and filters out regional aggregates without valid 3-letter ISO codes.  
* **Marts (dim\_country & fct\_emissions tables):** Builds an analytics-ready Star Schema with fossil-fuel totals and CO₂ intensity per GDP USD.  
* **CI/CD (GitHub Actions):** Runs ingestion, dbt build, schema tests (not\_null, unique, relationships), and custom singular tests on every push to main.


```mermaid
flowchart LR
    A["Our World in Data<br/>(Public CO2 CSV)"] -->|"fetch_emissions.py"| B[(DuckDB<br/>raw.owid_co2)]
    B -->|"dbt view"| C["stg_emissions"]
    C -->|"dbt table"| D["dim_country"]
    C -->|"dbt table"| E["fct_emissions"]
    D & E --> F{"dbt test &<br/>GitHub Actions CI"}
```


## **Design Decisions & Trade-offs**

* **Why DuckDB instead of Snowflake/BigQuery here?** Enables fast, zero-cost, reproducible CI execution directly in GitHub Actions without cloud credential overhead.  
* **Why Star Schema (dim\_country \+ fct\_emissions)?** Separates static ISO metadata from time-series metrics to keep downstream aggregations clean and prevent double-counting regional aggregates.  
* **Idempotency:** Re-running fetch\_emissions.py replaces raw.owid\_co2 cleanly, making the pipeline safe to schedule or retry.

## **Quickstart**

1. git clone \[https\://github.com/rramadhani015/carbon-data-engineering.git\](https\://github.com/rramadhani015/carbon-data-engineering.git) && cd carbon-data-engineering  
2. python3 \-m venv .venv && source .venv/bin/activate && pip install \-r requirements.txt  
3. python ingestion/fetch\_emissions.py  
4. cd dbt\_project && dbt build \--profiles-dir .

## **Project Structure**

* .github/workflows/ci.yml — Automated ingestion, dbt build, and test workflow  
* ingestion/fetch\_emissions.py — Idempotent Python extraction script  
* dbt\_project/models/staging/ — Source declarations and stg\_emissions view  
* dbt\_project/models/marts/ — dim\_country, fct\_emissions, and schema.yml  
* dbt\_project/tests/ — Custom business-logic assertions (assert\_non\_negative\_co2.sql)  
* requirements.txt — Python dependencies

