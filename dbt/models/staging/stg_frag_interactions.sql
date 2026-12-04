-- One section's raw JSON fragment per label (drug_interactions).
select
    cast(snapshot_date as varchar) || '|' || drug || '|' || set_id as label_key,
    raw_json -> '$.drug_interactions' as fragment
from {{ source('raw', 'raw_label') }}
