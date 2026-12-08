DBT = dbt --project-dir dbt --profiles-dir dbt

.PHONY: up down data load build docs test all

up:        ## Démarre PostgreSQL
	docker compose up -d --wait

down:      ## Arrête PostgreSQL et supprime les données
	docker compose down -v

data:      ## Régénère les CSV de démonstration
	python scripts/generate_data.py

load:      ## Charge les CSV dans le schéma raw
	python ingestion/load_raw.py

build:     ## Exécute les modèles et les tests dbt
	$(DBT) build

docs:      ## Génère et sert la documentation dbt (lignage)
	$(DBT) docs generate && $(DBT) docs serve

test:      ## Tests Python
	pytest -q

all: up load build test
