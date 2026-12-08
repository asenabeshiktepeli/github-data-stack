-- Izlenen araclarin repolari icin gunluk yildiz anlik goruntusu.
select
    cast("date" as date) as gun,
    repo,
    cast(stars as integer) as yildiz,
    cast(forks as integer) as fork,
    cast(open_issues as integer) as acik_issue
from {{ source('bronze', 'arac_github') }}
