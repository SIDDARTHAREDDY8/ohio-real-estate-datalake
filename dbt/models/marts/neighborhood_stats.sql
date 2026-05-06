/*
  neighborhood_stats — city-level dimension/aggregate.

  Refreshed daily; drives the KPIs and bar charts in the Streamlit dashboard.
*/

with listings as (

    select * from {{ ref('stg_listings') }}

),

city_agg as (

    select
        city,
        state,

        -- Volume
        count(*)                                    as listings_count,
        count(distinct zip_code)                    as zip_codes_tracked,

        -- Price stats
        round(avg(price))                           as avg_price,
        round(percentile_cont(0.5) within group (order by price))
                                                    as median_price,
        min(price)                                  as min_price,
        max(price)                                  as max_price,

        -- Size / value
        round(avg(price_per_sqft), 2)               as avg_price_sqft,
        round(avg(sqft))                            as avg_sqft,
        round(avg(beds), 1)                         as avg_beds,
        round(avg(baths), 1)                        as avg_baths,

        -- Price segment breakdown (% of listings)
        round(
            100.0 * sum(case when price < 150000 then 1 else 0 end) / count(*), 1
        )                                           as pct_budget,
        round(
            100.0 * sum(case when price between 150000 and 250000 then 1 else 0 end) / count(*), 1
        )                                           as pct_mid_range,
        round(
            100.0 * sum(case when price > 250000 then 1 else 0 end) / count(*), 1
        )                                           as pct_premium_plus,

        current_date                                as analysis_date

    from listings
    group by city, state

)

select * from city_agg
order by avg_price desc
