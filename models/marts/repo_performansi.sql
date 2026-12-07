-- GOLD: her reponun son 7 gün performansı, bir önceki 7 günle karşılaştırmalı
with son_gun as (
    select max(gun) as gun from {{ ref('stg_goruntulenme') }}
),
trafik as (
    select
        g.repo,
        sum(case when g.gun >  s.gun - interval 7 day                                   then g.goruntulenme else 0 end) as goruntulenme_7g,
        sum(case when g.gun >  s.gun - interval 7 day                                   then g.tekil_ziyaretci else 0 end) as tekil_7g,
        sum(case when g.gun <= s.gun - interval 7 day and g.gun > s.gun - interval 14 day then g.goruntulenme else 0 end) as goruntulenme_onceki_7g,
        sum(g.goruntulenme)  as goruntulenme_toplam,
        min(g.gun)           as ilk_veri_gunu,
        count(distinct g.gun) as veri_gun_sayisi
    from {{ ref('stg_goruntulenme') }} g cross join son_gun s
    group by g.repo
),
son_durum as (
    select * from {{ ref('stg_repolar') }}
    qualify row_number() over (partition by repo order by gun desc) = 1
)
select
    d.repo,
    d.dil,
    d.yildiz,
    d.son_push,
    coalesce(t.goruntulenme_7g, 0)        as goruntulenme_7g,
    coalesce(t.tekil_7g, 0)               as tekil_7g,
    coalesce(t.goruntulenme_onceki_7g, 0) as goruntulenme_onceki_7g,
    case when coalesce(t.goruntulenme_onceki_7g, 0) = 0 then null
         else round(100.0 * (t.goruntulenme_7g - t.goruntulenme_onceki_7g) / t.goruntulenme_onceki_7g, 1)
    end                                   as degisim_yuzde,
    coalesce(t.goruntulenme_toplam, 0)    as goruntulenme_toplam,
    t.ilk_veri_gunu,
    coalesce(t.veri_gun_sayisi, 0)        as veri_gun_sayisi
from son_durum d
left join trafik t using (repo)
order by goruntulenme_7g desc, goruntulenme_toplam desc, d.repo
