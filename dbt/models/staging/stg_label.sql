-- One row per label, with each section as plain text.
-- The raw table is never changed; this model can always be rebuilt from it.
select
    m.label_key,
    m.snapshot_date,
    m.drug,
    m.set_id,
    m.label_id,
    m.version,
    m.effective_date,
    m.brand_name,
    m.manufacturer_name,
    m.product_type,
    m.route,
    {{ section_text('i.fragment') }} as indications_and_usage,
    {{ section_text('d.fragment') }} as dosage_and_administration,
    {{ section_text('c.fragment') }} as contraindications,
    {{ section_text('x.fragment') }} as drug_interactions,
    {{ table_text('try_cast(dt.fragment as varchar[])') }} as dosage_and_administration_tables,
    {{ table_text('try_cast(xt.fragment as varchar[])') }} as drug_interactions_tables
from {{ ref('stg_label_meta') }} as m
left join {{ ref('stg_frag_indications') }} as i using (label_key)
left join {{ ref('stg_frag_dosage') }} as d using (label_key)
left join {{ ref('stg_frag_contraindications') }} as c using (label_key)
left join {{ ref('stg_frag_interactions') }} as x using (label_key)
left join {{ ref('stg_frag_dosage_table') }} as dt using (label_key)
left join {{ ref('stg_frag_interactions_table') }} as xt using (label_key)
