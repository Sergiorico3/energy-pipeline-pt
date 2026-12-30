select *

from {{ ref('stg_production') }}

where value_mw < 0