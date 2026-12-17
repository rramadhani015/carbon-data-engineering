with source as (
    select * from {{ source('raw', 'owid_co2') }}
),

cleaned as (
    select
        country as country_name,
        iso_code,
        cast(year as integer) as emission_year,
        cast(population as bigint) as population,
        cast(gdp as double) as gdp_usd,
        cast(co2 as double) as co2_mt,
        cast(co2_per_capita as double) as co2_per_capita_t,
        cast(coal_co2 as double) as coal_co2_mt,
        cast(oil_co2 as double) as oil_co2_mt,
        cast(gas_co2 as double) as gas_co2_mt,
        cast(cement_co2 as double) as cement_co2_mt,
        cast(share_global_co2 as double) as share_global_co2_pct
    from source
    where iso_code is not null
      and year is not null
      and length(iso_code) = 3
)

select * from cleaned
