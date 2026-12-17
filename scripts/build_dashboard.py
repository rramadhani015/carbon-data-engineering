import json
from pathlib import Path
import duckdb

DB_PATH = Path("data/carbon.duckdb")
OUT_HTML = Path("docs/index.html")


def fetch_dashboard_data() -> dict:
    con = duckdb.connect(str(DB_PATH), read_only=True)

    # Top 10 emitters in the latest year with substantial coverage
    latest_year = con.execute("""
        SELECT max(emission_year)
        FROM main.fct_emissions
        WHERE co2_mt IS NOT NULL
    """).fetchone()[0]

    top_emitters = con.execute(f"""
        SELECT
            d.country_name,
            round(f.co2_mt, 1) AS co2_mt,
            round(f.co2_per_capita_t, 2) AS co2_per_capita_t
        FROM main.fct_emissions f
        JOIN main.dim_country d ON f.iso_code = d.iso_code
        WHERE f.emission_year = {latest_year}
          AND f.co2_mt IS NOT NULL
        ORDER BY f.co2_mt DESC
        LIMIT 10
    """).fetchall()

    # Global CO2 trend from 1990 onward (sum of countries in star schema)
    global_trend = con.execute("""
        SELECT
            emission_year,
            round(sum(co2_mt), 1) AS total_co2_mt
        FROM main.fct_emissions
        WHERE emission_year >= 1990
          AND co2_mt IS NOT NULL
        GROUP BY emission_year
        ORDER BY emission_year
    """).fetchall()

    con.close()

    return {
        "latest_year": latest_year,
        "top_emitters": [
            {"country": r[0], "co2_mt": r[1], "per_capita": r[2]} for r in top_emitters
        ],
        "global_trend": [
            {"year": r[0], "co2_mt": r[1]} for r in global_trend
        ],
    }


def render_html(data: dict) -> str:
    payload = json.dumps(data)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Carbon Emissions Dashboard | dbt + DuckDB</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0f172a;
      color: #f8fafc;
      margin: 0;
      padding: 2rem;
    }}
    .container {{ max-width: 1100px; margin: 0 auto; }}
    header {{ margin-bottom: 1.5rem; }}
    h1 {{ margin: 0 0 0.25rem 0; font-size: 1.75rem; }}
    p.sub {{ margin: 0; color: #94a3b8; font-size: 0.95rem; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 1.25rem;
      margin-top: 1.5rem;
    }}
    .card {{
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 1.25rem;
    }}
    .card h2 {{ font-size: 1rem; margin: 0 0 1rem 0; color: #e2e8f0; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; margin-top: 1rem; }}
    th, td {{ text-align: left; padding: 0.55rem 0.5rem; border-bottom: 1px solid #334155; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    a {{ color: #38bdf8; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>Global CO₂ Emissions Dashboard</h1>
      <p class="sub">
        Powered by <strong>DuckDB + dbt Core Star Schema</strong> (<code>fct_emissions</code> &amp; <code>dim_country</code>) &middot;
        Latest year: <span id="latest-year"></span> &middot;
        <a href="https://github.com/rramadhani015/carbon-data-engineering">View Pipeline Repo</a>
      </p>
    </header>

    <div class="grid">
      <div class="card">
        <h2>Global CO₂ Trend (1990–Present, Mt)</h2>
        <canvas id="trendChart"></canvas>
      </div>
      <div class="card">
        <h2>Top 10 Emitters (<span id="top-year"></span>, Mt)</h2>
        <canvas id="topChart"></canvas>
      </div>
    </div>

    <div class="card" style="margin-top: 1.25rem;">
      <h2>Top 10 Countries Snapshot</h2>
      <table id="emittersTable">
        <thead>
          <tr><th>Country</th><th>Total CO₂ (Mt)</th><th>Per Capita (t)</th></tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>

  <script>
    const DATA = {payload};
    document.getElementById("latest-year").textContent = DATA.latest_year;
    document.getElementById("top-year").textContent = DATA.latest_year;

    new Chart(document.getElementById("trendChart"), {{
      type: "line",
      data: {{
        labels: DATA.global_trend.map(d => d.year),
        datasets: [{{
          label: "Total CO₂ (Mt)",
          data: DATA.global_trend.map(d => d.co2_mt),
          borderColor: "#38bdf8",
          backgroundColor: "rgba(56, 189, 248, 0.15)",
          fill: true,
          tension: 0.25,
          pointRadius: 1.5
        }}]
      }},
      options: {{
        plugins: {{ legend: {{ display: false }} }},
        scales: {{
          x: {{ ticks: {{ color: "#94a3b8" }}, grid: {{ color: "#334155" }} }},
          y: {{ ticks: {{ color: "#94a3b8" }}, grid: {{ color: "#334155" }} }}
        }}
      }}
    }});

    new Chart(document.getElementById("topChart"), {{
      type: "bar",
      data: {{
        labels: DATA.top_emitters.map(d => d.country),
        datasets: [{{
          label: "CO₂ (Mt)",
          data: DATA.top_emitters.map(d => d.co2_mt),
          backgroundColor: "#34d399"
        }}]
      }},
      options: {{
        indexAxis: "y",
        plugins: {{ legend: {{ display: false }} }},
        scales: {{
          x: {{ ticks: {{ color: "#94a3b8" }}, grid: {{ color: "#334155" }} }},
          y: {{ ticks: {{ color: "#e2e8f0" }}, grid: {{ display: false }} }}
        }}
      }}
    }});

    const tbody = document.querySelector("#emittersTable tbody");
    DATA.top_emitters.forEach(row => {{
      const tr = document.createElement("tr");
      tr.innerHTML = `<td>${{row.country}}</td><td>${{row.co2_mt.toLocaleString()}}</td><td>${{row.per_capita ?? "—"}}</td>`;
      tbody.appendChild(tr);
    }});
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    data = fetch_dashboard_data()
    OUT_HTML.write_text(render_html(data), encoding="utf-8")
    print(f"Generated dashboard at {OUT_HTML}")
