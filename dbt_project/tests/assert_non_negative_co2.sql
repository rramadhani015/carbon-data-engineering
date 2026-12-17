-- Ensure reported national CO2 emissions are never negative
select
    emission_id,
    iso_code,
    emission_year,
    co2_mt
from {{ ref('fct_emissions') }}
where co2_mt < 0
