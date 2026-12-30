select
    date,
    interval_index,
    source,
    count(*) as total

from {{ ref('stg_production') }}

group by
    date,
    interval_index,
    source

having count(*) > 1