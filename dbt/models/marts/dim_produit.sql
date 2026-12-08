select
    produit_id,
    nom_produit,
    categorie,
    prix_unitaire
from {{ ref('stg_produits') }}
