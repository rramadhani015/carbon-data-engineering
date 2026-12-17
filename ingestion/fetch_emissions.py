from pathlib import Path
import duckdb
import requests

DATA_URL = "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv"
RAW_DIR = Path("data/raw")
CSV_PATH = RAW_DIR / "owid_co2_data.csv"
DB_PATH = Path("data/carbon.duckdb")


def download_data() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading emissions dataset from {DATA_URL}...")
    response = requests.get(DATA_URL, timeout=60)
    response.raise_for_status()
    CSV_PATH.write_bytes(response.content)
    print(f"Saved raw CSV to {CSV_PATH} ({len(response.content) / 1_048_576:.2f} MB)")


def load_to_duckdb() -> None:
    print(f"Loading raw CSV into DuckDB at {DB_PATH}...")
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE raw.owid_co2 AS
        SELECT * FROM read_csv_auto('{CSV_PATH.as_posix()}', header=true);
        """
    )
    row_count = con.execute("SELECT COUNT(*) FROM raw.owid_co2;").fetchone()[0]
    con.close()
    print(f"Loaded {row_count:,} rows into raw.owid_co2")


if __name__ == "__main__":
    download_data()
    load_to_duckdb()
