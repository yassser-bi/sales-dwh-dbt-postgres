-- Chiffre d'affaires par jour et par catégorie (ventes non annulées),
-- avec le cumul depuis le début de la période.
with jour_categorie as (
    select
        f.date_vente,
        p.categorie,
        count(*)        as nb_ventes,
        sum(f.quantite) as quantite,
        sum(f.montant)  as chiffre_affaires
    from {{ ref('fct_ventes') }} as f
    inner join {{ ref('dim_produit') }} as p
        on f.produit_id = p.produit_id
    where f.statut <> 'annulee'
    group by f.date_vente, p.categorie
)

select
    date_vente,
    categorie,
    nb_ventes,
    quantite,
    chiffre_affaires,
    sum(chiffre_affaires) over (
        partition by categorie
        order by date_vente
        rows between unbounded preceding and current row
    ) as ca_cumule
from jour_categorie
