select
    date,
    hour,
    source,
    value_mw,

    date + hour as timestamp

from {{ ref('stg_production') }}