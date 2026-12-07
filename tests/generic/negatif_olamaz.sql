{% test negatif_olamaz(model, column_name) %}
select * from {{ model }} where {{ column_name }} < 0
{% endtest %}
