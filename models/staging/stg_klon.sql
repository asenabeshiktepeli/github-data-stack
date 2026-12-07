select
    cast(date as date)       as gun,
    repo,
    cast(clones as integer)  as klon,
    cast(uniques as integer) as tekil_klonlayan
from {{ source('bronze', 'klon') }}
