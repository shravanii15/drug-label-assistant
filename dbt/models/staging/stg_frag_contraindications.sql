-- One section's raw JSON fragment per label (contraindications).
select
    cast(snapshot_date as varchar) || '|' || drug || '|' || set_id as label_key,
    raw_json -> '$.contraindications' as fragment
from {{ raw_label_by_snapshot() }} as r
