{#
  openFDA keeps tables as HTML in separate fields. This turns a list of HTML
  strings (a VARCHAR[] expression) into plain text: one line per table row,
  cells separated by " | ". It handles the simple tables found in labels and is
  covered by tests/table_text_macro.sql. A missing or empty table gives NULL.
#}
{% macro table_text(list_expr) -%}
    nullif(
        regexp_replace(
            regexp_replace(
              regexp_replace(
                regexp_replace(
                  replace(replace(replace(replace(replace(replace(
                    regexp_replace(
                      regexp_replace(
                        regexp_replace(
                          array_to_string(coalesce({{ list_expr }}, []::varchar[]), chr(10)),
                          '(?i)</t[dh]\s*>', ' | ', 'g'),
                        '(?i)</tr\s*>', chr(10), 'g'),
                      '<[^>]*>', '', 'g'),
                    '&nbsp;', ' '), '&amp;', '&'), '&lt;', '<'), '&gt;', '>'), '&quot;', '"'), '&#160;', ' '),
                  '[ \t]*\|[ \t]*(\n|$)', '\1', 'g'),
                '[ \t]+', ' ', 'g'),
              '(\s*\n\s*)+', chr(10), 'g'),
            '^\s+|\s+$', '', 'g')
        ,
        ''
    )
{%- endmacro %}
