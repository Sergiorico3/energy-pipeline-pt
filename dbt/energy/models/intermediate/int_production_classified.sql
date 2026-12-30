select
    date,
    hour,
    timestamp,
    source,
    value_mw,

    case
        when source in (
            'Hídrica',
            'Solar',
            'Eólica',
            'Biomassa',
            'Ondas'
        ) then 'renewable'

        when source in (
            'Gás Natural',
            'Carvão'
        ) then 'fossil'

        when source = 'Outra Térmica'
            then 'other_generation'

        when source = 'Injeção de Baterias'
            then 'storage_discharge'

        when source in (
            'Bombagem',
            'Consumo Baterias'
        ) then 'storage_consumption'

        when source in (
            'Consumo',
            'Consumo + Armazenamento'
        ) then 'consumption'

        when source = 'Importação'
            then 'import'

        when source = 'Exportação'
            then 'export'

        else 'unclassified'
    end as source_type,

    case
        when source in (
            'Hídrica',
            'Solar',
            'Eólica',
            'Biomassa',
            'Ondas',
            'Gás Natural',
            'Carvão',
            'Outra Térmica'
        ) then true
        else false
    end as is_primary_generation

from {{ ref('mart_energy_production') }}