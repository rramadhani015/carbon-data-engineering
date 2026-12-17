with stg as (
    select * from {{ ref('stg_emissions') }}
)

select
    md5(concat(iso_code, '-', cast(emission_year as varchar))) as emission_id,
    iso_code,
    emission_year,
    population,
    gdp_usd,
    co2_mt,
    co2_per_capita_t,
    coalesce(coal_co2_mt, 0) + coalesce(oil_co2_mt, 0) + coalesce(gas_co2_mt, 0) as fossil_fuel_co2_mt,
    cement_co2_mt,
    share_global_co2_pct,
    case
        when gdp_usd > 0 and co2_mt is not null
        then (co2_mt * 1000000) / gdp_usd
        else null
    end as co2_intensity_per_gdp_usd
from stg
