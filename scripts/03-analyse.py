from utils import DOSSIER_SORTIE, connecter_base, lire_requete, exporter_csv


# Construction de la requête de robustesse climatique pour une colonne de regroupement
def construire_requete_robustesse(colonne, tri=None):
    if colonne not in ("arrondissement", "domanialite", "type_emplacement"):
        raise ValueError(f"Colonne non autorisée : {colonne}")
    tri = tri or colonne
    return f"""
    SELECT {colonne},
        COUNT(*) AS nombre_arbres_total,
        COUNT(*) FILTER (WHERE categorie_resilience = 'Résilience élevée') AS resilience_elevee,
        COUNT(*) FILTER (WHERE categorie_resilience = 'Résilience moyenne') AS resilience_moyenne,
        COUNT(*) FILTER (WHERE categorie_resilience = 'Résilience faible') AS resilience_faible,
        COUNT(*) FILTER (WHERE categorie_resilience = 'Score absent') AS score_absent,
        COUNT(*) FILTER (WHERE categorie_resilience = 'Sans correspondance') AS sans_correspondance,
        ROUND(100.0 * COUNT(*) FILTER (WHERE categorie_resilience = 'Résilience élevée') / NULLIF(COUNT(*), 0), 2) AS proportion_resilience_elevee_pct
    FROM v_arbres_resilience
    GROUP BY {colonne}
    ORDER BY {tri};
    """


requetes = {
    # Nombre d'arbres par essence
    "arbres_par_essence.csv": """
    SELECT e.taxon, e.nom_commun, COUNT(a.idbase) AS nombre_arbres
    FROM essences e
    LEFT JOIN arbres a ON a.id_essence = e.id_essence
    GROUP BY e.id_essence, e.taxon, e.nom_commun
    ORDER BY nombre_arbres DESC;
    """,

    # Analyse carbone par essence
    "carbone_par_essence.csv": """
    SELECT e.taxon, e.nom_commun, COUNT(a.idbase) AS nombre_arbres,
        sc.stock_mature_tco2 AS stock_mature_par_arbre,
        sc.stock_annuel_tco2_an AS stock_annuel_par_arbre,
        (COUNT(a.idbase) * sc.stock_mature_tco2) AS stock_mature_theorique_total_tco2,
        (COUNT(a.idbase) * sc.stock_annuel_tco2_an) AS potentiel_annuel_theorique_total_tco2_an
    FROM essences e
    JOIN stockage_carbone sc ON sc.id_essence = e.id_essence
    LEFT JOIN arbres a ON a.id_essence = e.id_essence
    GROUP BY e.id_essence, e.taxon, e.nom_commun, sc.stock_mature_tco2, sc.stock_annuel_tco2_an
    ORDER BY potentiel_annuel_theorique_total_tco2_an DESC;
    """,

    # Analyse du carbone par arrondissement
    "carbone_par_arrondissement.csv": """
    SELECT a.arrondissement, COUNT(*) AS nombre_arbres_total, COUNT(a.id_essence) AS nombre_arbres_associes,
        ROUND(SUM(sc.stock_mature_tco2), 3) AS stock_mature_theorique_total_tco2,
        ROUND(SUM(sc.stock_annuel_tco2_an), 3) AS potentiel_annuel_theorique_total_tco2_an
    FROM arbres a
    LEFT JOIN stockage_carbone sc ON sc.id_essence = a.id_essence
    GROUP BY a.arrondissement
    ORDER BY a.arrondissement;
    """,

    # Robustesse climatique par arrondissement
    "robustesse_par_arrondissement.csv": construire_requete_robustesse("arrondissement"),

    # Robustesse climatique par type d'espace (la domanialité : alignement, jardin, cimetière...)
    "robustesse_par_type_espace.csv": construire_requete_robustesse("domanialite", "nombre_arbres_total DESC"),

    # Contrôle de qualité des correspondances
    "qualite_correspondances.csv": """
    SELECT COALESCE(statut_correspondance, 'Sans correspondance') AS statut,
        COUNT(*) AS nombre_arbres,
        ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM arbres), 2) AS proportion_pct
    FROM arbres
    GROUP BY 1
    ORDER BY nombre_arbres DESC;
    """
}

# Exécution des requêtes et export des résultats
with connecter_base() as connexion:
    for nom_fichier, requete in requetes.items():
        print(f"\n--- {nom_fichier} ---")
        exporter_csv(lire_requete(connexion, requete), nom_fichier)

# Bilan final
print("\n==========================================")
print("       BILAN DES ANALYSES PYTHON")
print("==========================================")
print(f"{len(requetes)} tableaux CSV générés avec succès.")
print(f"Dossier : {DOSSIER_SORTIE}")
print("==========================================")
print("\nConnexion PostgreSQL fermée.")
