-- GOLD: en son anlık görüntüye göre ziyaretçilerin nereden geldiği
with son as (
    select * from {{ ref('stg_yonlendiren') }}
    where anlik_gorunum_gunu = (select max(anlik_gorunum_gunu) from {{ ref('stg_yonlendiren') }})
)
select
    kaynak_turu,
    repo,
    sum(ziyaret)          as ziyaret_14g,
    sum(tekil_ziyaretci)  as tekil_14g,
    max(anlik_gorunum_gunu) as olcum_gunu
from son
group by kaynak_turu, repo
