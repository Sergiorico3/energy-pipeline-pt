select
    date,
    interval_index,
    hour,
    -- hora local, repetida quando os relogios recuam
    timestamp,
    source,
    value_mw,
    source_type,
    is_primary_generation

from {{ ref('int_production_classified') }}