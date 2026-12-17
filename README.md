# Carbon Data Engineering Pipeline (`dbt` + `DuckDB` + `GitHub Actions`)

[![Carbon Data Pipeline CI](https://github.com/rramadhani015/carbon-data-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/rramadhani015/carbon-data-engineering/actions/workflows/ci.yml)

A reproducible, zero-cost ELT data pipeline that ingests global CO₂ and greenhouse gas emissions data, transforms it into an analytics-ready **Star Schema** using **dbt Core** and **DuckDB**, enforces automated data quality tests, and validates every change via **GitHub Actions CI**.

## Architecture

- **Ingestion (`ingestion/fetch_emissions.py`):** Downloads the public Our World in Data CO₂ CSV and loads it into DuckDB (`raw.owid_co2`).
- **Staging (`stg_emissions` view):** Standardizes types, casts numeric metrics, and filters out regional aggregates without valid 3-letter ISO codes.
- **Marts (`dim_country` & `fct_emissions` tables):** Builds an analytics-ready Star Schema with fossil-fuel totals and CO₂ intensity per GDP USD.
- **CI/CD (`GitHub Actions`):** Runs ingestion, `dbt build`, schema tests (`not_null`, `unique`, `relationships`), and custom singular tests on every push to `main`.

```mermaid
flowchart LR
    A["Our World in Data<br/>(Public CO2 CSV)"] -->|"fetch_emissions.py"| B[(DuckDB<br/>raw.owid_co2)]
    B -->|"dbt view"| C["stg_emissions"]
    C -->|"dbt table"| D["dim_country"]
    C -->|"dbt table"| E["fct_emissions"]
    D & E --> F{"dbt test &<br/>GitHub Actions CI"}
```
