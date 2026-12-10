-- Release Radar: did a release change daily downloads?
-- For each major/minor release: average daily downloads in the 14 days before vs the 14 days after
-- (release day excluded), compared with the median change of the other packages in the same
-- ecosystem over the same days ("market"). Releases with another major/minor release of the same
-- package within 14 days are flagged, because their effects cannot be separated.
{{ config(contract={'enforced': false}) }}

with surum as (
    select ekosistem, paket, surum, surum_turu, cast(yayin_tarihi as date) as yayin_gunu
    from read_csv('public_data/surumler.csv', header = true, all_varchar = true)
    where surum_turu in ('major', 'minor')
),

indirme as (
    select cast(gun as date) as gun, ekosistem, paket, cast(indirme as double) as indirme
    from {{ ref('stg_paket_indirme') }}
),

son_gun as (select ekosistem, max(gun) as son from indirme group by 1),

-- every package's before/after averages around every release day of its ecosystem
pencere as (
    select
        s.ekosistem, s.paket as surum_paketi, s.surum, s.yayin_gunu, i.paket,
        avg(i.indirme) filter (where i.gun between s.yayin_gunu - 14 and s.yayin_gunu - 1) as once_ort,
        avg(i.indirme) filter (where i.gun between s.yayin_gunu + 1 and s.yayin_gunu + 14) as sonra_ort,
        count(*) filter (where i.gun between s.yayin_gunu - 14 and s.yayin_gunu - 1) as once_gun,
        count(*) filter (where i.gun between s.yayin_gunu + 1 and s.yayin_gunu + 14) as sonra_gun
    from surum s
    join indirme i
      on i.ekosistem = s.ekosistem
     and i.gun between s.yayin_gunu - 14 and s.yayin_gunu + 14
    group by all
),

degisim as (
    select *, case when once_ort > 0 then 100.0 * (sonra_ort - once_ort) / once_ort end as degisim_yuzde
    from pencere
),

piyasa as (
    select ekosistem, surum_paketi, surum, median(degisim_yuzde) as piyasa_degisim_yuzde,
           count(*) as piyasa_paket_sayisi
    from degisim
    where paket <> surum_paketi and once_gun >= 10 and sonra_gun >= 10
    group by all
),

cakisan as (
    select a.ekosistem, a.paket, a.surum, count(b.surum) as cakisan_surum
    from surum a
    left join surum b
      on b.ekosistem = a.ekosistem and b.paket = a.paket and b.surum <> a.surum
     and b.yayin_gunu between a.yayin_gunu - 14 and a.yayin_gunu + 14
    group by all
)

select
    d.ekosistem,
    d.surum_paketi as paket,
    t.arac,
    t.kategori,
    d.surum,
    s.surum_turu,
    d.yayin_gunu,
    round(d.once_ort, 0) as once_gunluk_ort,
    round(d.sonra_ort, 0) as sonra_gunluk_ort,
    round(d.degisim_yuzde, 1) as degisim_yuzde,
    round(p.piyasa_degisim_yuzde, 1) as piyasa_degisim_yuzde,
    round(d.degisim_yuzde - p.piyasa_degisim_yuzde, 1) as net_etki_puan,
    c.cakisan_surum,
    case
        when d.sonra_gun < 10 or d.yayin_gunu > g.son - 14 then 'veri_bekleniyor'
        when d.once_gun < 10 then 'oncesi_eksik'
        when c.cakisan_surum > 0 then 'cakisiyor'
        else 'hazir'
    end as durum
from degisim d
join surum s on s.ekosistem = d.ekosistem and s.paket = d.surum_paketi and s.surum = d.surum
join cakisan c on c.ekosistem = d.ekosistem and c.paket = d.surum_paketi and c.surum = d.surum
join son_gun g on g.ekosistem = d.ekosistem
left join piyasa p on p.ekosistem = d.ekosistem and p.surum_paketi = d.surum_paketi and p.surum = d.surum
left join {{ ref('araclar') }} t on t.ekosistem = d.ekosistem and t.paket = d.surum_paketi
where d.paket = d.surum_paketi
