-- Fails (returns a row) if the HTML-to-text macro does not give the expected text.
with cases as (
    select 'simple table with entities' as name,
           {{ table_text("['<table><tr><th>Dose</th><th>Weight</th></tr><tr><td>5 mg</td><td>10&nbsp;kg &amp; up</td></tr></table>']") }} as got,
           'Dose | Weight' || chr(10) || '5 mg | 10 kg & up' as expected
    union all
    select 'two tables in the list',
           {{ table_text("['<table><tr><td>A</td></tr></table>', '<table><tr><td>B</td><td>C</td></tr></table>']") }},
           'A' || chr(10) || 'B | C'
    union all
    select 'empty list gives null', {{ table_text("[]::varchar[]") }}, null
    union all
    select 'only tags gives null', {{ table_text("['<table><tr><td> </td></tr></table>']") }}, null
)
select name, got, expected
from cases
where got is distinct from expected
