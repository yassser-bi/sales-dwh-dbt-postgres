"""Charge les fichiers CSV de data/raw dans le schéma `raw` de PostgreSQL.

- Chaque ligne est marquée avec le fichier source, son empreinte SHA-256 et
  l'heure de chargement.
- Un fichier déjà chargé (même empreinte) est ignoré : relancer le script ne
  crée pas de doublons.

Usage : python ingestion/load_raw.py [--data-dir data/raw]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

ROOT = Path(__file__).resolve().parents[1]
DDL_PATH = Path(__file__).with_name("ddl.sql")

# Préfixe du fichier -> table cible et colonnes attendues
TABLES: dict[str, list[str]] = {
    "clients": ["client_id", "nom", "email", "ville", "date_inscription"],
    "produits": ["produit_id", "nom_produit", "categorie", "prix_unitaire"],
    "ventes": ["vente_id", "date_vente", "client_id", "produit_id", "quantite", "statut", "mis_a_jour_le"],
}

log = logging.getLogger("load_raw")


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def table_for(path: Path) -> str | None:
    """Retourne la table cible d'après le préfixe du nom de fichier."""
    stem = path.stem.lower()
    for table in TABLES:
        if stem == table or stem.startswith(f"{table}_"):
            return table
    return None


def read_rows(path: Path, expected: list[str]) -> list[list[str | None]]:
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = set(expected) - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path.name} : colonnes manquantes {sorted(missing)}")
        return [[(row[c] if row[c] != "" else None) for c in expected] for row in reader]


def connect():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        user=os.getenv("POSTGRES_USER", "dwh"),
        password=os.getenv("POSTGRES_PASSWORD", "dwh"),
        dbname=os.getenv("POSTGRES_DB", "dwh"),
    )


def load_directory(conn, data_dir: Path) -> dict[str, int]:
    """Charge tous les CSV du dossier. Retourne {fichier: lignes chargées}."""
    loaded: dict[str, int] = {}
    with conn.cursor() as cur:
        cur.execute(DDL_PATH.read_text(encoding="utf-8"))
        conn.commit()

        for path in sorted(data_dir.glob("*.csv")):
            table = table_for(path)
            if table is None:
                log.warning("Ignoré (préfixe inconnu) : %s", path.name)
                continue

            digest = file_sha256(path)
            cur.execute("select 1 from raw.load_log where file_hash = %s", (digest,))
            if cur.fetchone():
                log.info("Déjà chargé, ignoré : %s", path.name)
                continue

            columns = TABLES[table]
            rows = read_rows(path, columns)
            loaded_at = datetime.now(timezone.utc)
            values = [r + [path.name, digest, loaded_at] for r in rows]
            cols_sql = ", ".join(columns + ["_source_file", "_file_hash", "_loaded_at"])
            execute_values(cur, f"insert into raw.{table} ({cols_sql}) values %s", values)
            cur.execute(
                "insert into raw.load_log (file_name, file_hash, table_name, row_count) values (%s, %s, %s, %s)",
                (path.name, digest, table, len(rows)),
            )
            conn.commit()  # un fichier = une transaction
            loaded[path.name] = len(rows)
            log.info("%s -> raw.%s (%d lignes)", path.name, table, len(rows))
    return loaded


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "raw")
    args = parser.parse_args()

    with connect() as conn:
        loaded = load_directory(conn, args.data_dir)
    log.info("Terminé : %d fichier(s) chargé(s)", len(loaded))


if __name__ == "__main__":
    main()
