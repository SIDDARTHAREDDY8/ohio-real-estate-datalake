# Ohio Real Estate Market Intelligence Platform

> End-to-end data engineering pipeline: daily ingestion → dbt transformation → live Streamlit dashboard.

**Live dashboard:** `https://[your-app].onrender.com`  
**Stack:** Python · Apache Airflow · dbt · PostgreSQL · Streamlit · Docker

---

## Architecture

```
Data Sources (Zillow API / CSV)
          │
          ▼
 ┌─────────────────┐
 │  Python Extract │  src/extract.py — pulls listings for 8 Ohio cities
 └────────┬────────┘
          │
          ▼
 ┌─────────────────┐
 │   raw.listings  │  PostgreSQL — append-only, idempotent upsert
 └────────┬────────┘
          │
          ▼
 ┌─────────────────────────────────┐
 │           dbt Models            │
 │  staging.stg_listings           │  clean · deduplicate · cast types
 │  marts.property_valuation       │  fact table · price segments
 │  marts.neighborhood_stats       │  city aggregates · KPIs
 └────────┬────────────────────────┘
          │
          ▼
 ┌─────────────────┐
 │  Streamlit App  │  5 KPIs · 3 charts · searchable listings table
 └─────────────────┘
          │
          ▼
 ┌─────────────────┐
 │  Render Deploy  │  Free tier · auto-deploys from GitHub main
 └─────────────────┘

Orchestration: Apache Airflow (daily 07:00 UTC)
Quality:       dbt tests + Great Expectations
CI/CD:         GitHub Actions (dbt run + dbt test on every push)
```

---

## Quick Start

### Prerequisites
- Docker Desktop installed and running
- Python 3.11+
- Git

### 1. Clone and configure

```bash
git clone https://github.com/YOUR_USERNAME/ohio-real-estate-datalake.git
cd ohio-real-estate-datalake

cp .env.example .env
# Edit .env — add ZILLOW_API_KEY if you have one (optional for local dev)
```

### 2. Start all services

```bash
docker-compose up -d
# Wait ~60s for Airflow to initialise
```

Services started:
| Service | URL |
|---|---|
| PostgreSQL | `localhost:5432` |
| Airflow UI | `http://localhost:8080` (admin / admin) |

### 3. Create Python environment

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure dbt

```bash
cp dbt/profiles.yml.example ~/.dbt/profiles.yml   # or: export DBT_PROFILES_DIR=./dbt
```

### 5. Load sample data + run dbt

```bash
# Load synthetic Ohio listings (works without an API key)
python -c "from src.extract import generate_sample_data; from src.load import load_to_postgres; load_to_postgres(generate_sample_data())"

# Run dbt models
cd dbt && dbt run && dbt test
cd ..
```

### 6. Launch dashboard

```bash
streamlit run app.py
# Open: http://localhost:8501
```

---

## Project Structure

```
ohio-real-estate-datalake/
│
├── dags/
│   └── ohio_real_estate_dag.py     # Airflow DAG: extract → dbt run → dbt test
│
├── dbt/
│   ├── models/
│   │   ├── staging/stg_listings.sql
│   │   ├── marts/property_valuation.sql
│   │   ├── marts/neighborhood_stats.sql
│   │   └── schema.yml              # column docs + dbt tests
│   ├── dbt_project.yml
│   └── profiles.yml.example
│
├── src/
│   ├── config.py                   # env-based configuration
│   ├── extract.py                  # Zillow API + CSV + synthetic data
│   ├── load.py                     # idempotent upsert to Postgres
│   └── utils.py                    # shared helpers
│
├── app.py                          # Streamlit dashboard
├── Dockerfile                      # Render deployment
├── docker-compose.yml              # local dev: Postgres + Airflow + Redis
├── init-db.sql                     # DB/schema initialisation
├── requirements.txt
├── .env.example
└── .github/workflows/dbt-test.yml  # CI: dbt run + test on every push
```

---

## Data Dictionary

### `raw.listings`
| Column | Type | Description |
|---|---|---|
| address | TEXT | Full street address |
| city | TEXT | City, State (e.g. "Columbus, OH") |
| zip_code | TEXT | 5-digit ZIP |
| price | INTEGER | List price in USD |
| sqft | INTEGER | Living area in square feet |
| beds | INTEGER | Number of bedrooms |
| baths | NUMERIC | Number of bathrooms (0.5 = half bath) |
| listed_date | DATE | Date property appeared on market |
| price_per_sqft | NUMERIC | Calculated: price / sqft |
| property_type | TEXT | SingleFamily, Condo, Townhouse, etc. |

### `marts.neighborhood_stats`
| Column | Description |
|---|---|
| city | City name |
| avg_price | Mean listing price |
| median_price | 50th-percentile price |
| avg_price_sqft | Mean price per sqft |
| listings_count | Active listings in this city |
| pct_budget / pct_mid_range / pct_premium_plus | Price segment share % |
| analysis_date | Snapshot date (CURRENT_DATE at dbt run) |

---

## Data Sources

- **Zillow API** (via RapidAPI free tier): register at `rapidapi.com/apimaker/api/zillow-com1`
- **Synthetic data**: built-in generator in `src/extract.py` — no API key required for local dev
- **CSV fallback**: drop any CSV matching the schema into `data/` and pass `--csv data/your_file.csv`

---

## Deployment (Render)

1. Push code to GitHub (main branch)
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your GitHub repo
4. Set:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0`
   - **Environment variable:** `DATABASE_URL` → your production PostgreSQL URL
5. Deploy → live in ~3 minutes

---

## Key Insights (update as you gather real data)

- Columbus leads Ohio in avg listing price: ~$280k
- Cincinnati shows fastest YoY price growth
- Budget segment (<$150k) concentrated in Youngstown, Canton, Toledo
- Luxury listings (>$500k) cluster in Columbus suburbs

---

## Future Enhancements

- [ ] Price forecasting model (scikit-learn linear regression)
- [ ] "Good deal" flagging — underpriced vs. neighborhood median
- [ ] Real-time Slack alerts for new listings under criteria
- [ ] Incremental dbt models for large-scale data
- [ ] Great Expectations checkpoint in Airflow DAG
