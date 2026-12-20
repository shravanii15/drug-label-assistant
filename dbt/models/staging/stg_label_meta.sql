-- Small label fields only. The big text sections live in the stg_frag_*
-- models, one each, because labels can be over 1 MB and reading several large
-- JSON pieces at once runs out of memory on a small laptop.
select
    label_key,
    snapshot_date,
    drug,
    set_id,
    label_id,
    try_cast(version as integer) as version,
    cast(try_strptime(effective_time, '%Y%m%d') as date) as effective_date,
    openfda ->> '$.brand_name[0]' as brand_name,
    openfda ->> '$.manufacturer_name[0]' as manufacturer_name,
    openfda ->> '$.product_type[0]' as product_type,
    array_to_string(try_cast(openfda -> '$.route' as varchar[]), ', ') as route
from {{ ref('stg_frag_openfda') }}
