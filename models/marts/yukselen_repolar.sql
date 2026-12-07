-- GOLD: ivme — son iki anlık görüntü arasında en çok yıldız kazanan repolar
-- (En az iki farklı günün verisi gerekir; tek gün varsa tablo boş kalır.)
with gunler as (
    select distinct gun from {{ ref('stg_trend') }} order by gun desc limit 2
),
son as (select * from {{ ref('stg_trend') }} where gun = (select max(gun) from gunler)),
onceki as (select * from {{ ref('stg_trend') }} where gun = (select min(gun) from gunler) and (select count(*) from gunler) = 2)
select s.repo, s.dil, s.aciklama, o.yildiz as onceki_yildiz, s.yildiz as son_yildiz,
       s.yildiz - o.yildiz as kazanilan_yildiz, o.gun as onceki_gun, s.gun as son_gun, s.url
from son s join onceki o using (repo)
order by kazanilan_yildiz desc
