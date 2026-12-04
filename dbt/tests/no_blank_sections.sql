-- Fails (returns rows) if a section is present but blank.
select section_key
from {{ ref('label_section') }}
where trim(section_text) = ''
