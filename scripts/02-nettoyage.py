import pandas as pd
from pathlib import Path

# Chemins du projet
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REFERENTIEL_DIR = BASE_DIR / "data" / "referentiel"
CORRESPONDANCES_PATH = REFERENTIEL_DIR / "taxons_correspondances.csv"

# Création du dossier de sortie
DOSSIER_SORTIE = BASE_DIR / "outputs" / "tables"
DOSSIER_SORTIE.mkdir(parents=True, exist_ok=True)

# Chargement des données
ARBORES_PATH = DATA_DIR / "les-arbres.csv"
ARBOCLIMAT_PATH = DATA_DIR / "arboclimat-choix-des-essences.xlsx"

df_arbres = pd.read_csv(ARBORES_PATH, sep=";", encoding="utf-8-sig")
df_arboclimat = pd.read_excel(ARBOCLIMAT_PATH)
df_correspondances = pd.read_csv(CORRESPONDANCES_PATH,encoding="utf-8-sig")


def normaliser_taxon(taxon):
    """Normalisation d'un nom scientifique par passage en minuscules,
    par suppression des espaces au début et à la fin et la réduction des
    espaces multiples à un seul espace entre les mots."""
    if pd.isna(taxon):
        return ""
    return " ".join(str(taxon).lower().split())


# Normalisation des noms scientifiques dans l'inventaire
df_arbres["taxon_recherche"] = (df_arbres["GENRE"].fillna("") + " "+ df_arbres["ESPECE"].fillna("")
).apply(normaliser_taxon)

# Normalisation des taxons dans le référentiel Arboclimat
df_arboclimat["taxon_recherche"] = (df_arboclimat["Taxon"].apply(normaliser_taxon))

# Création du dictionnaire des taxons du référentiel Arboclimat
referentiel_direct = dict(zip(df_arboclimat["taxon_recherche"],df_arboclimat["Taxon"]))

# Correspondances directes
df_arbres["taxon_arboclimat"] = (df_arbres["taxon_recherche"].map(referentiel_direct))

# Identification des correspondances directes
df_arbres["statut_correspondance"] = ""

df_arbres.loc[df_arbres["taxon_arboclimat"].notna(),"statut_correspondance"] = "directe"

# Normalisation des noms dans la table de correspondance
df_correspondances["taxon_inventaire_normalise"] = (df_correspondances["taxon_inventaire"]
    .apply(normaliser_taxon))

df_correspondances["taxon_arboclimat_normalise"] = (df_correspondances["taxon_arboclimat"]
    .apply(normaliser_taxon))

# Vérification des taxons de destination dans Arboclimat
taxons_valides = set(df_arboclimat["taxon_recherche"])

taxons_cibles_invalides = (~df_correspondances["taxon_arboclimat_normalise"].isin(taxons_valides))

if taxons_cibles_invalides.any():
    raise ValueError("Certains taxons de destination sont absents d'Arboclimat : "
        + str(df_correspondances.loc[taxons_cibles_invalides,"taxon_arboclimat"].tolist()))

# Création du dictionnaire des correspondances contrôlées
referentiel_manuel = dict(zip(df_correspondances["taxon_inventaire_normalise"],
        df_correspondances["taxon_arboclimat_normalise"]))

# Application uniquement aux arbres sans correspondance directe
taxons_sans_correspondance = (df_arbres["taxon_arboclimat"].isna())

df_arbres.loc[taxons_sans_correspondance,"taxon_arboclimat"] = (
    df_arbres.loc[taxons_sans_correspondance,"taxon_recherche"].map(referentiel_manuel))

# Identification des correspondances contrôlées
df_arbres.loc[taxons_sans_correspondance
    & df_arbres["taxon_arboclimat"].notna(),"statut_correspondance"] = "controlee"

# Préparation de la clé de rapprochement avec Arboclimat
df_arbres["taxon_arboclimat_normalise"] = (df_arbres["taxon_arboclimat"].apply(normaliser_taxon))

# Préparation du référentiel Arboclimat pour la jointure
df_arboclimat_enrichissement = df_arboclimat.rename(columns={"taxon_recherche": "taxon_arboclimat_normalise"})

# Enrichissement de l'inventaire avec les données Arboclimat
df_arbres_enrichis = df_arbres.merge(df_arboclimat_enrichissement,
    on="taxon_arboclimat_normalise",how="left",validate="many_to_one")

# Vérification de l'enrichissement
nombre_arbres_enrichis = df_arbres_enrichis["Taxon"].notna().sum()

print("\n--- Enrichissement de l'inventaire ---")
print("Nombre de lignes :", len(df_arbres_enrichis))
print("Arbres associés à Arboclimat :", nombre_arbres_enrichis)
print("Arbres sans données Arboclimat :",df_arbres_enrichis["Taxon"].isna().sum())
print("Nombre de colonnes après enrichissement :",len(df_arbres_enrichis.columns))

# Export de l'inventaire enrichi
CHEMIN_ENRICHI = DOSSIER_SORTIE / "arbres_enrichis.csv"

df_arbres_enrichis.to_csv(CHEMIN_ENRICHI,index=False,
    encoding="utf-8-sig")

print("\nInventaire enrichi exporté :", CHEMIN_ENRICHI)

# Identification des taxons complets
taxon_complet = (df_arbres["GENRE"].notna()
    & df_arbres["ESPECE"].notna())

# Identification de toutes les correspondances
correspondance_finale = (df_arbres["taxon_arboclimat"].notna())

# Calcul du nombre de correspondances par méthode
nombre_directes = (df_arbres["statut_correspondance"] == "directe").sum()

nombre_controlees = (df_arbres["statut_correspondance"] == "controlee").sum()

nombre_final = correspondance_finale.sum()

# Calcul des taux
taux_global = nombre_final / len(df_arbres) * 100

taux_taxons_complets = (nombre_final / taxon_complet.sum()) * 100

# Affichage des résultats
print("\n--- Bilan des correspondances ---")
print("Nombre total d'arbres :", len(df_arbres))
print("Arbres avec genre et espèce renseignés :", taxon_complet.sum())
print("Correspondances directes :", nombre_directes)
print("Correspondances contrôlées :", nombre_controlees)
print("Total des correspondances :", nombre_final)
print("Arbres non résolus :", len(df_arbres) - nombre_final)
print("Taux global :", round(taux_global, 2), "%")
print("Taux parmi les taxons complets :",round(taux_taxons_complets, 2),"%")

# Identification des taxons complets non reconnus
taxons_non_reconnus = df_arbres.loc[taxon_complet & ~correspondance_finale,"taxon_recherche"]

print("\n--- 20 taxons non reconnus les plus fréquents ---")
print(taxons_non_reconnus.value_counts().head(20))

# Comptage des occurrences de chaque taxon non reconnu
table_taxons_non_reconnus = (taxons_non_reconnus.value_counts()
    .rename_axis("taxon_inventaire").reset_index(name="nombre_arbres"))

# Export au format CSV
CHEMIN_SORTIE = DOSSIER_SORTIE / "taxons_non_reconnus.csv"

table_taxons_non_reconnus.to_csv(CHEMIN_SORTIE,index=False,encoding="utf-8-sig")

print("\nFichier des taxons non reconnus exporté :", CHEMIN_SORTIE)
print("Nombre de taxons distincts non reconnus :",len(table_taxons_non_reconnus))