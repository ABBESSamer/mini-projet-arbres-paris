# Analyse de l'impact climatique des arbres de Paris

## Présentation du projet

Ce projet a été réalisé dans le cadre du **Mini-projet informatique du Master 1 Géomatique (M1GEOM26)**.

Il vise à étudier les arbres de Paris en croisant l'inventaire des arbres avec les données du référentiel Arboclimat. L'objectif est d'analyser les caractéristiques des essences, leur résilience climatique et leur potentiel théorique de stockage du carbone.

Le projet repose sur le traitement de données avec Python, leur organisation dans une base de données PostgreSQL et la production d'analyses statistiques et cartographiques avec QGIS.

## Objectifs

- Explorer et contrôler la qualité des données sources.
- Nettoyer et harmoniser les noms scientifiques des essences.
- Rapprocher les arbres de l'inventaire avec le référentiel Arboclimat.
- Concevoir et alimenter une base de données PostgreSQL.
- Analyser la résilience climatique des essences et leur potentiel de stockage du carbone.
- Produire des tableaux statistiques et des cartes thématiques avec QGIS.

## Sources de données

Le projet utilise principalement les sources suivantes :

| Source | Description |
|---|---|
| `les-arbres.csv` | Inventaire géolocalisé des arbres de Paris. |
| `arboclimat-choix-des-essences.xlsx` | Référentiel Arboclimat contenant les caractéristiques et indicateurs des essences. |
| `bdd-choix-des-essences.csv` | Base complémentaire de choix des essences. |
| `arboclimat-stockage-carbone.csv` | Données détaillées relatives au stockage du carbone. |
| `taxons_correspondances.csv` | Référentiel de correspondances contrôlées entre les taxons de l'inventaire et ceux d'Arboclimat. |

Les données sources sont conservées dans `data/raw/` et les correspondances taxonomiques dans `data/referentiel/`.

## Organisation du dépôt

```text
mini-projet-arbres-paris/
│
├── data/
│   ├── raw/                  # Données sources
│   ├── referentiel/          # Référentiels de correspondances
│   └── processed/            # Données intermédiaires
│
├── database/
│   ├── 01-creation-tables-principales.sql
│   └── 02-creation-table-stockage-carbone.sql
│
├── scripts/
│   ├── utils.py
│   ├── 01-preparation.py
│   ├── 02-import.py
│   ├── 03-analyse.py
│   └── 04-extraction-qgis.py
│
├── outputs/
│   ├── tables/               # Résultats statistiques
│   ├── figures/              # Graphiques
│   └── cartographie/         # Projet et livrables QGIS
│
├── report/                   # Rapport du projet
├── presentation/             # Présentation finale
│
├── .gitignore
└── README.md
```

## Méthodologie et chaîne de traitement

Le traitement des données repose sur un module commun (`scripts/utils.py`, qui regroupe les chemins, la lecture des fichiers, la normalisation et le rapprochement des taxons, la connexion PostgreSQL et l'export CSV) et est organisé en quatre étapes.

### 1. Préparation, exploration et harmonisation

Le script `01-preparation.py` examine les sources (dimensions, valeurs manquantes, doublons, identifiants), normalise les noms scientifiques et rapproche les taxons de l'inventaire avec le référentiel Arboclimat (correspondances directes puis contrôlées). Il exporte l'inventaire enrichi et la liste des taxons non reconnus dans `outputs/tables/`.

### 2. Création et alimentation de la base de données

Les scripts SQL définissent les tables, les index, les contraintes et la vue `v_arbres_resilience` dans la base PostgreSQL (non spatiale, avec les coordonnées stockées en `latitude` et `longitude`). Ils incluent `DROP ... IF EXISTS` pour pouvoir être relancés proprement.

Le script `02-import.py` réinitialise les quatre tables (`TRUNCATE ... RESTART IDENTITY CASCADE`) puis importe en une seule transaction les essences, les correspondances taxonomiques, l'inventaire des arbres et les données détaillées de stockage du carbone.

### 3. Analyses statistiques

Le script `03-analyse.py` exécute les requêtes d'analyse (effectifs et carbone par essence, carbone par arrondissement, robustesse climatique par arrondissement et par type d'espace via la domanialité, qualité des correspondances) et exporte les résultats au format CSV dans `outputs/tables/`.

### 4. Préparation des données cartographiques

Le script `04-extraction-qgis.py` extrait les arbres enrichis et leurs coordonnées depuis PostgreSQL (`v_arbres_resilience` et `stockage_carbone`) pour générer `outputs/tables/arbres_qgis.csv`, prêt à être importé dans QGIS (EPSG:4326).

Les résultats sont ensuite utilisés pour produire des cartes thématiques et interpréter leur répartition spatiale.

## Technologies utilisées

- **Python** : exploration, nettoyage, traitement et analyse des données.
- **Pandas** : manipulation des données tabulaires.
- **PostgreSQL** : stockage et gestion des données.
- **SQL** : création des tables et requêtes d'analyse.
- **QGIS** : analyse spatiale et cartographie.
- **Git et GitHub** : gestion des versions et travail collaboratif.

## Installation et utilisation

### Prérequis

- Python 3
- PostgreSQL
- QGIS
- Git

### Installation des bibliothèques Python

Dans un environnement virtuel Python, installer les bibliothèques nécessaires :

```bash
pip install pandas openpyxl "psycopg[binary]"
```

### Préparation de la base de données

1. Créer une base de données PostgreSQL nommée `mini_projet_arbres`.
2. Exécuter `database/01-creation-tables-principales.sql`.
3. Exécuter `database/02-creation-table-stockage-carbone.sql`.

### Exécution des traitements

Depuis la racine du projet, lancer les scripts Python selon les besoins et l'ordre de traitement :

```bash
python scripts/01-preparation.py
python scripts/02-import.py
python scripts/03-analyse.py
python scripts/04-extraction-qgis.py
```

Les scripts d'importation et d'analyse nécessitent une base PostgreSQL correctement configurée et accessible.

## Résultats attendus

Les principaux résultats du projet comprennent :

- Des données d'arbres enrichies par les informations du référentiel Arboclimat.
- Des indicateurs de qualité des correspondances taxonomiques.
- Des statistiques sur les essences et leur résilience climatique.
- Des estimations théoriques du potentiel de stockage du carbone.
- Des tableaux de synthèse par essence et par zone géographique.
- Des couches et cartes thématiques réalisées avec QGIS.

Les résultats tabulaires sont disponibles dans `outputs/tables/`. Les cartes et autres livrables cartographiques sont regroupés dans `outputs/cartographie/`.

## Limites méthodologiques

Les résultats dépendent de la qualité des données sources et du taux de correspondance entre les taxons.

Les estimations de stockage du carbone reposent sur les valeurs de référence associées aux essences. Elles représentent un **potentiel théorique calculé**, et non une mesure directe du carbone réellement stocké dans chaque arbre.

Les résultats doivent donc être interprétés en tenant compte des données disponibles, des correspondances non établies et des hypothèses retenues pour les calculs.

## Auteurs

Projet réalisé en binôme dans le cadre du Master 1 Géomatique, année universitaire 2026-2027.

**Etudiants :** Samer ABBES et Sofiane CHELLI
**Formation :** Géodata Paris – Université Gustave Eiffel  
**Enseignement :** Mini-projet informatique