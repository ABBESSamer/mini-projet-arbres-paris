import pandas as pd
import psycopg
from pathlib import Path
from getpass import getpass

# Chemins du projet
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_RAW = RACINE / "data" / "raw"
DOSSIER_REFERENTIEL = RACINE / "data" / "referentiel"
DOSSIER_SORTIE = RACINE / "outputs" / "tables"

# Fichiers sources
FICHIER_ARBRES = DOSSIER_RAW / "les-arbres.csv"
FICHIER_BDD_ESSENCES = DOSSIER_RAW / "bdd-choix-des-essences.csv"
FICHIER_ARBOCLIMAT = DOSSIER_RAW / "arboclimat-choix-des-essences.xlsx"
FICHIER_CARBONE = DOSSIER_RAW / "arboclimat-stockage-carbone.csv"
FICHIER_CORRESPONDANCES = DOSSIER_REFERENTIEL / "taxons_correspondances.csv"


# Lecture des fichiers sources
def lire_arbres():
    return pd.read_csv(FICHIER_ARBRES, sep=";", encoding="utf-8-sig")


def lire_arboclimat():
    arboclimat = pd.read_excel(FICHIER_ARBOCLIMAT)
    # Suppression des espaces parasites dans les noms de colonnes ("Hauteur ")
    arboclimat.columns = arboclimat.columns.str.strip()
    return arboclimat


def lire_correspondances():
    return pd.read_csv(FICHIER_CORRESPONDANCES, encoding="utf-8-sig")


def normaliser_taxon(taxon):
    """Normalisation d'un nom scientifique par passage en minuscules,
    par suppression des espaces au début et à la fin et la réduction des
    espaces multiples à un seul espace entre les mots."""
    if pd.isna(taxon):
        return ""
    return " ".join(str(taxon).lower().split())


# Rapprochement des arbres avec le référentiel Arboclimat
# Ajoute le taxon Arboclimat normalisé et le statut : 'directe', 'controlee' ou vide
def rapprocher_taxons(arbres, arboclimat, correspondances):
    arbres = arbres.copy()

    # Harmonisation des noms scientifiques de l'inventaire
    arbres["taxon_recherche"] = (arbres["GENRE"].fillna("") + " " + arbres["ESPECE"].fillna("")).apply(normaliser_taxon)

    # Vérification des taxons de destination dans Arboclimat
    taxons_valides = set(arboclimat["Taxon"].apply(normaliser_taxon))
    cibles = correspondances["taxon_arboclimat"].apply(normaliser_taxon)
    if not cibles.isin(taxons_valides).all():
        raise ValueError("Certains taxons de destination sont absents d'Arboclimat : "
            + str(correspondances.loc[~cibles.isin(taxons_valides), "taxon_arboclimat"].tolist()))

    # Correspondances directes
    directe = arbres["taxon_recherche"].isin(taxons_valides)
    arbres["taxon_arboclimat_normalise"] = arbres["taxon_recherche"].where(directe)

    # Correspondances contrôlées, appliquées uniquement aux arbres sans correspondance directe
    referentiel_manuel = dict(zip(correspondances["taxon_inventaire"].apply(normaliser_taxon), cibles))
    arbres.loc[~directe, "taxon_arboclimat_normalise"] = arbres.loc[~directe, "taxon_recherche"].map(referentiel_manuel)
    controlee = ~directe & arbres["taxon_arboclimat_normalise"].notna()

    # Identification du type de correspondance
    arbres["statut_correspondance"] = None
    arbres.loc[directe, "statut_correspondance"] = "directe"
    arbres.loc[controlee, "statut_correspondance"] = "controlee"
    return arbres


# Connexion à PostgreSQL
def connecter_base():
    mot_de_passe = getpass("Mot de passe PostgreSQL : ")
    connexion = psycopg.connect(
        host="127.0.0.1",
        port=5432,
        dbname="mini_projet_arbres",
        user="postgres",
        password=mot_de_passe
    )
    print("Connexion PostgreSQL réussie.")
    return connexion


def valeur_sql(valeur):
    """Convertit les valeurs manquantes de pandas en NULL."""
    if pd.isna(valeur):
        return None
    if hasattr(valeur, "item"):
        return valeur.item()
    return valeur


def inserer_par_lots(curseur, table, donnees, taille_lot=5000):
    """Insère les données par lots pour éviter une insertion ligne par ligne.
    Les colonnes du DataFrame doivent porter les mêmes noms que dans la table."""
    colonnes = ", ".join(donnees.columns)
    valeurs = ", ".join(["%s"] * len(donnees.columns))
    requete = f"INSERT INTO {table} ({colonnes}) VALUES ({valeurs});"

    for debut in range(0, len(donnees), taille_lot):
        lot = donnees.iloc[debut:debut + taille_lot]
        curseur.executemany(requete, [tuple(valeur_sql(v) for v in ligne)
            for ligne in lot.itertuples(index=False, name=None)])
        if len(donnees) > taille_lot:
            print(f"{table} : {min(debut + len(lot), len(donnees))}/{len(donnees)}")
    print(f"{table} : {len(donnees)} lignes importées")


# Exécution d'une requête et récupération du résultat
def lire_requete(connexion, requete):
    with connexion.cursor() as curseur:
        curseur.execute(requete)
        colonnes = [description[0] for description in curseur.description]
        return pd.DataFrame(curseur.fetchall(), columns=colonnes)


# Export d'un tableau en CSV dans le dossier des résultats
def exporter_csv(tableau, nom_fichier, sep=","):
    DOSSIER_SORTIE.mkdir(parents=True, exist_ok=True)
    chemin_fichier = DOSSIER_SORTIE / nom_fichier
    tableau.to_csv(chemin_fichier, index=False, sep=sep, encoding="utf-8-sig")
    print(f"Fichier exporté : {chemin_fichier}")
    return chemin_fichier
