-- The one label the assistant answers from for each drug.
-- Rule: keep labels that have all four sections, then prefer labels taken by mouth
-- (a person at home is almost always asking about the tablet or capsule, not the
-- hospital injection), then prefer the newest snapshot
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
            order by (case when upper(coalesce(route,'')) = 'ORAL' then 0
                           when upper(coalesce(route,'')) like '%ORAL%' then 1 else 2 end),
                     snapshot_date desc, effective_date desc, version desc, set_id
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
    manufacturer_name,
    route
from ranked
where rank_in_drug = 1
