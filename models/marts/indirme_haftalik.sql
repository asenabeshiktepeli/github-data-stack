-- Arac basina haftalik indirme (yalnizca 7 gunu tam olan haftalar); trend grafikleri icin.
with h as (
    select ekosistem, paket, date_trunc('week', gun) as hafta, sum(indirme) as indirme, count(*) as gun_sayisi
    from {{ ref('stg_paket_indirme') }}
    group by 1, 2, 3
)
select a.arac, h.ekosistem, h.paket, cast(h.hafta as date) as hafta, h.indirme
from h
join {{ ref('araclar') }} a on a.ekosistem = h.ekosistem and a.paket = h.paket
where h.gun_sayisi = 7
order by a.arac, hafta
