import pandas as pd
import psycopg
from pathlib import Path
from getpass import getpass

# Etablissement des chemins
RACINE = Path(__file__).resolve().parent.parent

FICHIER_ARBRES = RACINE / "data/raw/les-arbres.csv"
FICHIER_ESSENCES = RACINE / "data/raw/arboclimat-choix-des-essences.xlsx"
FICHIER_CORRESPONDANCES = RACINE / "data/referentiel/taxons_correspondances.csv"

# Fonctions utiles

def normaliser_taxon(taxon):
    """Normalise un nom pour faciliter les comparaisons."""
    if pd.isna(taxon):
        return ""
    return " ".join(str(taxon).lower().split())


def valeur_sql(valeur):
    """Convertit les valeurs manquantes de pandas en NULL."""
    if pd.isna(valeur):
        return None
    if hasattr(valeur, "item"):
        return valeur.item()
    return valeur


def inserer_par_lots(cursor, requete, donnees, taille_lot=5000):
    """Insère les données par lots pour éviter une insertion ligne par ligne."""
    for debut in range(0, len(donnees), taille_lot):
        lot = donnees[debut:debut + taille_lot]
        cursor.executemany(requete, lot)


# Connexion à PostgreSQL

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
    with connexion.cursor() as curseur:

        # Lecture des fichiers

        print("\nLecture des fichiers...")

        arbres = pd.read_csv(FICHIER_ARBRES,sep=";",encoding="utf-8-sig")

        essences = pd.read_excel(FICHIER_ESSENCES)

        correspondances = pd.read_csv(FICHIER_CORRESPONDANCES,encoding="utf-8-sig")

        print(f"Arbres : {len(arbres)}")
        print(f"Essences : {len(essences)}")
        print(f"Correspondances : {len(correspondances)}")

        # Preparation des essences

        essences["taxon_normalise"] = essences["Taxon"].apply(normaliser_taxon)

        essences = essences.drop_duplicates(subset=["taxon_normalise"])

        # La base est remise à zéro avant chaque import.
        curseur.execute("""
            TRUNCATE TABLE
                arbres,
                correspondances_taxons,
                essences
            RESTART IDENTITY CASCADE;
        """)

        colonnes_essences = [
            "taxon",
            "nom_commun",
            "classification",
            "hauteur",
            "stockage_carbone",
            "resilience",
            "impact_icu",
            "impact_biodiversite",
            "impact_qualite_air",
            "potentiel_allergisant",
            "valeur_moyenne",
            "nombre_valeurs"
        ]

        essences_sql = essences[
            [
                "Taxon",
                "Nom commun",
                "Classification",
                "Hauteur ",
                "Stockage de carbone",
                "Résilience de l'essence",
                "Impact sur les ICU",
                "Impact sur la biodiversité",
                "Impact sur la qualité de l'air",
                "Potentiel allergisant",
                "Valeur Moyenne",
                "Nbre de valeurs"
            ]
        ].copy()

        essences_sql.columns = colonnes_essences

        for colonne in [
            "stockage_carbone",
            "resilience",
            "impact_icu",
            "impact_biodiversite",
            "impact_qualite_air",
            "potentiel_allergisant",
            "valeur_moyenne",
            "nombre_valeurs"
        ]:
            essences_sql[colonne] = pd.to_numeric(
                essences_sql[colonne],
                errors="coerce"
            )
        for colonne in [
            "stockage_carbone",
            "potentiel_allergisant",
            "nombre_valeurs"
        ]:
            essences_sql[colonne] = essences_sql[colonne].astype("Int64")

        requete_essences = """
            INSERT INTO essences (
                taxon, nom_commun, classification, hauteur,
                stockage_carbone, resilience, impact_icu,
                impact_biodiversite, impact_qualite_air,
                potentiel_allergisant, valeur_moyenne,
                nombre_valeurs
            )
            VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s
            );
        """

        donnees_essences = [
            tuple(valeur_sql(v) for v in ligne)
            for ligne in essences_sql.itertuples(
                index=False, name=None
            )
        ]

        inserer_par_lots(
            curseur, requete_essences, donnees_essences
        )

        print("Essences importées.")

        # Récupération des identifiants générés par PostgreSQL.
        curseur.execute("SELECT id_essence, taxon FROM essences;")

        referentiel = {normaliser_taxon(taxon): id_essence for id_essence, taxon in curseur.fetchall()}

        # Import des correspondances taxonomiques

        correspondances["taxon_normalise"] = (correspondances["taxon_arboclimat"].apply(normaliser_taxon))

        correspondances["id_essence"] = (correspondances["taxon_normalise"].map(referentiel))

        if correspondances["id_essence"].isna().any():
            raise ValueError("Certaines correspondances pointent vers " "un taxon absent du référentiel Arboclimat.")

        requete_correspondances = """
            INSERT INTO correspondances_taxons (
                taxon_inventaire,
                taxon_arboclimat,
                statut,
                justification,
                id_essence
            )
            VALUES (%s, %s, %s, %s, %s);
        """

        donnees_correspondances = [
            (
                valeur_sql(ligne.taxon_inventaire),
                valeur_sql(ligne.taxon_arboclimat),
                valeur_sql(ligne.statut),
                valeur_sql(ligne.justification),
                int(ligne.id_essence)
            )
            for ligne in correspondances.itertuples(index=False)
        ]

        inserer_par_lots(
            curseur,
            requete_correspondances,
            donnees_correspondances
        )

        # Dictionnaire des correspondances contrôlées.
        correspondances_manuel = {
            normaliser_taxon(ligne.taxon_inventaire):
                normaliser_taxon(ligne.taxon_arboclimat)
            for ligne in correspondances.itertuples(index=False)
        }

        print("Correspondances importées.")

        # Preparation des arbres

        arbres["taxon_normalise"] = (arbres["GENRE"].fillna("").astype(str).str.strip()
            + " " + arbres["ESPECE"].fillna("").astype(str).str.strip()).apply(normaliser_taxon)

        arbres["taxon_cible"] = arbres["taxon_normalise"].copy()

        arbres["taxon_cible"] = arbres["taxon_cible"].map(lambda taxon: correspondances_manuel.get(taxon, taxon))

        arbres["id_essence"] = arbres["taxon_cible"].map(referentiel)

        arbres["id_essence"] = arbres["id_essence"].astype("Int64")

        arbres["statut_correspondance"] = ""

        arbres.loc[arbres["id_essence"].notna() & (arbres["taxon_normalise"] == arbres["taxon_cible"]),
            "statut_correspondance"] = "directe"

        arbres.loc[arbres["id_essence"].notna()& (arbres["taxon_normalise"] != arbres["taxon_cible"]),
            "statut_correspondance"] = "controlee"

        # Renommage des colonnes pour correspondre au schéma SQL.
        arbres_sql = arbres.rename(columns={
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
            "geo_point_2d": "geo_point_2d"
        })

        arbres_sql["idbase"] = pd.to_numeric(arbres_sql["idbase"], errors="raise")

        arbres_sql["circonference_cm"] = pd.to_numeric(arbres_sql["circonference_cm"], errors="coerce")

        arbres_sql["hauteur_m"] = pd.to_numeric(arbres_sql["hauteur_m"], errors="coerce")

        colonnes_arbres = [
            "idbase",
            "type_emplacement",
            "domanialite",
            "arrondissement",
            "complement_adresse",
            "lieu_adresse",
            "idemplacement",
            "libelle_francais",
            "genre",
            "espece",
            "variete_cultivar",
            "circonference_cm",
            "hauteur_m",
            "stade_developpement",
            "remarquable",
            "geo_point_2d",
            "id_essence",
            "statut_correspondance"
        ]

        arbres_sql = arbres_sql[colonnes_arbres]

        # 8. Importation des arbres par lots.

        requete_arbres = """
            INSERT INTO arbres (
                idbase, type_emplacement, domanialite,
                arrondissement, complement_adresse, lieu_adresse,
                idemplacement, libelle_francais, genre, espece,
                variete_cultivar, circonference_cm, hauteur_m,
                stade_developpement, remarquable, geo_point_2d,
                id_essence, statut_correspondance
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s
            );
        """

        for debut in range(0, len(arbres_sql), 5000):
            lot = arbres_sql.iloc[debut:debut + 5000]

            donnees = [
                tuple(valeur_sql(v) for v in ligne)
                for ligne in lot.itertuples(index=False, name=None)
            ]

            curseur.executemany(requete_arbres, donnees)

            print(
                f"Arbres importés : "
                f"{min(debut + len(lot), len(arbres_sql))}"
                f"/{len(arbres_sql)}"
            )

    connexion.commit()

    # Bilan final de l'importation

    with connexion.cursor() as curseur:

        curseur.execute("SELECT COUNT(*) FROM essences;")
        nb_essences = curseur.fetchone()[0]

        curseur.execute("SELECT COUNT(*) FROM arbres;")
        nb_arbres = curseur.fetchone()[0]

        curseur.execute(
            "SELECT COUNT(*) FROM arbres WHERE id_essence IS NOT NULL;"
        )
        nb_associes = curseur.fetchone()[0]

        curseur.execute(
            "SELECT COUNT(*) FROM correspondances_taxons;"
        )
        nb_correspondances = curseur.fetchone()[0]

    print("\n========== BILAN DE L'IMPORTATION ==========")
    print(f"Essences : {nb_essences}")
    print(f"Correspondances : {nb_correspondances}")
    print(f"Arbres importés : {nb_arbres}")
    print(f"Arbres associés à Arboclimat : {nb_associes}")
    print(f"Arbres sans correspondance : {nb_arbres - nb_associes}")
    print("============================================")

except Exception:
    connexion.rollback()
    raise

finally:
    connexion.close()
    print("\nConnexion PostgreSQL fermée.")
