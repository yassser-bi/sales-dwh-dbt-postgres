-- Schéma brut : les colonnes métier restent en texte, le typage se fait dans dbt.
create schema if not exists raw;

create table if not exists raw.load_log (
    file_name   text        not null,
    file_hash   text        primary key,
    table_name  text        not null,
    row_count   integer     not null,
    loaded_at   timestamptz not null default now()
);

create table if not exists raw.clients (
    client_id        text,
    nom              text,
    email            text,
    ville            text,
    date_inscription text,
    _source_file     text        not null,
    _file_hash       text        not null,
    _loaded_at       timestamptz not null
);

create table if not exists raw.produits (
    produit_id    text,
    nom_produit   text,
    categorie     text,
    prix_unitaire text,
    _source_file  text        not null,
    _file_hash    text        not null,
    _loaded_at    timestamptz not null
);

create table if not exists raw.ventes (
    vente_id      text,
    date_vente    text,
    client_id     text,
    produit_id    text,
    quantite      text,
    statut        text,
    mis_a_jour_le text,
    _source_file  text        not null,
    _file_hash    text        not null,
    _loaded_at    timestamptz not null
);
