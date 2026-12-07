-- Yönlendiren siteler: kaynak türüne göre sınıflandırılır
select
    cast(snapshot as date)   as anlik_gorunum_gunu,
    repo,
    lower(referrer)          as yonlendiren,
    case
        when lower(referrer) like '%asenabeshiktepeli.github.io%' then 'Kendi sitem'
        when lower(referrer) like '%github.com%'                  then 'GitHub içi'
        when lower(referrer) like '%linkedin%'                    then 'LinkedIn'
        when regexp_matches(lower(referrer), 'google|bing|duckduckgo|yandex') then 'Arama motoru'
        else 'Diğer'
    end                      as kaynak_turu,
    cast(count as integer)   as ziyaret,
    cast(uniques as integer) as tekil_ziyaretci
from {{ source('bronze', 'yonlendiren') }}
