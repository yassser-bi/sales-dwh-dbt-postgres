-- Rapprochement : le chiffre d'affaires total du rapport doit être égal à la
-- somme des montants non annulés de la table de faits.
with rapport as (
    select coalesce(sum(chiffre_affaires), 0) as ca from {{ ref('rpt_ca_journalier_categorie') }}
),

faits as (
    select coalesce(sum(montant), 0) as ca
    from {{ ref('fct_ventes') }}
    where statut <> 'annulee'
)

select rapport.ca as ca_rapport, faits.ca as ca_faits
from rapport cross join faits
where abs(rapport.ca - faits.ca) > 0.01
