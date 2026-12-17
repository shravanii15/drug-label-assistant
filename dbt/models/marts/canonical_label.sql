-- The one label the assistant answers from for each drug.
-- Rule: keep labels that have all four sections, then prefer the newest snapshot
-- that has the drug (drugs were pulled in more than one dated snapshot), then the
-- newest effective date, then the highest version, then the smallest set_id so
-- the choice is the same on every run.
with latest as (
    select * from {{ ref('stg_label') }}
    where indications_and_usage is not null
      and dosage_and_administration is not null
      and contraindications is not null
      and drug_interactions is not null
),
ranked as (
    select
        *,
        row_number() over (
            partition by drug
            order by snapshot_date desc, effective_date desc, version desc, set_id
        ) as rank_in_drug
    from latest
)
select
    label_key,
    snapshot_date,
    drug,
    set_id,
    version,
    effective_date,
    brand_name,
    manufacturer_name
from ranked
where rank_in_drug = 1
