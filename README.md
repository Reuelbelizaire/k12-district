# 🏫 K-12 School District Performance & Educational ROI Database

An end-to-end data engineering, relational SQL analytics pipeline, and interactive **Streamlit** dashboard linking federal **NCES F-33 School District Finance Survey** records with **EDFacts State Assessment** proficiency data (FY 2021–2022) to evaluate whether higher per-pupil classroom spending correlates with stronger student outcomes in Mathematics and Reading/Language Arts (ELA).

---

## 📌 Research Question
> **Does higher per-pupil instructional spending actually translate into higher student academic proficiency, or do classroom budget allocation efficiency and district characteristics play a larger role in educational ROI?**

---

## 📂 Repository Structure

| File | Description |
| :--- | :--- |
| `app.py` | Original Streamlit dashboard connected live to Supabase (`k12_education`), with KPI cards, a U.S. choropleth, and Plotly ROI/subject charts. |
| `server.py` | FastAPI backend for the 3D observatory: cached district snapshot, strict-JSON sanitization, KPI/state/district aggregation, ROI quartiles/ranks, and `/api/subjects`. |
| `static/index.html` | Three.js 3D Spatial Education Observatory: extruded state map, district starfield, scatter cube, search, ROI leaders, data table, and comparison drawer. |
| `static/vendor/` | Vendored Three.js, OrbitControls, D3, TopoJSON, and U.S. atlas assets so the observatory runs without a CDN. |
| `db.py` | Cached SQLAlchemy + `psycopg2-binary` database connector executing parameterized read-only SQL queries against PostgreSQL. |
| `etl.py` | Tested ETL pipeline that rebuilds the four cleaned CSVs. Handles 7-digit LEA padding, 2-digit FIPS padding, denominator-weighted grade aggregation, suppression flags, and `finance ∩ (math ∪ ela)` coverage. |
| `ETL-Proj.ipynb` | Thin notebook runner around `etl.py`; run all cells to regenerate the cleaned CSVs. |
| `Sql Setup` | PostgreSQL DDL script defining the isolated `k12_education` schema and Third Normal Form (3NF) tables (`districts`, `district_finances`, `district_assessments`). |
| `queries_roi.sql` | Core analytical SQL suite evaluating per-pupil instructional ROI, classroom budget allocation efficiency, within-state window rankings (`DENSE_RANK`), and national spending quartiles (`NTILE`). |
| `queries_regional.sql` | State-level benchmarking and district size/efficiency comparative queries. |
| `queries_subjects.sql` | Subject-level performance splits comparing Math vs. ELA funding responsiveness and district rankings. |
| `requirements.txt` | Python package dependencies (`fastapi`, `uvicorn`, `pandas`, `openpyxl`, `sqlalchemy`, `psycopg2-binary`, `streamlit`, `streamlit-antd-components`, `plotly`, `python-dotenv`). |
| `sdf22_2a.zip` | Raw NCES F-33 School District Finance Survey archive (FY 2022). |
| `EDFacts_2022_District_math.zip` | Raw U.S. Department of Education EDFacts District Mathematics assessment archive (SY 2021–2022). |
| `EDFacts_2022_District_ela.zip` | Raw U.S. Department of Education EDFacts District Reading/Language Arts assessment archive (SY 2021–2022). |

---

## 🛠️ Data Pipeline & ETL Architecture

1. **Key Standardization:** Zero-pads every `LEAID` to 7 characters (several states ship 6-digit IDs in EDFacts) and every state FIPS code to 2 characters.
2. **Survey Code & Suppression Handling:** Normalizes EDFacts ranges and `GE`/`GT`/`LE`/`LT` bounds into numeric values, then sets `is_suppressed = TRUE` for `PS`, `NA`, blank, or missing scores.
3. **Granularity Alignment:** Uses the official district-wide `All Grades` row when a state provides one; otherwise aggregates the `All Students in LEA` grade rows with a valid-test-count (`Denominator`) weighting.
4. **Matched Cohort:** Produces **16,790 districts across 49 states + DC** from Finance ∩ (Math ∪ ELA). Illinois is ELA-only because its 2022 math file is absent; Utah has no LEA-level rows in either 2022 file and is not included.

---

## ✨ Interactive Dashboard Highlights (`app.py`)

- **Live SQL Filtering:** Dynamically queries Supabase using parameterized SQLAlchemy queries by **State**, **Minimum Student Enrollment (`fall_membership`)**, and **Privacy-Suppression Exclusion (`is_suppressed = FALSE`)**.
- **School-Themed KPI Ribbon:** Real-time summary cards tracking Active Districts, Average Instructional Spending per Pupil, Classroom Budget Share (%), and Combined Proficiency Rate (%).
- **Regional Benchmarking Tab:** Interactive U.S. State Choropleth map with automatic state drill-down (plotting every individual district when a specific state is selected) alongside district enrollment tier box plots.
- **Educational ROI & Quartiles Tab:** Per-pupil instructional spending vs. proficiency scatter analysis and National Spending Quartile (`NTILE(4)`) comparisons.
- **Math vs. ELA Subject Splits Tab:** Side-by-side subject proficiency comparisons and distribution violin plots.

---

## 📊 Analytical SQL Highlights

