import pandas as pd
from utils import connecter_base, lire_requete, exporter_csv

# Extraction des arbres et des données Arboclimat
requete = """
    SELECT
        v.idbase, v.arrondissement, v.type_emplacement, v.domanialite, v.lieu_adresse,
        v.libelle_francais, v.genre, v.espece, v.variete_cultivar, v.circonference_cm,
        v.hauteur_m, v.stade_developpement, v.remarquable, v.latitude, v.longitude,
        v.taxon AS taxon_arboclimat, v.nom_commun, v.classification, v.resilience,
        v.statut_correspondance, sc.stock_mature_tco2, sc.stock_annuel_tco2_an,
        v.categorie_resilience
    FROM v_arbres_resilience v
    LEFT JOIN stockage_carbone sc ON sc.id_essence = v.id_essence
    ORDER BY v.idbase;
"""

with connecter_base() as connexion:
    print("---Extraction des arbres depuis PostgreSQL...---")
    arbres = lire_requete(connexion, requete)
print("Nombre d'arbres extraits :", len(arbres))

# Contrôle des coordonnées (conversion des NUMERIC PostgreSQL en nombres décimaux)
arbres["latitude"] = pd.to_numeric(arbres["latitude"], errors="coerce")
arbres["longitude"] = pd.to_numeric(arbres["longitude"], errors="coerce")
coordonnees_valides = (arbres["latitude"].between(-90, 90) & arbres["longitude"].between(-180, 180))
print("Coordonnées invalides :", (~coordonnees_valides).sum())

# Conservation des arbres ayant des coordonnées géographiques valides.
arbres = arbres.loc[coordonnees_valides]

# Exportation du fichier CSV
fichier_sortie = exporter_csv(arbres, "arbres_qgis.csv", sep=";")

print("\n==========================================")
print("       EXTRACTION QGIS TERMINEE")
print("==========================================")
print("Arbres extraits :", len(arbres))
print("Coordonnées X : longitude")
print("Coordonnées Y : latitude")
print("Système de coordonnées : EPSG:4326")
print("Fichier généré :", fichier_sortie)
print("==========================================")
print("Connexion PostgreSQL fermée.")
