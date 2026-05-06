"""
Ohio Real Estate Market Intelligence — Streamlit Dashboard.

Run locally:   streamlit run app.py
On Render:     auto-starts via Dockerfile CMD
"""

import os

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine, text

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Ohio RE Market Intelligence",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.title("🏠 Ohio Real Estate Market Intelligence")
st.caption("Daily refresh · Data sourced from Zillow API · Powered by dbt + PostgreSQL")

# ── DB connection ─────────────────────────────────────────────────────────────

DB_URL = os.getenv("DATABASE_URL", "postgresql://ohio:ohio_pass@localhost:5432/ohio_realestate")


@st.cache_resource
def get_engine():
    return create_engine(DB_URL, pool_pre_ping=True)


@st.cache_data(ttl=3600)
def load_neighborhood_stats() -> pd.DataFrame:
    return pd.read_sql(
        "SELECT * FROM marts.neighborhood_stats ORDER BY avg_price DESC",
        get_engine(),
    )


@st.cache_data(ttl=3600)
def load_property_valuation(city_filter: str | None = None) -> pd.DataFrame:
    where = f"WHERE city = '{city_filter}'" if city_filter else ""
    return pd.read_sql(
        f"SELECT * FROM marts.property_valuation {where} ORDER BY price DESC LIMIT 500",
        get_engine(),
    )


# ── Load data (with graceful error state) ────────────────────────────────────

try:
    neighborhoods = load_neighborhood_stats()
    data_ok = not neighborhoods.empty
except Exception as e:
    st.error(f"Could not connect to database: {e}")
    st.info("Make sure PostgreSQL is running and `dbt run` has been executed.")
    data_ok = False

if not data_ok:
    st.stop()

# ── Sidebar filters ───────────────────────────────────────────────────────────

with st.sidebar:
    st.header("Filters")
    city_options = ["All Cities"] + sorted(neighborhoods["city"].tolist())
    selected_city = st.selectbox("City", city_options)
    price_range = st.slider(
        "Price range ($)",
        min_value=int(neighborhoods["min_price"].min()),
        max_value=int(neighborhoods["max_price"].max()),
        value=(50_000, 750_000),
        step=5_000,
        format="$%d",
    )
    st.markdown("---")
    st.caption("Built with Airflow · dbt · PostgreSQL · Streamlit")

# ── KPI row ───────────────────────────────────────────────────────────────────

if selected_city != "All Cities":
    row = neighborhoods[neighborhoods["city"] == selected_city].iloc[0]
    kpi_data = row
    kpi_label = selected_city
else:
    # Aggregate across all cities
    kpi_data = None
    kpi_label = "All Ohio Cities"

col1, col2, col3, col4, col5 = st.columns(5)

if kpi_data is not None:
    col1.metric("Avg Price", f"${kpi_data['avg_price']:,.0f}")
    col2.metric("Median Price", f"${kpi_data['median_price']:,.0f}")
    col3.metric("Avg $/sqft", f"${kpi_data['avg_price_sqft']:,.0f}")
    col4.metric("Listings", f"{kpi_data['listings_count']:,}")
    col5.metric("Zip Codes", kpi_data["zip_codes_tracked"])
else:
    col1.metric("Avg Price", f"${neighborhoods['avg_price'].mean():,.0f}")
    col2.metric("Median Price", f"${neighborhoods['median_price'].median():,.0f}")
    col3.metric("Avg $/sqft", f"${neighborhoods['avg_price_sqft'].mean():,.0f}")
    col4.metric("Total Listings", f"{neighborhoods['listings_count'].sum():,}")
    col5.metric("Cities Tracked", len(neighborhoods))

st.divider()

# ── Charts ────────────────────────────────────────────────────────────────────

left, right = st.columns(2)

with left:
    st.subheader("Average Price by City")
    fig = px.bar(
        neighborhoods,
        x="city",
        y="avg_price",
        color="avg_price",
        color_continuous_scale="Blues",
        labels={"avg_price": "Avg Price ($)", "city": "City"},
        text_auto=".3s",
    )
    fig.update_layout(showlegend=False, coloraxis_showscale=False, height=400)
    fig.update_xaxes(tickangle=30)
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Price per Sqft by City")
    fig2 = px.bar(
        neighborhoods.sort_values("avg_price_sqft", ascending=False),
        x="city",
        y="avg_price_sqft",
        color="avg_price_sqft",
        color_continuous_scale="Greens",
        labels={"avg_price_sqft": "$/sqft", "city": "City"},
        text_auto=".2f",
    )
    fig2.update_layout(showlegend=False, coloraxis_showscale=False, height=400)
    fig2.update_xaxes(tickangle=30)
    st.plotly_chart(fig2, use_container_width=True)

# ── Price segment breakdown ───────────────────────────────────────────────────

st.subheader("Market Composition by Price Segment")
segment_cols = ["pct_budget", "pct_mid_range", "pct_premium_plus"]
segment_labels = {"pct_budget": "Budget (<$150k)", "pct_mid_range": "Mid-Range ($150–250k)", "pct_premium_plus": "Premium+ (>$250k)"}
seg_df = neighborhoods[["city"] + segment_cols].melt(id_vars="city", value_vars=segment_cols,
                                                      var_name="segment", value_name="pct")
seg_df["segment"] = seg_df["segment"].map(segment_labels)
fig3 = px.bar(seg_df, x="city", y="pct", color="segment", barmode="stack",
              labels={"pct": "% of Listings", "city": "City"},
              color_discrete_sequence=px.colors.qualitative.Set2)
fig3.update_xaxes(tickangle=30)
st.plotly_chart(fig3, use_container_width=True)

# ── Listings table ────────────────────────────────────────────────────────────

st.divider()
st.subheader("Active Listings")

city_for_table = None if selected_city == "All Cities" else selected_city
properties = load_property_valuation(city_for_table)
properties_filtered = properties[
    (properties["price"] >= price_range[0]) & (properties["price"] <= price_range[1])
]

display_cols = ["address", "city", "price", "sqft", "beds", "baths",
                "price_per_sqft", "price_segment", "days_on_market", "listed_date"]
display_cols = [c for c in display_cols if c in properties_filtered.columns]

st.dataframe(
    properties_filtered[display_cols],
    use_container_width=True,
    height=400,
    column_config={
        "price": st.column_config.NumberColumn("Price", format="$%d"),
        "price_per_sqft": st.column_config.NumberColumn("$/sqft", format="$%.2f"),
        "days_on_market": st.column_config.NumberColumn("Days Listed"),
    },
)

st.caption(f"Showing {len(properties_filtered):,} listings · Last refreshed: {neighborhoods['analysis_date'].max()}")
