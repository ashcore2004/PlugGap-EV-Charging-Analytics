# PlugGap | EV Charging Capacity Analytics

A SQL and Python decision-support project that identifies where electric vehicle charging infrastructure may be losing usable capacity. Historical charging sessions are analysed to prioritise locations for operational improvements before considering new infrastructure investments.

[![Open interactive dashboard](https://img.shields.io/badge/Explore-Live%20dashboard-167d80?style=for-the-badge)](https://ashcore2004.github.io/PlugGap-EV-Charging-Analytics/) [![Download project](https://img.shields.io/badge/Download-Complete%20project-183743?style=for-the-badge)](PlugGap_SQL_Python_Project.zip)

![Dashboard preview](reports/dashboard_preview.png)

## Business problem

An EV can occupy a charging connection for longer than it actively charges. Understanding that difference helps network operators identify potential capacity opportunities and select locations for further investigation. The objective is to estimate an illustrative recoverable capacity scenario, not to predict actual queues.

## Dataset

| Item | Description |
|---|---|
| Publisher | City of Boulder, Colorado |
| Source | [Electric Vehicle Charging Station Data](https://open-data.bouldercolorado.gov/datasets/95992b3938be4622b07f0b05eba95d4c_0) |
| License | CC0, per [official metadata](https://www.arcgis.com/sharing/rest/content/items/95992b3938be4622b07f0b05eba95d4c/info/metadata/metadata.xml?format=default&output=html) |
| Source rows | 148,136 |
| Analysis rows | 91,431 |
| Arrival coverage | January 2018 – November 2023 |
| Station/address/port labels | 53 |

The original source attributes are included in `data/raw/`, together with the source URL, record count and SHA-256 checksum. See [data documentation](data/README.md) for field definitions and the filtering audit.

## Key results

| Metric | Result |
|---|---:|
| Connected hours | 204,805 |
| Active charging hours | 146,051 |
| Noncharging connected hours | 58,754 |
| Noncharging share of connected time | 28.69% |
| Energy delivered | 718,811 kWh |
| Potential capacity under baseline scenario | 10,828 hours |
| Share of scenario opportunity at top three labels | 30.99% |

**Priority locations:** N Boulder Rec 1 (1,379 hours), Atrium ST1 (1,040 hours) and Facilities ST1 (936 hours). The scenario suggests testing operational interventions at these locations first, followed by collecting actual charging-end and queue data to assess whether any intervention works.

![Analysis summary](reports/analysis_summary.png)

## Analytical approach

1. Extract the complete source attribute table; retain the raw file and source manifest.
2. Flag repeated attributes, validate duration and energy fields, and apply an operational scope of sessions at most 48 hours long.
3. Load a relational database with a station dimension and session fact table. Apply constraints, foreign keys and indexes.
4. Use seven SQL queries to measure network KPIs, station-level priorities, arrival patterns, monthly trends, session bands, validation and year-over-year performance.
5. Use NumPy to compute nonnegative capacity scenarios, quantify sensitivity and reconcile outputs with SQL.
6. Generate a browser-ready dashboard, an optional Streamlit interface and a reproducible analysis notebook.

### Capacity scenario

For a session with positive charging duration and energy delivered:

```text
Noncharging seconds = connected seconds − charging seconds
Eligible seconds = min(max(noncharging seconds − grace seconds, 0), 14,400)
Scenario hours = sum(eligible seconds × assumed recovery fraction) / 3,600
```

Baseline: a 30-minute allowance, four-hour cap per eligible session and a 50% assumed recovery fraction. The dashboard allows different allowances and recovery fractions.

| Grace | 25% recovery | 50% recovery | 75% recovery |
|---|---:|---:|---:|
| 15 minutes | 6,125 h | 12,249 h | 18,374 h |
| 30 minutes | 5,414 h | 10,828 h | 16,242 h |
| 60 minutes | 4,418 h | 8,837 h | 13,255 h |

### Data quality and interpretation

- 56,046 repeated attribute rows were removed by matching all fields except both source IDs. Without a reliable transaction ID, this is a conservative deduplication heuristic, not proof of duplicate transactions.
- A further 8 records failed core validation and 651 exceeded the 48-hour operational scope.
- With repeats retained under otherwise identical scope, the scenario totals 18,275 hours rather than 10,828; noncharging time totals 96,177 rather than 58,754 hours. Conclusions about magnitude are sensitive to deduplication.
- 231 included records are flagged for timestamp review; recorded duration fields are used for time metrics. Arrivals use recorded local start time.
- 16,052 sessions without positive charging and energy are included in historical totals but ineligible for the scenario.
- Noncharging time may occur before, during interruptions in, or after charging. It is not verified post-charge idle time. Actual utilisation capacity, physical connector counts and user waiting times are not provided.
- Historical totals cover nearly six years, not a single year; 2023 has only eleven months. The baseline is an illustrative counterfactual, not verified savings or present-day availability.

## Run locally

Open the [live dashboard](https://ashcore2004.github.io/PlugGap-EV-Charging-Analytics/) or download `dashboard.html` and open it in a browser. Filter by year or station, adjust recovery assumptions, and export a station shortlist.

Download and extract [the complete project ZIP](PlugGap_SQL_Python_Project.zip) for the original data, cleaned tables and SQLite database. The repository also provides individual source files and analytical reports for inspection.

Python environment (from the repository root):

```bash
python -m venv .venv
# Activate the virtual environment for your operating system.
pip install -r requirements.txt
python src/build_database.py
python src/analysis.py
python src/plot_report.py
python -m unittest discover -s tests -v
streamlit run app.py
```

To refresh the dataset from the publisher, optionally run `python src/fetch_data.py` before rebuilding. This replaces the local source snapshot; a later publisher version can change the findings. The included snapshot is sufficient to reproduce the published results offline.

Open `PlugGap_Analysis.ipynb` in Jupyter to follow the SQL and NumPy analysis interactively. SQLite is included and needs no database server. Use DB Browser for SQLite or Python's built-in `sqlite3` module to open `data/processed/pluggap.sqlite`.

For MySQL 8 / Workbench, an optional schema and loader are provided:

```bash
pip install -r requirements-mysql.txt
python src/mysql_import.py
```

Set `MYSQL_HOST`, `MYSQL_PORT` and `MYSQL_USER` as needed; the script prompts for a password if `MYSQL_PASSWORD` is not set. The importer creates the `pluggap` database if needed and refuses to populate nonempty target tables. SQL queries were executed against SQLite; the optional MySQL import was not tested on a live MySQL server.

## Repository structure

```text
PlugGap/
├── README.md
├── PlugGap_Analysis.ipynb
├── dashboard.html
├── app.py
├── requirements.txt
├── requirements-mysql.txt
├── data/
│   ├── raw/              Original CSV and source manifest
│   └── processed/        Relational database, clean tables, exclusion audit
├── sql/                  Schemas and seven analytical queries
├── src/                  Extraction, ETL, NumPy analysis and visuals
├── reports/              Query outputs, sensitivity, quality audit and figures
└── tests/                Pipeline and analytical validation
```

**Technology:** SQL (SQLite; optional MySQL 8), Python, NumPy, pandas, Matplotlib, Streamlit, Altair, HTML/CSS/JavaScript.

## Validation

The included database passed SQLite integrity checks. All seven SQL queries executed successfully, SQL and NumPy baseline totals reconciled, and six automated tests passed. The standalone dashboard was tested for station and year filters, scenario settings, CSV export and responsive layout. The Streamlit app was tested with its default state and changed scenario/filter values.

