-- Nettoyage du catalogue : catégories harmonisées, prix typés.
with source as (
    select * from {{ source('raw', 'produits') }}
),

nettoye as (
    select
        trim(produit_id)                          as produit_id,
        trim(nom_produit)                         as nom_produit,
        initcap(lower(trim(categorie)))           as categorie,
        cast(prix_unitaire as numeric(12, 2))     as prix_unitaire,
        _loaded_at,
        row_number() over (
            partition by trim(produit_id)
            order by _loaded_at desc
        ) as rang
    from source
    where produit_id is not null
)

select produit_id, nom_produit, categorie, prix_unitaire, _loaded_at
from nettoye
where rang = 1
