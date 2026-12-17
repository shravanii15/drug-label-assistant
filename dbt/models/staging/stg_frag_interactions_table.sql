-- The drug interactions table field (HTML) per label, if the label has one.
select
    cast(snapshot_date as varchar) || '|' || drug || '|' || set_id as label_key,
    raw_json -> '$.drug_interactions_table' as fragment
from {{ raw_label_by_snapshot() }} as r
