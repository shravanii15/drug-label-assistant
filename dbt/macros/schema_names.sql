{#
  Use the schema names from dbt_project.yml as they are (staging, marts,
  reference). By default dbt would glue them onto the target schema and give
  names like main_staging, which are harder to read.
#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
