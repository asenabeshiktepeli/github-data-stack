-- SILVER: tipler düzeltilir, sütun adları standartlaşır
select
    cast(date as date)                        as gun,
    repo,
    lower(private) = 'true'                   as gizli_mi,
    cast(stars as integer)                    as yildiz,
    cast(forks as integer)                    as fork,
    cast(watchers as integer)                 as izleyici,
    cast(open_issues as integer)              as acik_issue,
    cast(size_kb as integer)                  as boyut_kb,
    coalesce(nullif(language, ''), 'Belge')   as dil,  -- dil algilanmayan repolar (Markdown/metin)
    try_cast(nullif(pushed_at, '') as date)   as son_push,
    _yuklenme_zamani
from {{ source('bronze', 'repolar') }}
