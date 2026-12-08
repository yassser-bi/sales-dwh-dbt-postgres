-- Rapprochement : la table de faits doit contenir exactement une ligne par
-- vente valide présente dans les fichiers sources (dédoublonnée, avec quantité).
-- Le test échoue s'il renvoie une ligne.
with source as (
    select count(distinct trim(vente_id)) as nb
    from {{ source('raw', 'ventes') }}
    where vente_id is not null
      and trim(vente_id) not in (
          -- ventes dont la dernière version n'a pas de quantité
          select vente_id from (
              select
                  trim(vente_id) as vente_id,
                  quantite,
                  row_number() over (
                      partition by trim(vente_id)
                      order by cast(mis_a_jour_le as timestamp) desc, _loaded_at desc
                  ) as rang
              from {{ source('raw', 'ventes') }}
          ) d
          where rang = 1 and (quantite is null or cast(quantite as integer) <= 0)
      )
),

faits as (
    select count(*) as nb from {{ ref('fct_ventes') }}
)

select source.nb as nb_source, faits.nb as nb_faits
from source cross join faits
where source.nb <> faits.nb
