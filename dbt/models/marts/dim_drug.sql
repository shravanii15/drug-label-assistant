-- One row per drug in the reviewed list, with its availability check result.
select
    d.generic_name,
    d.therapeutic_area,
    d.review_status,
    d.verified_by,
    cast(d.verified_on as date) as verified_on,
    c.status as availability_status,
    c.single_ingredient_in_window,
    c.checked_on
from {{ ref('drugs') }} as d
left join {{ ref('drug_check') }} as c
    on d.generic_name = c.generic_name
