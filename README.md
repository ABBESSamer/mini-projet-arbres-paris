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
| `taxons-correspondances.csv` | Référentiel de correspondances contrôlées entre les taxons de l'inventaire et ceux d'Arboclimat. |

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
│   ├── 01-exploration.py
│   ├── 02-nettoyage.py
│   ├── 03-importer-donnees.py
│   ├── 04-importer-stockage-carbone.py
│   ├── 05-analyse.py
│   └── 06-extraire-qgis.py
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

Le traitement des données est organisé en plusieurs étapes.

### 1. Exploration des données

Le script `01-exploration.py` permet d'examiner les sources, leurs dimensions, les valeurs manquantes, les doublons et les premières correspondances entre les taxons.

### 2. Nettoyage et harmonisation

Le script `02-nettoyage.py` normalise les noms scientifiques et réalise les rapprochements entre les taxons de l'inventaire et le référentiel Arboclimat, en distinguant les correspondances directes et contrôlées.

### 3. Création et alimentation de la base de données

Les scripts SQL définissent les tables et les relations de la base PostgreSQL.

Le script `03-importer-donnees.py` importe les arbres, les essences et les correspondances taxonomiques.

Le script `04-importer-stockage-carbone.py` importe les données détaillées relatives au stockage du carbone.

### 4. Analyses statistiques

Le script `05-analyse.py` réalise les requêtes nécessaires à la production des indicateurs et exporte les résultats au format CSV dans `outputs/tables/`.

### 5. Préparation des données cartographiques

Le script `06-extraire-qgis.py` extrait les données géographiques depuis PostgreSQL afin de permettre leur exploitation dans QGIS.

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
python scripts/01-exploration.py
python scripts/02-nettoyage.py
python scripts/03-importer-donnees.py
python scripts/04-importer-stockage-carbone.py
python scripts/05-analyse.py
python scripts/06-extraire-qgis.py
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