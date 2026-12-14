-- One row per label and section, with the text the assistant will chunk and cite.
-- Sections that are missing (NULL) are left out.
{% set sections = ['indications_and_usage', 'dosage_and_administration',
                   'contraindications', 'drug_interactions',
                   'dosage_and_administration_tables', 'drug_interactions_tables'] %}
with unpivoted as (
    {% for s in sections %}
    select label_key, snapshot_date, drug, set_id, '{{ s }}' as section_name, {{ s }} as section_text
    from {{ ref('stg_label') }}
    where {{ s }} is not null
    {% if not loop.last %}union all{% endif %}
    {% endfor %}
)
select
    label_key || '|' || section_name as section_key,
    label_key,
    snapshot_date,
    drug,
    set_id,
    section_name,
    section_text,
    length(section_text) as char_count,
    array_length(string_split(regexp_replace(section_text, '\s+', ' ', 'g'), ' ')) as word_count
from unpivoted
