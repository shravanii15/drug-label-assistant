-- The one label the assistant answers from for each drug.
-- Rule: from the latest snapshot, keep labels that have all four sections,
-- then take the newest effective date, then the highest version, then the
-- smallest set_id so the choice is the same on every run.
with latest as (
    select * from {{ ref('stg_label') }}
    where snapshot_date = (select max(snapshot_date) from {{ ref('stg_label') }})
      and indications_and_usage is not null
      and dosage_and_administration is not null
      and contraindications is not null
      and drug_interactions is not null
),
ranked as (
    select
        *,
        row_number() over (
            partition by drug
            order by effective_date desc, version desc, set_id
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
