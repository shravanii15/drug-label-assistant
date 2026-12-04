-- Labels per drug and section, for the coverage page. Counts real rows only.
select
    drug,
    section_name,
    count(*) as labels_with_section,
    cast(median(char_count) as integer) as median_chars,
    max(char_count) as max_chars
from {{ ref('label_section') }}
group by drug, section_name
