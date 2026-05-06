-- Creates the Airflow DB user and the project DB in one init script.
-- PostgreSQL runs this automatically on first container start.

CREATE USER airflow WITH PASSWORD 'airflow';
CREATE DATABASE airflow OWNER airflow;

CREATE USER ohio WITH PASSWORD 'ohio_pass';
CREATE DATABASE ohio_realestate OWNER ohio;

\connect ohio_realestate ohio

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

CREATE TABLE IF NOT EXISTS raw.listings (
    id              SERIAL PRIMARY KEY,
    address         TEXT NOT NULL,
    city            TEXT,
    state           TEXT DEFAULT 'OH',
    zip_code        TEXT,
    price           NUMERIC,
    sqft            INTEGER,
    beds            INTEGER,
    baths           NUMERIC,
    listed_date     DATE,
    price_per_sqft  NUMERIC,
    property_type   TEXT,
    status          TEXT DEFAULT 'active',
    source          TEXT DEFAULT 'csv',
    loaded_at       TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE (address, listed_date)   -- idempotent upserts key
);
