/*
  stg_listings — first transformation layer.

  Reads from raw.listings, casts types, cleans nulls, deduplicates so that
  each (address, listed_date) pair appears exactly once (latest load wins).
*/

with source as (

    select * from {{ source('raw', 'listings') }}

),

cleaned as (

    select
        id,
        trim(address)                               as address,
        trim(city)                                  as city,
        coalesce(trim(state), 'OH')                 as state,
        trim(zip_code)                              as zip_code,

        -- Numeric casts with null guards
        cast(price   as integer)                    as price,
        cast(sqft    as integer)                    as sqft,
        cast(beds    as integer)                    as beds,
        round(cast(baths as numeric), 1)            as baths,

        -- Recalculate to guarantee consistency
        case
            when sqft > 0 then round(cast(price as numeric) / sqft, 2)
            else null
        end                                         as price_per_sqft,

        cast(listed_date as date)                   as listed_date,
        lower(trim(property_type))                  as property_type,
        lower(trim(status))                         as status,
        lower(trim(source))                         as source,
        loaded_at

    from source
    where
        address   is not null
        and price > 0
        and price < 50000000   -- sanity cap; no $50M listings in Ohio data

),

deduped as (

    select
        *,
        row_number() over (
            partition by address, listed_date
            order by loaded_at desc
        ) as row_num

    from cleaned

)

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
    status,
    source,
    loaded_at

from deduped
where row_num = 1
