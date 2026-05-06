"""
Load layer — inserts/upserts a DataFrame into raw.listings in PostgreSQL.

Design: fully idempotent — re-running with the same data produces no duplicates.
The unique constraint on (address, listed_date) in init-db.sql backs this up at
the DB level; we use INSERT ... ON CONFLICT DO NOTHING at the app level.
"""

import logging
from typing import Optional

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from src.config import BATCH_SIZE, DATABASE_URL, RAW_SCHEMA, RAW_TABLE

log = logging.getLogger(__name__)


def get_engine(url: Optional[str] = None):
    """Return a SQLAlchemy engine, defaulting to DATABASE_URL from config."""
    return create_engine(url or DATABASE_URL, pool_pre_ping=True)


def _validate(df: pd.DataFrame) -> pd.DataFrame:
    """Drop rows that can't be meaningfully stored."""
    before = len(df)
    df = df.dropna(subset=["address"])
    df = df[df["price"].notna() & (df["price"] > 0)]
    dropped = before - len(df)
    if dropped:
        log.warning("Dropped %d invalid rows before load", dropped)
    return df


def load_to_postgres(df: pd.DataFrame, url: Optional[str] = None) -> int:
    """
    Upsert DataFrame rows into raw.listings.

    Returns the number of rows actually inserted (conflicts are silently skipped).
    """
    df = _validate(df.copy())
    if df.empty:
        log.warning("Nothing to load — DataFrame is empty after validation")
        return 0

    # Keep only columns that exist in the target table
    target_cols = [
        "address", "city", "state", "zip_code", "price", "sqft",
        "beds", "baths", "listed_date", "price_per_sqft", "property_type",
    ]
    for col in target_cols:
        if col not in df.columns:
            df[col] = None

    df = df[target_cols]
    df["state"] = df["state"].fillna("OH")

    engine = get_engine(url)
    table_ref = f"{RAW_SCHEMA}.{RAW_TABLE}"
    total_inserted = 0

    with engine.begin() as conn:
        for batch_start in range(0, len(df), BATCH_SIZE):
            batch = df.iloc[batch_start : batch_start + BATCH_SIZE]
            rows = batch.to_dict(orient="records")

            insert_sql = text(f"""
                INSERT INTO {table_ref}
                    (address, city, state, zip_code, price, sqft,
                     beds, baths, listed_date, price_per_sqft, property_type)
                VALUES
                    (:address, :city, :state, :zip_code, :price, :sqft,
                     :beds, :baths, :listed_date, :price_per_sqft, :property_type)
                ON CONFLICT (address, listed_date) DO NOTHING
            """)

            result = conn.execute(insert_sql, rows)
            total_inserted += result.rowcount
            log.info(
                "Batch %d–%d: inserted %d rows",
                batch_start, batch_start + len(batch), result.rowcount,
            )

    log.info("Load complete — total rows inserted: %d", total_inserted)
    return total_inserted


def row_count(url: Optional[str] = None) -> int:
    """Quick sanity check: return the current row count of raw.listings."""
    engine = get_engine(url)
    with engine.connect() as conn:
        result = conn.execute(text(f"SELECT COUNT(*) FROM {RAW_SCHEMA}.{RAW_TABLE}"))
        return result.scalar()


if __name__ == "__main__":
    # Quick smoke-test: load sample data and print row count
    from src.extract import generate_sample_data

    df = generate_sample_data()
    inserted = load_to_postgres(df)
    print(f"Inserted {inserted} rows. Total in DB: {row_count()}")
