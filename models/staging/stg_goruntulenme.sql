select
    cast(date as date)       as gun,
    repo,
    cast(views as integer)   as goruntulenme,
    cast(uniques as integer) as tekil_ziyaretci
from {{ source('bronze', 'goruntulenme') }}
