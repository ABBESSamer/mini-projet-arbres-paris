import pandas as pd
from utils import (FICHIER_CARBONE, lire_arbres, lire_arboclimat, lire_correspondances,
    normaliser_taxon, rapprocher_taxons, connecter_base, inserer_par_lots)

# Correspondance entre les colonnes des fichiers et celles des tables SQL
COLONNES_ESSENCES = {
    "Taxon": "taxon",
    "Nom commun": "nom_commun",
    "Classification": "classification",
    "Hauteur": "hauteur",
    "Stockage de carbone": "stockage_carbone",
    "Résilience de l'essence": "resilience",
    "Impact sur les ICU": "impact_icu",
    "Impact sur la biodiversité": "impact_biodiversite",
    "Impact sur la qualité de l'air": "impact_qualite_air",
    "Potentiel allergisant": "potentiel_allergisant",
    "Valeur Moyenne": "valeur_moyenne",
    "Nbre de valeurs": "nombre_valeurs"
}

COLONNES_ARBRES = {
    "IDBASE": "idbase",
    "TYPE EMPLACEMENT": "type_emplacement",
    "DOMANIALITE": "domanialite",
    "ARRONDISSEMENT": "arrondissement",
    "COMPLEMENT ADRESSE": "complement_adresse",
    "LIEU / ADRESSE": "lieu_adresse",
    "IDEMPLACEMENT": "idemplacement",
    "LIBELLE FRANCAIS": "libelle_francais",
    "GENRE": "genre",
    "ESPECE": "espece",
    "VARIETE OUCULTIVAR": "variete_cultivar",
    "CIRCONFERENCE (cm)": "circonference_cm",
    "HAUTEUR (m)": "hauteur_m",
    "STADE DE DEVELOPPEMENT": "stade_developpement",
    "REMARQUABLE": "remarquable",
    "latitude": "latitude",
    "longitude": "longitude",
    "id_essence": "id_essence",
    "statut_correspondance": "statut_correspondance"
}

COLONNES_CARBONE = {
    "id_essence": "id_essence",
    "Dimension > 20 M": "dimension_plus_20_m",
    "Dimension 15-20 M": "dimension_15_20_m",
    "Dimension 11-15 M": "dimension_11_15_m",
    "Dimension < 10 M": "dimension_moins_10_m",
    "Croissance rapide": "croissance_rapide",
    "Croissance lente": "croissance_lente",
    "Longévité importante": "longevite_importante",
    "Longévité faible": "longevite_faible",
    "Longévité age moyen coupe": "longevite_age_moyen_coupe",
    "Longévité valeur moyenne": "longevite_valeur_moyenne",
    "Coefficient nbre d'arbres": "coefficient_nombre_arbres",
    "Diamètre en m": "diametre_m",
    "Surface max en m²": "surface_max_m2",
    "Equations allométriques - A": "allometrie_a",
    "Equations allométriques - B": "allometrie_b",
    "Equations allométriques - C": "allometrie_c",
    "Equations allométriques - dbh max": "dbh_max",
    "Equations allométriques - ht max": "hauteur_max",
    "Equations allométriques - Volume max (en m3)": "volume_max_m3",
    "Equations allométriques - Volume Accroissement annuel (en m3)": "volume_accroissement_annuel_m3",
    "Densité": "densite",
    "Ratio Matière Sèche": "ratio_matiere_seche",
    "Taux de carbone": "taux_carbone",
    "Coefficient courbe stade jeune": "coefficient_courbe_jeune",
    "Coefficient courbe stade adulte": "coefficient_courbe_adulte",
    "Stock de C \nau stade jeune\nt équ.CO2": "stock_jeune_tco2",
    "Stock de C\n au stade adulte\nt équ.CO2": "stock_adulte_tco2",
    "Stock de C\n au stade mature\nen t équ.CO2": "stock_mature_tco2",
    "Classe carbone": "classe_carbone",
    "Courbe": "courbe",
    "Stock annuel": "stock_annuel_tco2_an"
}

# Lecture des fichiers
print("\nLecture des fichiers...")
arbres = lire_arbres()
essences = lire_arboclimat()
correspondances = lire_correspondances()
# Le fichier ADEME utilise la virgule comme séparateur décimal
carbone = pd.read_csv(FICHIER_CARBONE, sep=";", encoding="cp1252", decimal=",")

print(f"Arbres : {len(arbres)}")
print(f"Essences : {len(essences)}")
print(f"Correspondances : {len(correspondances)}")
print(f"Stockage carbone : {len(carbone)}")

if carbone["Taxon"].duplicated().any():
    raise ValueError("Des taxons sont dupliqués dans le fichier de stockage carbone.")

