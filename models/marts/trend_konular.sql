-- GOLD: son anlık görüntüde en çok öne çıkan konu etiketleri
with son as (
    select * from {{ ref('stg_trend') }}
    where gun = (select max(gun) from {{ ref('stg_trend') }}) and konular_ham is not null
),
etiket as (
    select gun, repo, yildiz, unnest(string_split(konular_ham, '|')) as konu from son
)
select konu, count(*) as repo_sayisi, sum(yildiz) as toplam_yildiz, max(gun) as olcum_gunu
from etiket
group by konu
order by repo_sayisi desc, toplam_yildiz desc
