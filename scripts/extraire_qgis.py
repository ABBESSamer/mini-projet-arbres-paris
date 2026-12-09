import pandas as pd
import psycopg
from pathlib import Path
from getpass import getpass

#Paramètres et connexion
racine = Path(__file__).resolve().parent.parent

dossier_sortie = racine / "outputs" / "tables"
dossier_sortie.mkdir(parents=True, exist_ok=True)

fichier_sortie = dossier_sortie / "arbres_qgis.csv"

mot_de_passe = getpass("Mot de passe PostgreSQL : ")

connexion = psycopg.connect(
    host="127.0.0.1",
    port=5432,
    dbname="mini_projet_arbres",
    user="postgres",
    password=mot_de_passe
)

print("Connexion PostgreSQL réussie.")


try:
    # extractoin des arbres et données arboclimat

    print("---Extraction des arbres depuis PostgreSQL...---")

    requete = """
        SELECT
            a.idbase, a.arrondissement, a.type_emplacement, a.domanialite, a.lieu_adresse,
            a.libelle_francais, a.genre, a.espece, a.variete_cultivar, a.circonference_cm,
            a.hauteur_m, a.stade_developpement, a.remarquable, a.geo_point_2d,
            e.taxon AS taxon_arboclimat, e.nom_commun, e.classification, e.resilience,
            a.statut_correspondance, sc.stock_mature_tco2, sc.stock_annuel_tco2_an,
            CASE
                WHEN a.id_essence IS NULL THEN 'Sans correspondance'
                WHEN e.resilience IS NULL THEN 'Score absent'
                WHEN e.resilience >= 4 THEN 'Résilience élevée'
                WHEN e.resilience >= 3 THEN 'Résilience moyenne'
                ELSE 'Résilience faible'
            END AS categorie_resilience
        FROM arbres a
        LEFT JOIN essences e ON e.id_essence = a.id_essence
        LEFT JOIN stockage_carbone sc ON sc.id_essence = a.id_essence
        ORDER BY a.idbase;
    """

    arbres = pd.read_sql_query(requete, connexion)

    print("Nombre d'arbres extraits :", len(arbres))

    # Separation des coordonnees geographiques

    print("---Préparation des coordonnées géographiques...---")

    # Format source : latitude, longitude
    coordonnees = arbres["geo_point_2d"].str.split(",", n=1, expand=True)

    arbres["latitude"] = pd.to_numeric(coordonnees[0].str.strip(),errors="coerce")

    arbres["longitude"] = pd.to_numeric(coordonnees[1].str.strip(),errors="coerce")

    # Contrôle des coordonnées
    coordonnees_valides = (arbres["latitude"].between(-90, 90)
        & arbres["longitude"].between(-180, 180))

    nombre_invalides = (~coordonnees_valides).sum()

    # Conservation des arbres ayant des coordonnées géographiques valides.
    arbres = arbres.loc[coordonnees_valides].copy()

    print("Coordonnées invalides :", nombre_invalides)
    print("Arbres avec coordonnées valides :", len(arbres))

    # Preparation donnees pour qgis
    arbres["x"] = arbres["longitude"]
    arbres["y"] = arbres["latitude"]

    # Calcul des potentiels théoriques par arbre.

    arbres["potentiel_annuel_tco2_an"] = (arbres["stock_annuel_tco2_an"])

    arbres["stock_mature_theorique_tco2"] = (arbres["stock_mature_tco2"])

    # Suppression de la colonne source brute
    arbres = arbres.drop(columns=["geo_point_2d"])

    # Exportation du fichier CSV
    arbres.to_csv(
        fichier_sortie,
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

    print("\n==========================================")
    print("       EXTRACTION QGIS TERMINEE")
    print("==========================================")
    print("Arbres extraits :", len(arbres))
    print("Coordonnées X : longitude")
    print("Coordonnées Y : latitude")
    print("Système de coordonnées : EPSG:4326")
    print("Fichier généré :", fichier_sortie)
    print("==========================================")

except Exception:
    connexion.rollback()
    raise
finally:
    connexion.close()
    print("Connexion PostgreSQL fermée.")