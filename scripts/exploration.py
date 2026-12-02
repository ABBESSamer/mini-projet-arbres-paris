import pandas as pd
from pathlib import Path

# Chemins du projet
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"

# Fichiers sources
ARBORES_PATH = DATA_DIR / "les-arbres.csv"
BDD_ESSENCES_PATH = DATA_DIR / "bdd choix des essences.csv"
ARBOCLIMAT_PATH = DATA_DIR / "arboclimat-choix-des-essences.xlsx"

# Chargement des données
df_arbres = pd.read_csv(ARBORES_PATH, sep=";", encoding="utf-8-sig")
df_bdd_essences = pd.read_csv(BDD_ESSENCES_PATH, sep=",", encoding="utf-8-sig")
df_arboclimat = pd.read_excel(ARBOCLIMAT_PATH)

# Fonction d'exploration générale
def examiner_donnees(df, nom):
    print(f"\n--- {nom} ---")
    print("Dimensions :", df.shape)
    print("Valeurs manquantes :", df.isnull().sum().sum())
    print("Lignes dupliquees :", df.duplicated().sum())
    df.info()

# Exploration des sources
examiner_donnees(df_arbres, "Inventaire des arbres")
examiner_donnees(df_bdd_essences, "BDD des essences")
examiner_donnees(df_arboclimat, "Arboclimat")

# Contrôle des identifiants
print("\n--- Vérification des identifiants ---")
print("IDBASE dupliqués :", df_arbres["IDBASE"].duplicated().sum())
print("Taxons dupliqués :", df_arboclimat["Taxon"].duplicated().sum())

# Comparaison des référentiels
print("\n--- Comparaison des référentiels ---")
print("Référentiels identiques :", df_bdd_essences.equals(df_arboclimat))

# Harmonisation des noms scientifiques
df_arbres["taxon_recherche"] = (
    df_arbres["GENRE"].fillna("").str.lower().str.strip()
    + " "
    + df_arbres["ESPECE"].fillna("").str.lower().str.strip()
).str.replace(r"\s+", " ", regex=True).str.strip()

df_arboclimat["taxon_recherche"] = (
    df_arboclimat["Taxon"].str.lower()
    .str.replace(r"\s+", " ", regex=True)
    .str.strip()
)

# Recherche des correspondances exactes
taxons_references = set(df_arboclimat["taxon_recherche"])

taxon_complet = (
    df_arbres["GENRE"].notna()
    & df_arbres["ESPECE"].notna()
)

correspondance = (
    taxon_complet
    & df_arbres["taxon_recherche"].isin(taxons_references)
)

nombre_correspondances = correspondance.sum()
taux_global = correspondance.mean() * 100
taux_taxons_complets = (
    nombre_correspondances / taxon_complet.sum() * 100
)

print("\n--- Correspondance des essences ---")
print("Arbres correspondants :", nombre_correspondances)
print("Taux sur tous les arbres :", round(taux_global, 2), "%")
print("Taux parmi les taxons complets :", round(taux_taxons_complets, 2), "%")

# Identification des taxons non reconnus
taxons_non_reconnus = df_arbres.loc[
    taxon_complet & ~correspondance, "taxon_recherche"
]

print("\n--- 20 principaux taxons non reconnus ---")
print(taxons_non_reconnus.value_counts().head(20))