- **Per-Pupil Instructional ROI (`queries_roi.sql`):** Computes classroom spending per student (`instructional_expenditure / fall_membership`) using `NULLIF` division-by-zero protection and filters out micro-district outliers (`fall_membership > 500`) and privacy-suppressed scores.
- **Classroom Budget Efficiency (`queries_roi.sql`):** Uses `GROUP BY` and `HAVING COUNT(assessment_id) = 2` to measure the exact share of total operational expenditure reaching classrooms (`instructional_pct`) alongside combined Math/ELA average proficiency.
- **Within-State Window Rankings (`queries_roi.sql`):** Uses Common Table Expressions (`WITH`) and `DENSE_RANK() OVER (PARTITION BY state_fips ...)` to compare each district's academic rank directly against its spending rank within its own state.
- **National Spending Quartiles (`queries_roi.sql`):** Uses `NTILE(4)` to segment districts nationwide into four equal instructional spending tiers and compare average proficiency across tiers.
- **Regional & Subject Splits (`queries_regional.sql`, `queries_subjects.sql`):** Evaluates state-level efficiency metrics and isolates whether funding impacts Math proficiency differently than ELA proficiency.

---

## 🗄️ Database Schema (`k12_education` — 3NF)

Hosted on **Supabase (PostgreSQL)** inside an isolated `k12_education` schema:

```text
k12_education.districts (Parent Dimension)
├── leaid (VARCHAR(7), PK)
├── district_name (TEXT)
└── state_fips (VARCHAR(2))
       │
       ├──< k12_education.district_finances (Fact Table)
       │    ├── leaid (FK -> districts.leaid)
       │    ├── fiscal_year (VARCHAR(4))
       │    ├── fall_membership (NUMERIC(10,0))
       │    ├── instructional_expenditure (NUMERIC(14,2))
       │    └── total_expenditure (NUMERIC(14,2))
       │
       └──< k12_education.district_assessments (Fact Table)
            ├── assessment_id (SERIAL, PK)
            ├── leaid (FK -> districts.leaid)
            ├── school_year (VARCHAR(9))
            ├── subject (VARCHAR(30): 'Mathematics' | 'English Language Arts')
            ├── proficiency_rate (NUMERIC(5,2))
            └── is_suppressed (BOOLEAN)
```

---

## 🚀 Getting Started

1. **Clone the repository & create the virtual environment** (Python 3.12+; the project was built on 3.14):
   ```powershell
   git clone https://github.com/Reuelbelizaire/k12-district.git
   cd k12-district
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies:**
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. **Configure `.env`:** Create a `.env` file in the project root with your Supabase PostgreSQL pooler URI. This file is **not** in git:
   ```env
   DATABASE_URL="postgresql://postgres.<project-ref>:<your-password>@aws-0-us-east-1.pooler.supabase.com:6543/postgres"
   ```
4. **Verify the connection:**
   ```powershell
   .\.venv\Scripts\python.exe db.py
   ```
5. **Launch the 3D observatory (FastAPI + Three.js):**
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn server:app --reload --port 8000
   ```
   Open <http://127.0.0.1:8000>. The Three.js/D3/TopoJSON assets are vendored under `static/vendor`, so no CDN or Node install is required.

6. **Optional:** the original Streamlit dashboard is still available:
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

### What is *not* in git

| Ignored | Why / what to do |
|---|---|
| `.env` | Copy it securely to the new machine; never commit it. |
| `.venv/` | Create a new virtual environment; don’t copy the old one. |
| `*.csv`, `*.xlsx` | Generated cleaned CSVs. Not needed to run the app; regenerate with `etl.py` if needed. |
| `EDFacts_2022_District_math.zip`, `EDFacts_2022_District_ela.zip`, `sdf22_2a.zip` | Raw ETL inputs. Copy separately only if you plan to rebuild the CSVs. |

The Supabase database is hosted, so the new PC only needs the repo, `.env`, and the requirements — no local database setup.

---

## 🔄 Rebuilding the Dataset & Reloading Supabase

The cleaned CSVs are regenerated from the raw archives in the repo root.

```powershell
# Either command works:
.\.venv\Scripts\python.exe etl.py
# or run every cell in ETL-Proj.ipynb
```

This writes:

| File | Expected rows |
|---|---:|
| `clean_districts.csv` | 16,790 |
| `clean_district_finances.csv` | 16,790 |
| `clean_math_assessments.csv` | 15,919 |
| `clean_ela_assessments.csv` | 16,773 |

Coverage is **49 states + DC** (Utah has no LEA-level rows in either 2022 EDFacts file; Illinois is ELA-only because its 2022 math file is absent).

### Reload Supabase

The new CSVs are a superset with corrected keys. Do **not** append them on top of the existing rows — `districts.leaid` is a primary key and the fact tables have foreign keys.

1. Back up the current schema/rows.
2. In the Supabase SQL editor, clear the children first:

```sql
TRUNCATE k12_education.district_assessments,
         k12_education.district_finances,
         k12_education.districts
RESTART IDENTITY CASCADE;
```

3. Import in this order:
   1. `clean_districts.csv`
   2. `clean_district_finances.csv`
   3. `clean_math_assessments.csv`
   4. `clean_ela_assessments.csv`

   Keep `leaid` and `state_fips` as text during import so leading zeros survive (`0600001`, `01`, …).

4. Verify:

```sql
SELECT COUNT(*) FROM k12_education.districts;
SELECT LEFT(leaid, 2) AS state_fips, COUNT(*)
FROM k12_education.districts
GROUP BY 1 ORDER BY 1;
```

5. Restart `server.py` (or wait for its 300-second cache TTL) so the observatory picks up the new snapshot.

---

## 👥 Contributors

- **Reuel Belizaire** — ETL Pipeline, 3NF Database Schema, Core ROI, and Window Function Queries (`queries_roi.sql`)
- **Emily Gerdin** — Regional & District Efficiency Queries (`queries_regional.sql`)
- **Cyncier Harrison** — Subject Splits & Rankings Queries (`queries_subjects.sql`)
