-- One row per drug in the reviewed list, with its availability check result.
select
    d.generic_name,
    d.therapeutic_area,
    d.review_status,
    d.verified_by,
    cast(d.verified_on as date) as verified_on,
    -- Human-verified drugs were checked by the availability script (drug_check).
    -- Rule-checked drugs get the same ok / thin / none from what the pull actually kept.
    coalesce(c.status, case when f.labels_kept >= 5 then 'ok'
                            when f.labels_kept > 0 then 'thin'
                            else 'none' end) as availability_status,
    coalesce(c.single_ingredient_in_window, f.labels_kept) as single_ingredient_in_window,
    c.checked_on
from {{ ref('drugs') }} as d
left join {{ ref('drug_check') }} as c
    on d.generic_name = c.generic_name
left join (
    select drug, max_by(labels_kept, snapshot_date) as labels_kept
    from {{ ref('stg_snapshot_file') }}
    group by drug
) as f on d.generic_name = f.drug
