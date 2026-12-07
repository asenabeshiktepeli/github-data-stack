-- GOLD: her gün tüm repoların toplam trafiği (zaman serisi)
select
    g.gun,
    sum(g.goruntulenme)                               as goruntulenme,
    sum(g.tekil_ziyaretci)                            as tekil_ziyaretci,
    coalesce(sum(k.klon), 0)                          as klon,
    count(distinct case when g.goruntulenme > 0 then g.repo end) as ziyaret_alan_repo
from {{ ref('stg_goruntulenme') }} g
left join {{ ref('stg_klon') }} k using (gun, repo)
group by g.gun
