"""Génère des fichiers CSV de démonstration (clients, produits, ventes).

Les données sont volontairement imparfaites pour montrer le nettoyage :
espaces en trop, casse incohérente, doublons, valeurs manquantes et
ventes renvoyées dans un fichier suivant avec un statut mis à jour.

Usage : python scripts/generate_data.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
SEED = 42

VILLES = ["Rabat", "casablanca", "TANGER", " Marrakech", "Fès", "Agadir", "Oujda"]
PRENOMS = ["Yasmine", "Omar", "Salma", "Youssef", "Imane", "Karim", "Nora", "Hamza", "Lina", "Adam"]
NOMS = ["Alaoui", "Benali", "Chraibi", "El Idrissi", "Fassi", "Haddad", "Naciri", "Tazi"]
CATALOGUE = {
    "Électronique": [("Casque audio", 349.0), ("Clavier", 199.0), ("Souris", 89.0), ("Écran 24 pouces", 1290.0)],
    "Maison": [("Lampe de bureau", 159.0), ("Bouilloire", 229.0), ("Coussin", 79.0)],
    "Sport": [("Tapis de yoga", 149.0), ("Gourde", 59.0), ("Haltères 5 kg", 189.0)],
    "Livres": [("Roman", 95.0), ("Guide Python", 320.0), ("BD", 110.0)],
}
STATUTS = ["livree", "livree", "livree", "en_cours", "annulee"]


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    rng = random.Random(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Clients
    clients = []
    for i in range(1, 61):
        prenom, nom = rng.choice(PRENOMS), rng.choice(NOMS)
        email = f"{prenom}.{nom}{i}@exemple.ma".replace(" ", "").lower()
        if i % 7 == 0:
            email = email.upper()  # casse incohérente
        ville = rng.choice(VILLES)
        inscription = date(2025, 1, 1) + timedelta(days=rng.randint(0, 360))
        clients.append([f"C{i:04d}", f"  {prenom} {nom} ", email, ville, inscription.isoformat()])
    clients.append(clients[3][:])  # doublon exact
    write_csv(RAW_DIR / "clients.csv", ["client_id", "nom", "email", "ville", "date_inscription"], clients)

    # Produits
    produits, prix_par_id = [], {}
    n = 1
    for categorie, items in CATALOGUE.items():
        for nom_produit, prix in items:
            pid = f"P{n:03d}"
            cat = categorie.upper() if n % 4 == 0 else categorie
            produits.append([pid, nom_produit, cat, f"{prix:.2f}"])
            prix_par_id[pid] = prix
            n += 1
    write_csv(RAW_DIR / "produits.csv", ["produit_id", "nom_produit", "categorie", "prix_unitaire"], produits)

    # Ventes : un fichier par mois
    header = ["vente_id", "date_vente", "client_id", "produit_id", "quantite", "statut", "mis_a_jour_le"]
    vente_num = 1
    en_cours_janvier = []
    for mois in (1, 2, 3):
        rows = []
        debut = date(2026, mois, 1)
        fin = date(2026, mois + 1, 1) if mois < 12 else date(2027, 1, 1)
        nb_jours = (fin - debut).days
        for _ in range(rng.randint(140, 180)):
            d = debut + timedelta(days=rng.randrange(nb_jours))
            statut = rng.choice(STATUTS)
            maj = datetime.combine(d, datetime.min.time()) + timedelta(hours=rng.randint(8, 20))
            row = [
                f"V{vente_num:06d}",
                d.isoformat(),
                f"C{rng.randint(1, 60):04d}",
                rng.choice(list(prix_par_id)),
                str(rng.randint(1, 4)),
                statut,
                maj.isoformat(sep=" "),
            ]
            if mois == 1 and statut == "en_cours":
                en_cours_janvier.append(row)
            rows.append(row)
            vente_num += 1

        # Défauts volontaires
        rows.append(rows[0][:])                      # doublon dans le même fichier
        rows[5][4] = ""                              # quantité manquante -> écartée
        if mois == 2:
            # Ventes de janvier renvoyées avec un statut final : une seule ligne doit rester
            for r in en_cours_janvier[:5]:
                maj = datetime.fromisoformat(r[6]) + timedelta(days=3)
                rows.append(r[:5] + ["livree", maj.isoformat(sep=" ")])
        write_csv(RAW_DIR / f"ventes_2026-{mois:02d}.csv", header, rows)

    print(f"Fichiers écrits dans {RAW_DIR}")


if __name__ == "__main__":
    main()
