with stg as (
    select * from {{ ref('stg_emissions') }}
)

select
    iso_code,
    max(country_name) as country_name,
    min(emission_year) as first_reported_year,
    max(emission_year) as latest_reported_year
from stg
group by iso_code
