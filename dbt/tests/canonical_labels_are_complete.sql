-- Fails (returns rows) if the label the assistant reads has any blank section.
select c.label_key
from {{ ref('canonical_label') }} as c
join {{ ref('stg_label') }} as s using (label_key)
where s.indications_and_usage is null
   or s.dosage_and_administration is null
   or s.contraindications is null
   or s.drug_interactions is null