# Suppression des espaces parasites dans les colonnes texte du fichier carbone
for colonne in ["Croissance rapide", "Croissance lente", "Longévité importante", "Longévité faible", "Courbe"]:
    carbone[colonne] = carbone[colonne].str.strip()

# Préparation des essences
essences = essences.drop_duplicates(subset=["Taxon"])
essences_sql = essences[list(COLONNES_ESSENCES)].rename(columns=COLONNES_ESSENCES)

for colonne in ["stockage_carbone", "resilience", "impact_icu", "impact_biodiversite",
        "impact_qualite_air", "potentiel_allergisant", "valeur_moyenne", "nombre_valeurs"]:
    essences_sql[colonne] = pd.to_numeric(essences_sql[colonne], errors="coerce")
for colonne in ["stockage_carbone", "potentiel_allergisant", "nombre_valeurs"]:
    essences_sql[colonne] = essences_sql[colonne].astype("Int64")

# Préparation des arbres : rapprochement avec Arboclimat
arbres = rapprocher_taxons(arbres, essences, correspondances)

# Séparation des coordonnées géographiques (format source : "latitude, longitude")
coordonnees = arbres["geo_point_2d"].str.split(",", n=1, expand=True)
arbres["latitude"] = pd.to_numeric(coordonnees[0].str.strip(), errors="coerce")
arbres["longitude"] = pd.to_numeric(coordonnees[1].str.strip(), errors="coerce")

for colonne in ["CIRCONFERENCE (cm)", "HAUTEUR (m)"]:
    arbres[colonne] = pd.to_numeric(arbres[colonne], errors="coerce")
arbres["IDBASE"] = pd.to_numeric(arbres["IDBASE"], errors="raise")

# La connexion se ferme automatiquement à la fin du bloc "with".
# En cas d'erreur, toute la transaction est annulée (rollback).
with connecter_base() as connexion:
    with connexion.cursor() as curseur:

        # La base est remise à zéro avant chaque import.
        curseur.execute("""
            TRUNCATE TABLE arbres, correspondances_taxons, stockage_carbone, essences
            RESTART IDENTITY CASCADE;
        """)

        # Import des essences
        inserer_par_lots(curseur, "essences", essences_sql)

        # Récupération des identifiants générés par PostgreSQL.
        curseur.execute("SELECT id_essence, taxon FROM essences;")
        referentiel = {normaliser_taxon(taxon): id_essence for id_essence, taxon in curseur.fetchall()}

        # Import des correspondances taxonomiques
        correspondances["id_essence"] = correspondances["taxon_arboclimat"].apply(normaliser_taxon).map(referentiel)
        inserer_par_lots(curseur, "correspondances_taxons", correspondances[
            ["taxon_inventaire", "taxon_arboclimat", "statut", "justification", "id_essence"]])

        # Import des arbres
        arbres["id_essence"] = arbres["taxon_arboclimat_normalise"].map(referentiel).astype("Int64")
        arbres_sql = arbres[list(COLONNES_ARBRES)].rename(columns=COLONNES_ARBRES)
        inserer_par_lots(curseur, "arbres", arbres_sql)

        # Import du stockage carbone
        carbone["id_essence"] = carbone["Taxon"].apply(normaliser_taxon).map(referentiel)
        if carbone["id_essence"].isna().any():
            taxons_absents = carbone.loc[carbone["id_essence"].isna(), "Taxon"].tolist()
            raise ValueError(f"Taxons absents du référentiel : {taxons_absents}")
        carbone["id_essence"] = carbone["id_essence"].astype(int)
        inserer_par_lots(curseur, "stockage_carbone", carbone[list(COLONNES_CARBONE)].rename(columns=COLONNES_CARBONE))

        # Bilan final de l'importation
        bilan = {}
        for nom, requete in {
            "Essences": "SELECT COUNT(*) FROM essences;",
            "Correspondances": "SELECT COUNT(*) FROM correspondances_taxons;",
            "Arbres importés": "SELECT COUNT(*) FROM arbres;",
            "Arbres associés à Arboclimat": "SELECT COUNT(*) FROM arbres WHERE id_essence IS NOT NULL;",
            "Stockage carbone": "SELECT COUNT(*) FROM stockage_carbone;"
        }.items():
            curseur.execute(requete)
            bilan[nom] = curseur.fetchone()[0]

        if bilan["Stockage carbone"] != len(carbone):
            raise ValueError("L'importation du stockage carbone n'a pas été effectuée correctement.")

print("\n========== BILAN DE L'IMPORTATION ==========")
for nom, nombre in bilan.items():
    print(f"{nom} : {nombre}")
print(f"Arbres sans correspondance : {bilan['Arbres importés'] - bilan['Arbres associés à Arboclimat']}")
print("============================================")
print("\nConnexion PostgreSQL fermée.")
