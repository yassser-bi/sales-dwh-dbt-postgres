-- Ventes enrichies du produit et du montant calculé.
select
    v.vente_id,
    v.date_vente,
    v.client_id,
    v.produit_id,
    p.categorie,
    v.quantite,
    p.prix_unitaire,
    v.quantite * p.prix_unitaire as montant,
    v.statut,
    v.mis_a_jour_le,
    v._source_file,
    v._loaded_at
from {{ ref('stg_ventes') }} as v
inner join {{ ref('stg_produits') }} as p
    on v.produit_id = p.produit_id
