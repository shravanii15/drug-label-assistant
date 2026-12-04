{#
  openFDA stores each label section as a list of text pieces. This takes the
  JSON fragment for one section, joins the pieces into one string and turns an
  empty section into NULL, so "missing" always means NULL and never an empty
  string.
#}
{% macro section_text(fragment_col) -%}
    nullif(
        trim(
            array_to_string(
                coalesce(try_cast({{ fragment_col }} as varchar[]), []::varchar[]),
                chr(10) || chr(10)
            )
        ),
        ''
    )
{%- endmacro %}
