-- Hype vs. Usage: her arac icin ilgi (GitHub yildizi) ile kullanim (son 30 gun indirme) karsilastirmasi.
-- Siralar ekosistem icinde hesaplanir: PyPI ve npm indirmeleri birbiriyle karsilastirilamaz.
-- kategori_* sutunlari ayni turdeki araclari karsilastirir (framework ile framework, SDK ile SDK):
-- SDK'lar baska araclarin bagimliligi olarak indirilir ve az yildiz alir; genel sira bu yuzden yaniltabilir.
with son_gun as (
    select ekosistem, max(gun) as gun from {{ ref('stg_paket_indirme') }} group by 1
),
indirme as (
    select
        i.ekosistem, i.paket,
        sum(case when i.gun >  s.gun - interval 30 day then i.indirme else 0 end) as indirme_30g,
        sum(case when i.gun <= s.gun - interval 30 day and i.gun > s.gun - interval 60 day then i.indirme else 0 end) as indirme_onceki_30g,
        count(distinct case when i.gun > s.gun - interval 30 day then i.gun end) as gun_sayisi_30g,
        max(s.gun) as indirme_son_gun
    from {{ ref('stg_paket_indirme') }} i
    join son_gun s using (ekosistem)
    group by 1, 2
),
yildiz_son as (
    select repo, yildiz, gun from {{ ref('stg_arac_github') }}
    qualify row_number() over (partition by repo order by gun desc) = 1
),
yildiz_7g as (
    -- 7 gun once (ya da en yakin onceki) anlik goruntu; yeterli gecmis yoksa NULL
    select y.repo, y.yildiz - o.yildiz as yildiz_7g_artis
    from yildiz_son y
    join {{ ref('stg_arac_github') }} o on o.repo = y.repo and o.gun <= y.gun - interval 7 day
    qualify row_number() over (partition by y.repo order by o.gun desc) = 1
),
birlesik as (
    select
        a.arac, a.ekosistem, a.paket, a.github_repo, a.kategori,
        ys.yildiz,
        y7.yildiz_7g_artis,
        coalesce(i.indirme_30g, 0) as indirme_30g,
        i.indirme_onceki_30g,
        i.gun_sayisi_30g,
        i.indirme_son_gun,
        ys.gun as yildiz_gunu
    from {{ ref('araclar') }} a
    left join indirme i on i.ekosistem = a.ekosistem and i.paket = a.paket
    left join yildiz_son ys on ys.repo = a.github_repo
    left join yildiz_7g y7 on y7.repo = a.github_repo
)
select
    arac, ekosistem, paket, github_repo, kategori,
    yildiz,
    yildiz_7g_artis,
    indirme_30g,
    indirme_onceki_30g,
    case when indirme_onceki_30g > 0
         then round(100.0 * (indirme_30g - indirme_onceki_30g) / indirme_onceki_30g, 1) end as indirme_buyume_yuzde,
    case when yildiz > 0 then round(indirme_30g * 1.0 / yildiz, 1) end as yildiz_basina_indirme,
    cast(rank() over (partition by ekosistem order by yildiz desc nulls last) as integer) as ilgi_sirasi,
    cast(rank() over (partition by ekosistem order by indirme_30g desc) as integer) as kullanim_sirasi,
    cast(rank() over (partition by ekosistem order by indirme_30g desc)
       - rank() over (partition by ekosistem order by yildiz desc nulls last) as integer) as hype_farki,
    cast(rank() over (partition by ekosistem, kategori order by yildiz desc nulls last) as integer) as kategori_ilgi_sirasi,
    cast(rank() over (partition by ekosistem, kategori order by indirme_30g desc) as integer) as kategori_kullanim_sirasi,
    cast(rank() over (partition by ekosistem, kategori order by indirme_30g desc)
       - rank() over (partition by ekosistem, kategori order by yildiz desc nulls last) as integer) as kategori_hype_farki,
    count(*) over (partition by ekosistem, kategori) as kategori_arac_sayisi,
    gun_sayisi_30g,
    indirme_son_gun,
    yildiz_gunu
from birlesik
order by ekosistem, hype_farki desc, arac