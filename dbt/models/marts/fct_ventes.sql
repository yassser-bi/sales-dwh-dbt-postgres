{{
    config(
        materialized='incremental',
        unique_key='vente_id',
        incremental_strategy='delete+insert',
        on_schema_change='fail'
    )
}}

-- Table de faits des ventes, chargée en incrémental :
-- seules les lignes arrivées depuis le dernier run sont traitées, et une vente
-- déjà présente est remplacée par sa nouvelle version (clé vente_id).
select
    vente_id,
    date_vente,
    client_id,
    produit_id,
    quantite,
    prix_unitaire,
    montant,
    statut,
    mis_a_jour_le,
    _source_file,
    _loaded_at
from {{ ref('int_ventes_enrichies') }}

{% if is_incremental() %}
where _loaded_at > (select coalesce(max(_loaded_at), '1900-01-01') from {{ this }})
{% endif %}
