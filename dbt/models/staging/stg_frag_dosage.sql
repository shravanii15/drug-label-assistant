-- One section's raw JSON fragment per label (dosage_and_administration).
select
    cast(snapshot_date as varchar) || '|' || drug || '|' || set_id as label_key,
    raw_json -> '$.dosage_and_administration' as fragment
from {{ raw_label_by_snapshot() }} as r
