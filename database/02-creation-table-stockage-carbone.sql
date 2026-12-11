-- Suppression de la table existante pour pouvoir relancer le script
DROP TABLE IF EXISTS stockage_carbone;

-- Données de stockage carbone par essence (fichier ADEME)
CREATE TABLE stockage_carbone (
    id_essence INTEGER PRIMARY KEY REFERENCES essences(id_essence),
    dimension_plus_20_m NUMERIC(8,2),
    dimension_15_20_m NUMERIC(8,2),
    dimension_11_15_m NUMERIC(8,2),
    dimension_moins_10_m NUMERIC(8,2),
    croissance_rapide TEXT,
    croissance_lente TEXT,
    longevite_importante TEXT,
    longevite_faible TEXT,
    longevite_age_moyen_coupe NUMERIC(8,2),
    longevite_valeur_moyenne NUMERIC(8,2),
    coefficient_nombre_arbres NUMERIC(8,4),
    diametre_m NUMERIC(10,4),
    surface_max_m2 NUMERIC(12,4),
    allometrie_a NUMERIC(16,8),
    allometrie_b NUMERIC(16,8),
    allometrie_c NUMERIC(16,8),
    dbh_max NUMERIC(10,4),
    hauteur_max NUMERIC(10,4),
    volume_max_m3 NUMERIC(14,8),
    volume_accroissement_annuel_m3 NUMERIC(14,10),
    densite NUMERIC(10,4),
    ratio_matiere_seche NUMERIC(10,6),
    taux_carbone NUMERIC(10,6),
    coefficient_courbe_jeune NUMERIC(12,8),
    coefficient_courbe_adulte NUMERIC(12,8),
    stock_jeune_tco2 NUMERIC(14,8),
    stock_adulte_tco2 NUMERIC(14,8),
    stock_mature_tco2 NUMERIC(14,8),
    classe_carbone SMALLINT,
    courbe TEXT,
    stock_annuel_tco2_an NUMERIC(14,10)
);