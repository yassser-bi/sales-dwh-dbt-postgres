"""Tests de l'ingestion.

Les tests unitaires tournent sans base. Le test d'intégration ne tourne que si
une base PostgreSQL est joignable (variables POSTGRES_*), comme en CI.
"""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import load_raw  # noqa: E402


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("clients.csv", "clients"),
        ("produits.csv", "produits"),
        ("ventes_2026-01.csv", "ventes"),
        ("VENTES_2026-02.csv", "ventes"),
        ("ventesx.csv", None),
        ("inconnu.csv", None),
    ],
)
def test_table_for(name, expected):
    assert load_raw.table_for(Path(name)) == expected


def test_file_sha256_change_avec_le_contenu(tmp_path):
    a = tmp_path / "a.csv"
    a.write_text("x\n1\n")
    h1 = load_raw.file_sha256(a)
    assert h1 == load_raw.file_sha256(a)
    a.write_text("x\n2\n")
    assert load_raw.file_sha256(a) != h1


def test_read_rows_valeurs_vides_en_null(tmp_path):
    p = tmp_path / "produits.csv"
    p.write_text("produit_id,nom_produit,categorie,prix_unitaire\nP1,Stylo,,2.50\n")
    rows = load_raw.read_rows(p, load_raw.TABLES["produits"])
    assert rows == [["P1", "Stylo", None, "2.50"]]


def test_read_rows_colonne_manquante(tmp_path):
    p = tmp_path / "produits.csv"
    p.write_text("produit_id,nom_produit\nP1,Stylo\n")
    with pytest.raises(ValueError, match="colonnes manquantes"):
        load_raw.read_rows(p, load_raw.TABLES["produits"])


def _db_disponible() -> bool:
    if not os.getenv("POSTGRES_HOST"):
        return False
    try:
        load_raw.connect().close()
        return True
    except Exception:
        return False


@pytest.mark.skipif(not _db_disponible(), reason="PostgreSQL non disponible")
def test_rechargement_idempotent(tmp_path):
    """Recharger le même fichier ne doit rien insérer une deuxième fois."""
    csv_path = tmp_path / "produits_test_idempotence.csv"
    unique = uuid.uuid4().hex[:8]  # contenu unique -> empreinte jamais vue
    csv_path.write_text(f"produit_id,nom_produit,categorie,prix_unitaire\nPTEST-{unique},Test,Maison,1.00\n")
    conn = load_raw.connect()
    try:
        premier = load_raw.load_directory(conn, tmp_path)
        second = load_raw.load_directory(conn, tmp_path)
        assert premier == {csv_path.name: 1}
        assert second == {}
    finally:
        with conn.cursor() as cur:
            cur.execute("delete from raw.produits where _source_file = %s", (csv_path.name,))
            cur.execute("delete from raw.load_log where file_name = %s", (csv_path.name,))
        conn.commit()
        conn.close()
