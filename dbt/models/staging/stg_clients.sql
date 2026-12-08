-- Nettoyage des clients : espaces, casse, typage, puis une ligne par client.
with source as (
    select * from {{ source('raw', 'clients') }}
),

nettoye as (
    select
        trim(client_id)                              as client_id,
        regexp_replace(trim(nom), '\s+', ' ', 'g')   as nom_client,
        lower(trim(email))                           as email,
        initcap(trim(ville))                         as ville,
        cast(nullif(trim(date_inscription), '') as date) as date_inscription,
        _loaded_at,
        row_number() over (
            partition by trim(client_id)
            order by _loaded_at desc
        ) as rang
    from source
    where client_id is not null
)

select client_id, nom_client, email, ville, date_inscription, _loaded_at
from nettoye
where rang = 1
