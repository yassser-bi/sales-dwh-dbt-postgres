-- Typage des ventes et dédoublonnage sur la clé métier vente_id :
-- on garde la version la plus récente (mis_a_jour_le, puis heure de chargement).
with source as (
    select * from {{ source('raw', 'ventes') }}
),

type as (
    select
        trim(vente_id)                           as vente_id,
        cast(date_vente as date)                 as date_vente,
        trim(client_id)                          as client_id,
        trim(produit_id)                         as produit_id,
        cast(nullif(trim(quantite), '') as integer) as quantite,
        lower(trim(statut))                      as statut,
        cast(mis_a_jour_le as timestamp)         as mis_a_jour_le,
        _source_file,
        _loaded_at
    from source
    where vente_id is not null
),

dedoublonne as (
    select
        *,
        row_number() over (
            partition by vente_id
            order by mis_a_jour_le desc, _loaded_at desc
        ) as rang
    from type
)

select
    vente_id, date_vente, client_id, produit_id, quantite, statut,
    mis_a_jour_le, _source_file, _loaded_at
from dedoublonne
where rang = 1
  and quantite is not null
  and quantite > 0
