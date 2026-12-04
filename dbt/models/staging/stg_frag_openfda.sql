-- The small "openfda" block per label (brand, manufacturer, product type).
select
    cast(snapshot_date as varchar) || '|' || drug || '|' || set_id as label_key,
    snapshot_date,
    drug,
    set_id,
    label_id,
    version,
    effective_time,
    raw_json -> '$.openfda' as openfda
from {{ source('raw', 'raw_label') }}
