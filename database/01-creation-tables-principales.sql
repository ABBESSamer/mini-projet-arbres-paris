-- Suppression des objets existants pour pouvoir relancer le script
DROP VIEW IF EXISTS v_arbres_resilience;
DROP TABLE IF EXISTS arbres, correspondances_taxons, essences CASCADE;

-- Référentiel des essences Arboclimat
CREATE TABLE essences (
    id_essence INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    taxon TEXT NOT NULL UNIQUE,
    nom_commun TEXT,
    classification TEXT,
    hauteur TEXT,
    stockage_carbone SMALLINT,
    resilience NUMERIC(8,4),
    impact_icu NUMERIC(8,4),
    impact_biodiversite NUMERIC(8,4),
    impact_qualite_air NUMERIC(8,4),
    potentiel_allergisant SMALLINT,
    valeur_moyenne NUMERIC(8,4),
    nombre_valeurs INTEGER
);

-- Correspondances entre les taxons
CREATE TABLE correspondances_taxons (
    id_correspondance INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    taxon_inventaire TEXT NOT NULL,
    taxon_arboclimat TEXT NOT NULL,
    statut TEXT NOT NULL,
    justification TEXT,
    id_essence INTEGER REFERENCES essences(id_essence),
    CONSTRAINT uq_correspondance UNIQUE (taxon_inventaire, taxon_arboclimat)
);

-- Inventaire des arbres de Paris
-- Les coordonnées sont stockées en deux colonnes numériques (BDD non spatiale)
CREATE TABLE arbres (
    idbase BIGINT PRIMARY KEY,
    type_emplacement TEXT,
    domanialite TEXT,
    arrondissement TEXT,
    complement_adresse TEXT,
    lieu_adresse TEXT,
    idemplacement TEXT,
    libelle_francais TEXT,
    genre TEXT,
    espece TEXT,
    variete_cultivar TEXT,
    circonference_cm NUMERIC(10,2),
    hauteur_m NUMERIC(8,2),
    stade_developpement TEXT,
    remarquable TEXT,
    latitude NUMERIC(10,7),
    longitude NUMERIC(10,7),
    id_essence INTEGER REFERENCES essences(id_essence),
    statut_correspondance TEXT CHECK (statut_correspondance IN ('directe', 'controlee'))
);

-- Index pour accélérer nos analyses
CREATE INDEX idx_arbres_arrondissement
ON arbres(arrondissement);

CREATE INDEX idx_arbres_domanialite
ON arbres(domanialite);

CREATE INDEX idx_arbres_essence
ON arbres(id_essence);

CREATE INDEX idx_correspondances_essence
ON correspondances_taxons(id_essence);

-- Vue : catégorie de résilience de chaque arbre, utilisée par les analyses et l'export QGIS
CREATE VIEW v_arbres_resilience AS
SELECT a.*, e.taxon, e.nom_commun, e.classification, e.resilience,
    CASE
        WHEN a.id_essence IS NULL THEN 'Sans correspondance'
        WHEN e.resilience IS NULL THEN 'Score absent'
        WHEN e.resilience >= 4 THEN 'Résilience élevée'
        WHEN e.resilience >= 3 THEN 'Résilience moyenne'
        ELSE 'Résilience faible'
    END AS categorie_resilience
FROM arbres a
LEFT JOIN essences e ON e.id_essence = a.id_essence;
