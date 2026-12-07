-- SILVER: GitHub Nabzı anlık görüntüleri
select
    cast(date as date)                          as gun,
    repo,
    cast(stars as integer)                      as yildiz,
    cast(forks as integer)                      as fork,
    coalesce(nullif(language, ''), 'Belirsiz')  as dil,
    nullif(topics, '')                          as konular_ham,
    description                                 as aciklama,
    try_cast(nullif(created_at, '') as date)    as acilis_gunu,
    url
from {{ source('bronze', 'trend') }}
