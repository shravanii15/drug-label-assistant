-- One section's raw JSON fragment per label (indications_and_usage).
select
    cast(snapshot_date as varchar) || '|' || drug || '|' || set_id as label_key,
    raw_json -> '$.indications_and_usage' as fragment
from {{ raw_label_by_snapshot() }} as r
