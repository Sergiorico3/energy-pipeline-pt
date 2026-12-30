select *

from {{ ref('int_production_classified') }}

where source_type = 'unclassified'