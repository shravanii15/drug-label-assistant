{# Reads raw_label one snapshot at a time and stacks the results.
   Scanning the whole table in one pass ran out of memory under the 1 GB cap
   once a second snapshot was loaded; one pass per snapshot does not. #}
{% macro raw_label_by_snapshot() %}
  {% set dates = [] %}
  {% if execute %}
    {% set res = run_query("select distinct cast(snapshot_date as varchar) from " ~ source('raw', 'raw_label') ~ " order by 1") %}
    {% for row in res.rows %}{% do dates.append(row[0]) %}{% endfor %}
  {% endif %}
  {% if dates | length == 0 %}
    (select * from {{ source('raw', 'raw_label') }})
  {% else %}
    (
    {% for d in dates %}
      select * from {{ source('raw', 'raw_label') }} where snapshot_date = date '{{ d }}'
      {% if not loop.last %} union all {% endif %}
    {% endfor %}
    )
  {% endif %}
{% endmacro %}
