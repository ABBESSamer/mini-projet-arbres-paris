import pandas as pd
from utils import (FICHIER_BDD_ESSENCES, lire_arbres, lire_arboclimat, lire_correspondances,
    normaliser_taxon, rapprocher_taxons, exporter_csv)

# Chargement des données
df_arbres = lire_arbres()
df_bdd_essences = pd.read_csv(FICHIER_BDD_ESSENCES, sep=",", encoding="utf-8-sig")
df_arboclimat = lire_arboclimat()
df_correspondances = lire_correspondances()

# Fonction d'exploration générale
def examiner_donnees(df, nom):
    print(f"\n--- {nom} ---")
    print("Dimensions :", df.shape)
    print("Valeurs manquantes :", df.isnull().sum().sum())
    print("Lignes dupliquées :", df.duplicated().sum())
    df.info()

# Exploration des sources
examiner_donnees(df_arbres, "Inventaire des arbres")
examiner_donnees(df_bdd_essences, "BDD des essences")
examiner_donnees(df_arboclimat, "Arboclimat")

# Contrôle des identifiants
print("\n--- Vérification des identifiants ---")
print("IDBASE dupliqués :", df_arbres["IDBASE"].duplicated().sum())
print("Taxons dupliqués :", df_arboclimat["Taxon"].duplicated().sum())

# Comparaison des référentiels (même liste de taxons dans le CSV et dans l'Excel)
print("\n--- Comparaison des référentiels ---")
print("Mêmes taxons dans les deux référentiels :", set(df_bdd_essences["Taxon"]) == set(df_arboclimat["Taxon"]))

# Rapprochement direct puis contrôlé avec Arboclimat
df_arbres = rapprocher_taxons(df_arbres, df_arboclimat, df_correspondances)

# Enrichissement de l'inventaire avec les données Arboclimat
df_arboclimat["taxon_arboclimat_normalise"] = df_arboclimat["Taxon"].apply(normaliser_taxon)
df_arbres_enrichis = df_arbres.merge(df_arboclimat, on="taxon_arboclimat_normalise", how="left", validate="many_to_one")

print("\n--- Enrichissement de l'inventaire ---")
print("Nombre de lignes :", len(df_arbres_enrichis))
print("Arbres associés à Arboclimat :", df_arbres_enrichis["Taxon"].notna().sum())
print("Arbres sans données Arboclimat :", df_arbres_enrichis["Taxon"].isna().sum())
print("Nombre de colonnes après enrichissement :", len(df_arbres_enrichis.columns))

# Export de l'inventaire enrichi
exporter_csv(df_arbres_enrichis, "arbres_enrichis.csv")

# Calcul du nombre de correspondances par méthode
taxon_complet = df_arbres["GENRE"].notna() & df_arbres["ESPECE"].notna()
correspondance_finale = df_arbres["taxon_arboclimat_normalise"].notna()
nombre_final = correspondance_finale.sum()

# Affichage des résultats
print("\n--- Bilan des correspondances ---")
print("Nombre total d'arbres :", len(df_arbres))
print("Arbres avec genre et espèce renseignés :", taxon_complet.sum())
print("Correspondances directes :", (df_arbres["statut_correspondance"] == "directe").sum())
print("Correspondances contrôlées :", (df_arbres["statut_correspondance"] == "controlee").sum())
print("Total des correspondances :", nombre_final)
print("Arbres non résolus :", len(df_arbres) - nombre_final)
print("Taux global :", round(nombre_final / len(df_arbres) * 100, 2), "%")
print("Taux parmi les taxons complets :", round(nombre_final / taxon_complet.sum() * 100, 2), "%")

# Identification des taxons complets non reconnus
taxons_non_reconnus = df_arbres.loc[taxon_complet & ~correspondance_finale, "taxon_recherche"]

print("\n--- 20 taxons non reconnus les plus fréquents ---")
print(taxons_non_reconnus.value_counts().head(20))

# Comptage des occurrences de chaque taxon non reconnu et export
table_taxons_non_reconnus = taxons_non_reconnus.value_counts().rename_axis("taxon_inventaire").reset_index(name="nombre_arbres")
exporter_csv(table_taxons_non_reconnus, "taxons_non_reconnus.csv")
print("Nombre de taxons distincts non reconnus :", len(table_taxons_non_reconnus))
