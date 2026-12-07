{# Verilen sütunların birlikte benzersiz olduğunu test eder (ör. bir repo için her gün tek satır) #}
{% test benzersiz_kombinasyon(model, sutunlar) %}
select {{ sutunlar | join(', ') }}, count(*) as adet
from {{ model }}
group by {{ sutunlar | join(', ') }}
having count(*) > 1
{% endtest %}
