
with classified_production as (

    select
        date,
        source_type,
        value_mw * 0.25 as energy_mwh

    from {{ ref('int_production_classified') }}

    where is_primary_generation = true

),

daily_aggregation as (

    select
        date,

        sum(case
            when source_type = 'renewable'
            then energy_mwh else 0
        end) as renewable_mwh,

        sum(case
            when source_type = 'fossil'
            then energy_mwh else 0
        end) as fossil_mwh,

        sum(case
            when source_type = 'other_generation'
            then energy_mwh else 0
        end) as other_generation_mwh

    from classified_production

    group by date

),

daily_totals as (

    select
        date,
        renewable_mwh,
        fossil_mwh,
        other_generation_mwh,

        renewable_mwh
            + fossil_mwh
            + other_generation_mwh
            as total_generation_mwh

    from daily_aggregation

)

select
    date,
    renewable_mwh,
    fossil_mwh,
    other_generation_mwh,
    total_generation_mwh,

    round(
        100.0 * renewable_mwh
        / nullif(total_generation_mwh, 0),
        2
    ) as renewable_share_pct

from daily_totals
