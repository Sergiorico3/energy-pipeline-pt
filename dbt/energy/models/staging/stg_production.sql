select
    cast(date as date) as date,
    interval_index,
    strptime(hour, '%H:%M')::time as hour,
    source,
    cast(value_mw as double) as value_mw,
    ingested_at

from {{ source('energy', 'raw_production') }}