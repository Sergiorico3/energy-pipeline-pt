select
    date,
    hour,
    source,
    count(*) as total

from {{ ref('stg_production') }}

group by
    date,
    hour,
    source

having count(*) > 1