-- PyPI ve npm gunluk indirmeleri tek tabloda: gun, ekosistem, paket, indirme.
with pypi as (
    select cast("date" as date) as gun, 'pypi' as ekosistem, package as paket, cast(downloads as bigint) as indirme
    from {{ source('bronze', 'pypi') }}
),
npm as (
    select cast("date" as date) as gun, 'npm' as ekosistem, package as paket, cast(downloads as bigint) as indirme
    from {{ source('bronze', 'npm') }}
)
select * from pypi
union all
select * from npm
