-- Calendrier couvrant toute la période des ventes.
with bornes as (
    select min(date_vente) as debut, max(date_vente) as fin
    from {{ ref('stg_ventes') }}
),

jours as (
    select cast(generate_series(debut, fin, interval '1 day') as date) as date_jour
    from bornes
)

select
    date_jour,
    extract(year from date_jour)::int     as annee,
    extract(quarter from date_jour)::int  as trimestre,
    extract(month from date_jour)::int    as mois,
    to_char(date_jour, 'YYYY-MM')         as annee_mois,
    extract(isodow from date_jour)::int   as jour_semaine,
    extract(isodow from date_jour) in (6, 7) as est_weekend
from jours
