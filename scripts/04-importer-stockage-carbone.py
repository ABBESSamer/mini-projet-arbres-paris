import pandas as pd
import psycopg
from pathlib import Path
from getpass import getpass

# Chemins du fichier
Racine = Path(__file__).resolve().parent.parent
Fichier_Carbone = ( Racine / "data" / "raw" / "Arboclimat v1 - BDD Stockage carbone.csv" )

# fonctions et preparation
def normaliser_taxon(taxon):
    """Normalisation des noms batoniques pour faciliter les correspondances entre les tables"""
    if pd.isna(taxon):
        return ""
    return " ".join(str(taxon).lower().split())

def valeur_texte(valeur):
    """Convertit les valeurs manquantes en NONE"""
    if pd.isna(valeur):
        return None
    return str(valeur).strip()

def valeur_numerique(valeur):
    """Convertit un nombre avec virgule décimale en nombre python"""
    if pd.isna(valeur):
        return None
    texte = str(valeur).strip()
    if texte == "":
        return None
    texte = texte.replace("\u00a0", "").replace(" ", "").replace(",", ".")
    return float(texte)

# connexion postgres
mot_de_passe = getpass("Mot de passe PostgreSQL: ")
connexion = psycopg.connect(
    host="127.0.0.1",
    port=5432,
    dbname="mini_projet_arbres",
    user="postgres",
    password=mot_de_passe
)
print("bien connecté")
try:
    with connexion.cursor() as curseur:
        #lecture de fichier ADEME
        carbone=pd.read_csv(Fichier_Carbone, sep=";", encoding="cp1252", dtype=str)
        print(f"lignes lues : {len(carbone)}")
        print(f"colonnes lues : {len(carbone.columns)}")
        if len(carbone) !=68:
            raise ValueError(f"Le fichier {Fichier_Carbone} ne contient pas 68 lignes, mais {len(carbone)}")
        if carbone["Taxon"].duplicated().any():
            raise ValueError("des taxons sont dupliqués dans le fichier")
        #vérification de la table cible
        curseur.execute("SELECT COUNT(*) FROM stockage_carbone;")
        nombre_existant = curseur.fetchone()[0]
        if nombre_existant != 0:
           raise ValueError(f"La table stockage_carbone n'est pas vide, elle contient {nombre_existant} lignes") 
        #récupération des identifiants des essences
        curseur.execute("SELECT id_essence, taxon FROM essences;")
        referentiel = {normaliser_taxon(taxon): id_essence for id_essence, taxon in curseur.fetchall()}
        carbone["taxon_normalise"] = carbone["Taxon"].apply(normaliser_taxon)
        carbone["id_essence"] = carbone["taxon_normalise"].map(referentiel)
        if carbone["id_essence"].isna().any():
            taxons_absents = carbone.loc[carbone["id_essence"].isna(), "Taxon"].tolist()
            raise ValueError(f"Taxons absents du référentiel : {taxons_absents}")
        #correspondance entre fichier et sql
        correspondance_colonnes = {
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
        carbone = carbone.rename(columns=correspondance_colonnes)
        colonnes_numeriques = [
            "dimension_plus_20_m",
            "dimension_15_20_m",
            "dimension_11_15_m",
            "dimension_moins_10_m",
            "longevite_age_moyen_coupe",
            "longevite_valeur_moyenne",
            "coefficient_nombre_arbres",
            "diametre_m",
            "surface_max_m2",
            "allometrie_a",
            "allometrie_b",
            "allometrie_c",
            "dbh_max",
            "hauteur_max",
            "volume_max_m3",
            "volume_accroissement_annuel_m3",
            "densite",
            "ratio_matiere_seche",
            "taux_carbone",
            "coefficient_courbe_jeune",
            "coefficient_courbe_adulte",
            "stock_jeune_tco2",
            "stock_adulte_tco2",
            "stock_mature_tco2",
            "classe_carbone",
            "stock_annuel_tco2_an"
        ]
        colonnes_texte = [
            "croissance_rapide",
            "croissance_lente",
            "longevite_importante",
            "longevite_faible",
            "courbe"
        ]
        for colonne in colonnes_numeriques:
            carbone[colonne] = carbone[colonne].apply(valeur_numerique)
        carbone["classe_carbone"] = carbone["classe_carbone"].apply(lambda valeur: int(valeur) if pd.notna(valeur) else None)
        for colonne in colonnes_texte:
            carbone[colonne] = carbone[colonne].apply(valeur_texte)

        # Préparation des données à insérer
        colonnes_sql = [
            "id_essence",
            "dimension_plus_20_m",
            "dimension_15_20_m",
            "dimension_11_15_m",
            "dimension_moins_10_m",
            "croissance_rapide",
            "croissance_lente",
            "longevite_importante",
            "longevite_faible",
            "longevite_age_moyen_coupe",
            "longevite_valeur_moyenne",
            "coefficient_nombre_arbres",
            "diametre_m",
            "surface_max_m2",
            "allometrie_a",
            "allometrie_b",
            "allometrie_c",
            "dbh_max",
            "hauteur_max",
            "volume_max_m3",
            "volume_accroissement_annuel_m3",
            "densite",
            "ratio_matiere_seche",
            "taux_carbone",
            "coefficient_courbe_jeune",
            "coefficient_courbe_adulte",
            "stock_jeune_tco2",
            "stock_adulte_tco2",
            "stock_mature_tco2",
            "classe_carbone",
            "courbe",
            "stock_annuel_tco2_an"
        ]
        donnees = [
            tuple(
                int(ligne[colonne]) if colonne == "id_essence" else ligne[colonne]
                for colonne in colonnes_sql
            )
            for _, ligne in carbone.iterrows()
        ]
        placeholders = ", ".join(["%s"] * len(colonnes_sql))
        requete = f"INSERT INTO stockage_carbone ({', '.join(colonnes_sql)}) VALUES ({placeholders})"
        #importation
        curseur.executemany(requete, donnees)
    connexion.commit()
    #vérification finale
    with connexion.cursor() as curseur:
        curseur.execute("SELECT COUNT(*) FROM stockage_carbone;")
        nombre_final = curseur.fetchone()[0]
        curseur.execute("SELECT COUNT(*) FROM stockage_carbone sc JOIN essences e ON sc.id_essence = e.id_essence;")
        nombre_associe = curseur.fetchone()[0]

    print("\n========== BILAN DE L'IMPORTATION ==========")
    print(f"Enregistrements importés : {nombre_final}")
    print(f"Essences associées : {nombre_associe}")
    print("============================================")
    if nombre_final != 68 or nombre_associe != 68:
        raise ValueError("L'importation n'a pas été effectuée correctement.")
except Exception:
    connexion.rollback()
    raise
finally:
    connexion.close()
    print("Connexion fermée.")  
