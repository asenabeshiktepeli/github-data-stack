{# Şema adları doğrudan bronze / silver / gold olsun (dbt'nin "main_silver" ön ekini kaldırır) #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
