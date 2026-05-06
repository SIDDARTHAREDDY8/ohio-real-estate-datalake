/*
  property_valuation — fact table.

  One row per active listing (latest snapshot per address).
  Adds price_segment to support dashboard filtering and recruiter-visible segments.
*/

with base as (

    select * from {{ ref('stg_listings') }}

),

ranked as (

    -- Keep only the most recent listing per physical address
    select
        *,
        row_number() over (
            partition by address
            order by listed_date desc, loaded_at desc
        ) as listing_rank

    from base
    where status = 'active' or status is null

),

segmented as (

    select
        address,
        city,
        state,
        zip_code,
        price,
        sqft,
        beds,
        baths,
        price_per_sqft,
        listed_date,
        property_type,
        source,

        case
            when price < 150000               then 'budget'
            when price between 150000 and 250000 then 'mid-range'
            when price between 250001 and 500000 then 'premium'
            else                                   'luxury'
        end                                   as price_segment,

        case
            when sqft < 1000                  then 'small'
            when sqft between 1000 and 2000   then 'medium'
            else                               'large'
        end                                   as size_segment,

        -- Days since listing (useful for "stale" analysis)
        current_date - listed_date            as days_on_market

    from ranked
    where listing_rank = 1

)

select * from segmented
