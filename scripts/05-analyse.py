import pandas as pd
import psycopg
from pathlib import Path
from getpass import getpass

# Paramètres et connexion
racine = Path(__file__).resolve().parent.parent
dossier_sortie = racine / "outputs" / "tables"
dossier_sortie.mkdir(parents=True, exist_ok=True)

mot_de_passe = getpass("Mot de passe PostgreSQL : ")

connexion = psycopg.connect(
    host="127.0.0.1",
    port=5432,
    dbname="mini_projet_arbres",
    user="postgres",
    password=mot_de_passe
)

print("Connexion à la base de données réussie !")

# fonction d'execution et d'export

def exporter_requete(nom_fichier, requete):
    """Execute une requete sql et exporte le résultat en csv"""
    with connexion.cursor() as curseur:
        curseur.execute(requete)
        colonnes = [description[0] for description in curseur.description]
        lignes = curseur.fetchall()
    tableau = pd.DataFrame(lignes, columns=colonnes)
    chemin_fichier = dossier_sortie / nom_fichier
    tableau.to_csv(chemin_fichier, index=False, encoding="utf-8-sig")
    print(f"Résultat de la requête exporté dans {chemin_fichier}")
    return tableau
try:
    # Nombre d'arbres par essence
    print("---Analyse des arbres par essence---")
    requete_arbres = """
    SELECT e.taxon, e.nom_commun, COUNT(a.idbase) AS nombre_arbres
    FROM essences e
    LEFT JOIN arbres a ON a.id_essence = e.id_essence
    GROUP BY e.id_essence, e.taxon, e.nom_commun
    ORDER BY nombre_arbres DESC;
    """
    exporter_requete("arbres_par_essence.csv", requete_arbres)
    
    # Analyse carbone par essence
    print("---Analyse du carbone par essence---")
    requete_carbone = """
    SELECT e.taxon, e.nom_commun, count(a.idbase) AS nombre_arbres,
    sc.stock_mature_tco2 AS stock_mature_par_arbre,
    sc.stock_annuel_tco2_an AS stock_annuel_par_arbre,
    (count(a.idbase) * sc.stock_mature_tco2) AS stock_mature_theorique_total_tco2,
    (count(a.idbase) * sc.stock_annuel_tco2_an) AS potentiel_annuel_theorique_total_tco2_an
    FROM essences e
    JOIN stockage_carbone sc ON sc.id_essence = e.id_essence
    LEFT JOIN arbres a ON a.id_essence = e.id_essence
    GROUP BY e.id_essence, e.taxon, e.nom_commun, sc.stock_mature_tco2, sc.stock_annuel_tco2_an
    ORDER BY potentiel_annuel_theorique_total_tco2_an DESC;
    """
    exporter_requete("carbone_par_essence.csv", requete_carbone)

    # Analyse du carbone par arrondissement
    print("---Analyse du carbone par arrondissement---")
    requete_carbone_arrondissement = """
    SELECT a.arrondissement, COUNT(*) AS nombre_arbres_totale, COUNT(a.id_essence) AS nombre_arbres_associes,
        ROUND(SUM(sc.stock_mature_tco2), 3) AS stock_mature_theorique_total_tco2,
        ROUND(SUM(sc.stock_annuel_tco2_an), 3) AS potentiel_annuel_theorique_total_tco2_an
    FROM arbres a
    LEFT JOIN stockage_carbone sc ON sc.id_essence = a.id_essence
    GROUP BY a.arrondissement
    ORDER BY a.arrondissement;
    """
    exporter_requete("carbone_par_arrondissement.csv", requete_carbone_arrondissement)

    # Robustesse climatique par arrondissement
    print("---Analyse de la robustesse climatique par arrondissement---")
    requete_robustesse_arrondissement = """
    WITH classement AS (
        SELECT a.idbase, a.arrondissement,
            CASE
                WHEN a.id_essence IS NULL
                    THEN 'Sans correspondance'
                WHEN e.resilience IS NULL
                    THEN 'Score absent'
                WHEN e.resilience >= 4
                    THEN 'Résilience élevée'
                WHEN e.resilience >= 3
                    THEN 'Résilience moyenne'
                ELSE 'Résilience faible'
            END AS categorie
        FROM arbres a
        LEFT JOIN essences e ON e.id_essence = a.id_essence
    )
    SELECT arrondissement,
        COUNT(*) AS nombre_arbres_totale,
        COUNT(*) FILTER (WHERE categorie = 'Résilience élevée') AS resilience_elevee,
        COUNT(*) FILTER (WHERE categorie = 'Résilience moyenne') AS resilience_moyenne,
        COUNT(*) FILTER (WHERE categorie = 'Résilience faible') AS resilience_faible,
        COUNT(*) FILTER (WHERE categorie = 'Score absent') AS score_absent,
        COUNT(*) FILTER (WHERE categorie = 'Sans correspondance') AS sans_correspondance,
        ROUND(100.0 * COUNT(*) FILTER (WHERE categorie = 'Résilience élevée') / NULLIF(COUNT(*), 0), 2) AS proportion_resilience_elevee_pct
    FROM classement
    GROUP BY arrondissement
    ORDER BY arrondissement;
    """
    exporter_requete("robustesse_par_arrondissement.csv", requete_robustesse_arrondissement)

    # Robustesse climatique par type d'espace
    print("---Analyse de la robustesse climatique par type d'espace---")
    requete_robustesse_espace = """
    WITH classement AS (
        SELECT a.type_emplacement,
            CASE
                WHEN a.id_essence IS NULL
                    THEN 'Sans correspondance'
                WHEN e.resilience IS NULL
                    THEN 'Score absent'
                WHEN e.resilience >= 4
                    THEN 'Résilience élevée'
                WHEN e.resilience >= 3
                    THEN 'Résilience moyenne'
                ELSE 'Résilience faible'
            END AS categorie
        FROM arbres a
        LEFT JOIN essences e ON e.id_essence = a.id_essence
    )
    SELECT type_emplacement,
        COUNT(*) AS nombre_arbres_totale,
        COUNT(*) FILTER (WHERE categorie = 'Résilience élevée') AS resilience_elevee,
        COUNT(*) FILTER (WHERE categorie = 'Résilience moyenne') AS resilience_moyenne,
        COUNT(*) FILTER (WHERE categorie = 'Résilience faible') AS resilience_faible,
        COUNT(*) FILTER (WHERE categorie = 'Score absent') AS score_absent,
        COUNT(*) FILTER (WHERE categorie = 'Sans correspondance') AS sans_correspondance,
        ROUND(100.0*COUNT(*) FILTER (WHERE categorie = 'Résilience élevée') / NULLIF(COUNT(*), 0), 2) AS proportion_resilience_elevee_pct
    FROM classement
    GROUP BY type_emplacement
    ORDER BY nombre_arbres_totale DESC;
    """
    exporter_requete("robustesse_par_type_espace.csv", requete_robustesse_espace)

    # Controle de qualité des correspandances
    print("---Qualité des correspandances")
    requete_qualite = """
    SELECT
        CASE
            WHEN id_essence IS NULL
                THEN 'Sans correspondance'
                ELSE COALESCE(NULLIF(statut_correspondance, ''),'Statut non renseigné')
        END AS statut,
        COUNT(*) AS nombre_arbres,
        ROUND(100.0 * COUNT(*) /(SELECT COUNT(*) FROM arbres), 2) AS proportion_pct
        FROM arbres
        GROUP BY 1
        ORDER BY nombre_arbres DESC;
    """
    exporter_requete("qualite_correspondances.csv", requete_qualite)

    # Bilan finale
    print("\n==========================================")
    print("       BILAN DES ANALYSES PYTHON")
    print("==========================================")
    print("6 tableaux CSV générés avec succès.")
    print(f"Dossier : {dossier_sortie}")
    print("==========================================")

except Exception:
    connexion.rollback()
    raise

finally:
    connexion.close()
    print("\nConnexion PostgreSQL fermée.")
