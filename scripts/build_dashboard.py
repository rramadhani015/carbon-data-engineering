import json
from pathlib import Path
import duckdb

DB_PATH = Path("data/carbon.duckdb")
OUT_HTML = Path("docs/index.html")


def fetch_dashboard_data() -> dict:
    con = duckdb.connect(str(DB_PATH), read_only=True)

    latest_year = con.execute("""
        SELECT max(emission_year)
        FROM main.fct_emissions
        WHERE co2_mt IS NOT NULL
    """).fetchone()[0]

    # Top 10 emitters in the latest year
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

    # Global CO2 trend from 1990 onward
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

    # Compute KPI metrics dynamically
    latest_total = con.execute(f"""
        SELECT round(sum(co2_mt), 1)
        FROM main.fct_emissions
        WHERE emission_year = {latest_year} AND co2_mt IS NOT NULL
    """).fetchone()[0]

    baseline_1990 = con.execute("""
        SELECT round(sum(co2_mt), 1)
        FROM main.fct_emissions
        WHERE emission_year = 1990 AND co2_mt IS NOT NULL
    """).fetchone()[0]

    countries_reported = con.execute(f"""
        SELECT count(DISTINCT iso_code)
        FROM main.fct_emissions
        WHERE emission_year = {latest_year} AND co2_mt IS NOT NULL
    """).fetchone()[0]

    con.close()

    top10_sum = sum(r[1] for r in top_emitters)
    top10_share_pct = round((top10_sum / latest_total) * 100, 1) if latest_total else 0
    growth_since_1990_pct = round(((latest_total - baseline_1990) / baseline_1990) * 100, 1) if baseline_1990 else 0

    highest_per_capita = max(
        (r for r in top_emitters if r[2] is not None),
        key=lambda x: x[2],
        default=None,
    )

    return {
        "latest_year": latest_year,
        "latest_total_mt": latest_total,
        "baseline_1990_mt": baseline_1990,
        "growth_since_1990_pct": growth_since_1990_pct,
        "top10_sum_mt": round(top10_sum, 1),
        "top10_share_pct": top10_share_pct,
        "countries_reported": countries_reported,
        "highest_per_capita": {
            "country": highest_per_capita[0],
            "per_capita": highest_per_capita[2],
        } if highest_per_capita else None,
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
      line-height: 1.5;
    }}
    .container {{ max-width: 1100px; margin: 0 auto; }}
    header {{ margin-bottom: 1.5rem; }}
    h1 {{ margin: 0 0 0.25rem 0; font-size: 1.75rem; }}
    p.sub {{ margin: 0; color: #94a3b8; font-size: 0.95rem; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 1rem;
      margin: 1.5rem 0;
    }}
    .kpi {{
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 1rem 1.25rem;
    }}
    .kpi .label {{ color: #94a3b8; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi .value {{ font-size: 1.5rem; font-weight: 700; margin-top: 0.25rem; color: #f8fafc; }}
    .kpi .note {{ font-size: 0.8rem; color: #64748b; margin-top: 0.2rem; }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 1.25rem;
      margin-top: 1.25rem;
    }}
    .card {{
      background: #1e293b;
      border: 1px solid #334155;
      border-radius: 12px;
      padding: 1.25rem;
    }}
    .card h2 {{ font-size: 1rem; margin: 0 0 0.75rem 0; color: #e2e8f0; }}
    .insights ul {{ margin: 0.25rem 0 0 0; padding-left: 1.2rem; color: #cbd5e1; font-size: 0.93rem; }}
    .insights li {{ margin-bottom: 0.45rem; }}
    .methodology {{ font-size: 0.85rem; color: #94a3b8; margin-top: 0.9rem; border-top: 1px solid #334155; padding-top: 0.75rem; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; margin-top: 0.5rem; }}
    th, td {{ text-align: left; padding: 0.55rem 0.5rem; border-bottom: 1px solid #334155; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    a {{ color: #38bdf8; text-decoration: none; }}
    code {{ background: #0f172a; padding: 0.1rem 0.35rem; border-radius: 4px; font-size: 0.85em; }}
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

    <div class="kpi-grid">
      <div class="kpi">
        <div class="label">Global Total (<span class="yr"></span>)</div>
        <div class="value" id="kpi-total"></div>
        <div class="note" id="kpi-countries"></div>
      </div>
      <div class="kpi">
        <div class="label">Change vs. 1990</div>
        <div class="value" id="kpi-growth"></div>
        <div class="note" id="kpi-1990"></div>
      </div>
      <div class="kpi">
        <div class="label">Top 10 Concentration</div>
        <div class="value" id="kpi-share"></div>
        <div class="note" id="kpi-top10-sum"></div>
      </div>
      <div class="kpi">
        <div class="label">Highest Per Capita (Top 10)</div>
        <div class="value" id="kpi-pc"></div>
        <div class="note" id="kpi-pc-country"></div>
      </div>
    </div>

    <div class="card insights">
      <h2>Analytical Insights &amp; Takeaways</h2>
      <ul id="insights-list"></ul>
      <div class="methodology">
        <strong>Data &amp; Modeling Note:</strong> Metrics are queried directly from the <code>main.fct_emissions</code> and
        <code>main.dim_country</code> Star Schema tables built via dbt. The staging model (<code>stg_emissions</code>) filters to valid
        3-letter ISO country codes to prevent double-counting regional aggregates (such as "World" or "Asia").
        All 12 dbt data quality checks (<code>not_null</code>, <code>unique</code>, referential integrity, and non-negative CO₂ assertions) run automatically in GitHub Actions CI.
      </div>
    </div>

    <div class="grid">
      <div class="card">
        <h2>Global CO₂ Trend (1990–Present, Mt)</h2>
        <canvas id="trendChart"></canvas>
      </div>
      <div class="card">
        <h2>Top 10 Emitters (<span class="yr"></span>, Mt)</h2>
        <canvas id="topChart"></canvas>
      </div>
    </div>

    <div class="card" style="margin-top: 1.25rem;">
      <h2>Top 10 Countries Snapshot (<span class="yr"></span>)</h2>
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
    document.querySelectorAll(".yr").forEach(el => el.textContent = DATA.latest_year);

    document.getElementById("kpi-total").textContent = `${{DATA.latest_total_mt.toLocaleString()}} Mt`;
    document.getElementById("kpi-countries").textContent = `Across ${{DATA.countries_reported}} reporting countries`;

    const sign = DATA.growth_since_1990_pct >= 0 ? "+" : "";
    document.getElementById("kpi-growth").textContent = `${{sign}}${{DATA.growth_since_1990_pct}}%`;
    document.getElementById("kpi-1990").textContent = `1990 baseline: ${{DATA.baseline_1990_mt.toLocaleString()}} Mt`;

    document.getElementById("kpi-share").textContent = `${{DATA.top10_share_pct}}%`;
    document.getElementById("kpi-top10-sum").textContent = `${{DATA.top10_sum_mt.toLocaleString()}} Mt from 10 countries`;

    if (DATA.highest_per_capita) {{
      document.getElementById("kpi-pc").textContent = `${{DATA.highest_per_capita.per_capita}} t`;
      document.getElementById("kpi-pc-country").textContent = DATA.highest_per_capita.country;
    }}

    const top1 = DATA.top_emitters[0];
    const insights = [
      `<strong>High Geographic Concentration:</strong> Just the top 10 emitting countries account for <strong>${{DATA.top10_share_pct}}%</strong> (${{DATA.top10_sum_mt.toLocaleString()}} Mt) of total global CO₂ emissions in ${{DATA.latest_year}}, meaning decarbonization policies in a small cluster of economies drive the majority of global outcomes.`,
      `<strong>Multi-Decade Trajectory:</strong> Compared to the 1990 baseline (${{DATA.baseline_1990_mt.toLocaleString()}} Mt), total annual emissions have shifted by <strong>${{sign}}${{DATA.growth_since_1990_pct}}%</strong> to ${{DATA.latest_total_mt.toLocaleString()}} Mt in ${{DATA.latest_year}}.`,
      `<strong>Total Volume vs. Per-Capita Intensity:</strong> <strong>${{top1.country}}</strong> leads overall volume at ${{top1.co2_mt.toLocaleString()}} Mt (${{top1.per_capita ?? "—"}} t/person), while <strong>${{DATA.highest_per_capita ? DATA.highest_per_capita.country : "—"}}</strong> records the highest per-capita footprint among the top 10 at <strong>${{DATA.highest_per_capita ? DATA.highest_per_capita.per_capita : "—"}} t/person</strong>—highlighting the distinction between population scale and individual energy intensity.`
    ];
    const list = document.getElementById("insights-list");
    insights.forEach(text => {{
      const li = document.createElement("li");
      li.innerHTML = text;
      list.appendChild(li);
    }});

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
    print(f"Generated dashboard with analytics insights at {OUT_HTML}")
