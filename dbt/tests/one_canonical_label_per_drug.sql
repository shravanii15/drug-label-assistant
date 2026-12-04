-- Fails (returns rows) if any listed drug has no canonical label.
select generic_name
from {{ ref('dim_drug') }}
where generic_name not in (select drug from {{ ref('canonical_label') }})
