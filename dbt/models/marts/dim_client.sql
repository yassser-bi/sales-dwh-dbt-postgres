select
    client_id,
    nom_client,
    email,
    ville,
    date_inscription
from {{ ref('stg_clients') }}
