-- One row per downloaded file, with the hash recorded when it was pulled.
select
    snapshot_date,
    drug,
    file_name,
    file_sha256,
    file_bytes,
    labels_kept,
    matching_labels_total
from {{ source('raw', 'raw_snapshot_file') }}
