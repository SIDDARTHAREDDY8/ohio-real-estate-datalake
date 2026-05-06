"""Central config — all credentials and constants sourced from env vars."""

import os
from dotenv import load_dotenv

load_dotenv()

# ── Database ─────────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://ohio:ohio_pass@localhost:5432/ohio_realestate",
)

# ── Data source selection ─────────────────────────────────────────────────────
# Options: "redfin" | "zillow_research" | "realtor" | "csv" | "sample"
DATA_SOURCE = os.getenv("DATA_SOURCE", "redfin")

# ── Realtor.com via RapidAPI (free tier: 500 req/month) ──────────────────────
# Register: https://rapidapi.com/apidojo/api/realty-in-us
REALTOR_API_KEY = os.getenv("REALTOR_API_KEY", "")
REALTOR_API_HOST = os.getenv("REALTOR_API_HOST", "realty-in-us.p.rapidapi.com")

# ── Ohio cities to track ─────────────────────────────────────────────────────
OHIO_CITIES = [
    "Columbus, OH",
    "Cincinnati, OH",
    "Cleveland, OH",
    "Dayton, OH",
    "Toledo, OH",
    "Akron, OH",
    "Canton, OH",
    "Youngstown, OH",
]

# Plain city names used to match Redfin's "city" column
OHIO_CITY_NAMES = [c.split(",")[0].strip() for c in OHIO_CITIES]

# ── Ingestion settings ───────────────────────────────────────────────────────
RAW_SCHEMA = "raw"
RAW_TABLE = "listings"
BATCH_SIZE = 500

# ── Paths ────────────────────────────────────────────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE_CSV = os.path.join(PROJECT_ROOT, "data", "sample_ohio_listings.csv")
