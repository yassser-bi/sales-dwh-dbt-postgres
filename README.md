# Pipeline ELT et Data Warehouse – dbt + PostgreSQL

Pipeline ELT de bout en bout : des fichiers CSV de ventes sont chargés dans PostgreSQL, puis transformés avec dbt en un **data warehouse en étoile** et en tables de reporting testées.

![CI](https://github.com/yassser-bi/sales-dwh-dbt-postgres/actions/workflows/ci.yml/badge.svg)

## Architecture

```mermaid
flowchart LR
    A[CSV<br/>clients, produits,<br/>ventes par mois] -->|Python<br/>load_raw.py| B[(raw)]
    B -->|dbt| C[staging<br/>nettoyage, typage,<br/>dédoublonnage]
    C --> D[intermediate<br/>ventes enrichies]
    D --> E[marts<br/>schéma en étoile]
    E --> F[rpt_ca_journalier_categorie]
```

| Couche | Schéma PostgreSQL | Contenu |
| --- | --- | --- |
| Brute | `raw` | CSV chargés tels quels + `_source_file`, `_file_hash`, `_loaded_at` ; journal `load_log` |
| Staging | `staging` | `stg_clients`, `stg_produits`, `stg_ventes` : espaces, casse, types, une ligne par clé métier |
| Intermédiaire | `intermediate` | `int_ventes_enrichies` : ventes + catégorie + montant |
| Marts | `marts` | `fct_ventes`, `dim_client`, `dim_produit`, `dim_date`, `rpt_ca_journalier_categorie` |

### Modèle en étoile

```mermaid
erDiagram
    fct_ventes }o--|| dim_client : client_id
    fct_ventes }o--|| dim_produit : produit_id
    fct_ventes }o--|| dim_date : "date_vente = date_jour"
    fct_ventes {
        text vente_id PK
        date date_vente
        int quantite
        numeric montant
        text statut
    }
```

## Points clés

- **Chargement idempotent** : chaque fichier est identifié par son empreinte SHA-256. Un fichier déjà chargé est ignoré, donc relancer l'ingestion ne crée pas de doublons.
- **Pas de double comptage** : `stg_ventes` garde une seule ligne par `vente_id` (la plus récente). Une vente renvoyée dans un fichier suivant avec un nouveau statut remplace l'ancienne.
- **Chargement incrémental** : `fct_ventes` ne traite que les lignes arrivées depuis le dernier run (`delete+insert` sur `vente_id`).
- **Données imparfaites gérées** : doublons, espaces, casse incohérente, quantités manquantes.
- **Tests** : 36 tests dbt (unique, not_null, relationships, accepted_values) dont deux tests de rapprochement :
  - le nombre de ventes de la table de faits correspond aux fichiers sources ;
  - le chiffre d'affaires du rapport correspond à la table de faits.
- **SQL** : CTE, jointures, agrégations, `row_number()` pour le dédoublonnage, somme cumulée par fenêtre.
- **CI GitHub Actions** : PostgreSQL en service, chargement, `dbt build`, rechargement pour vérifier l'idempotence, puis `pytest`.

## Lancer le projet

Prérequis : Docker, Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

make up      # PostgreSQL dans Docker
make load    # CSV -> schéma raw
make build   # modèles + tests dbt
make test    # tests Python
make docs    # documentation dbt et lignage sur http://localhost:8080
```

Sans `make` :

```bash
docker compose up -d --wait
python ingestion/load_raw.py
dbt build --project-dir dbt --profiles-dir dbt
pytest -q
```

Les CSV de `data/raw` sont générés par `python scripts/generate_data.py` (données fictives, graine fixe).

## Exemple de requête

```sql
select categorie, sum(chiffre_affaires) as ca
from marts.rpt_ca_journalier_categorie
group by categorie
order by ca desc;
```

## Structure

```
├── data/raw/                 CSV sources (fictifs)
├── ingestion/
│   ├── ddl.sql               schéma raw et journal de chargement
│   └── load_raw.py           chargement idempotent
├── dbt/
│   ├── models/staging/       nettoyage et dédoublonnage
│   ├── models/intermediate/  enrichissement
│   ├── models/marts/         faits, dimensions, reporting
│   └── tests/                tests de rapprochement
├── scripts/generate_data.py  génération des données de démo
├── tests/                    tests pytest
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Stack

Python · SQL · dbt · PostgreSQL · Docker · GitHub Actions · Pytest
