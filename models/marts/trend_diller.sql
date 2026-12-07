-- GOLD: son anlık görüntüde yeni popüler projelerin dilleri
select dil, count(*) as repo_sayisi, sum(yildiz) as toplam_yildiz,
       round(100.0 * count(*) / sum(count(*)) over (), 1) as pay_yuzde, max(gun) as olcum_gunu
from {{ ref('stg_trend') }}
where gun = (select max(gun) from {{ ref('stg_trend') }})
group by dil
order by repo_sayisi desc
