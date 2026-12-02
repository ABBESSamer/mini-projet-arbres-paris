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
    geo_point_2d TEXT,
    id_essence INTEGER REFERENCES essences(id_essence),
    statut_correspondance TEXT
);

-- Index pour accélérer nos analyses
CREATE INDEX idx_arbres_arrondissement
ON arbres(arrondissement);

CREATE INDEX idx_arbres_essence
ON arbres(id_essence);

CREATE INDEX idx_correspondances_essence
ON correspondances_taxons(id_essence);
