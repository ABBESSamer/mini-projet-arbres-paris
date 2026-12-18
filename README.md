# L’impact climatique des arbres de Paris

**Samer ABBES et Sofiane CHELLI** · M1 Géomatique · Géodata Paris et Université Gustave Eiffel · 2026-2027

Quelles essences de l’inventaire parisien sont les plus résilientes face au changement climatique, et quel est leur potentiel de stockage de CO₂ ? Nous avons croisé l’inventaire de la Ville de Paris avec le référentiel Arboclimat, puis analysé les résultats par essence, arrondissement et type d’espace.

[Rapport Word](report/Rapport_MiniProjet_Arbres_Paris.docx) · [Présentation PowerPoint](presentation/L’impact%20climatique%20des%20arbres%20de%20Paris.pptx) · [Sujet](data/raw/sujet-miniprojet.pdf) · [Tableaux CSV](outputs/tables/) · [Diagrammes](docs/diagrammes/)

## Résultats et périmètre

L’inventaire compte **220 279 arbres**, dont **177 086 dans les 20 arrondissements**. Le champ `arrondissement` contient aussi les bois de Boulogne et de Vincennes ainsi que trois départements voisins. Les chiffres ci-dessous portent sur l’inventaire complet.

| Rapprochement avec Arboclimat | Arbres | Part de l’inventaire |
|---|---:|---:|
| Correspondance directe | 92 866 | 42,16 % |
| Correspondance contrôlée | 51 135 | 23,21 % |
| Sans correspondance | 76 278 | 34,63 % |

Les **144 001 arbres associés** représentent 65,37 % de l’inventaire. Leur [potentiel théorique par essence](outputs/tables/carbone_par_essence.csv) totalise environ **981 117 t éq. CO₂ à maturité** et **4 145 t éq. CO₂ par an**. Ces estimations reposent sur les valeurs de référence par essence. Elles ne mesurent ni le stock actuel des arbres ni leur absorption réelle sur une année.

La [vue SQL](database/01-creation-tables-principales.sql) classe la résilience comme élevée à partir de 4, moyenne à partir de 3 et en dessous de 4, ou faible en dessous de 3. Elle distingue les 9 839 arbres associés sans score des 76 278 arbres sans correspondance. Les proportions de résilience élevée utilisent tous les arbres de chaque zone ou type d’espace comme dénominateur.

## Données et méthode

Les fichiers de [données brutes](data/raw/) proviennent de [l’inventaire parisien](https://www.data.gouv.fr/datasets/les-arbres-paris) et d’[Arboclimat](https://data.ademe.fr/datasets/arboclimat-choix-des-essences). Le script de préparation compare le CSV des essences au classeur Excel. L’import lit aussi les données de stockage du carbone au format Windows-1252.

1. Python normalise le genre et l’espèce, cherche une correspondance directe puis applique [quatre règles contrôlées](data/referentiel/taxons_correspondances.csv). Les arbres sans correspondance restent dans l’inventaire.
2. PostgreSQL conserve les coordonnées dans deux colonnes numériques. L’import alimente quatre tables par lots de 5 000 lignes dans une seule transaction.
3. Les requêtes SQL calculent les indicateurs par essence, zone et domanialité. Python exporte les résultats pour QGIS.

[Chaîne de traitement](docs/diagrammes/02_Methode.png) · [Activité](docs/diagrammes/03_Activite.png) · [Classes](docs/diagrammes/05_Classes.png) · [Modèle relationnel](docs/diagrammes/06_Modele_relationnel.png) · [Séquence](docs/diagrammes/07_Sequence.png)

## Reproduire les traitements

Depuis la racine du dépôt, avec Python 3.12 et PostgreSQL 16, créer un environnement virtuel et l’activer. Sur macOS ou Linux, utiliser `python3` si la commande `python` est absente.

```bash
python -m venv .venv
```

Sous PowerShell, exécuter `.\.venv\Scripts\Activate.ps1`. Sous macOS ou Linux, exécuter `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python scripts/01-preparation.py
```

Créer une base dédiée nommée `mini_projet_arbres` sur un serveur PostgreSQL local. Le module [utils.py](scripts/utils.py) utilise le rôle `postgres`, l’adresse `127.0.0.1` et le port `5432`. Adapter `connecter_base()` si nécessaire. Les scripts demandent le mot de passe à l’exécution.

**Attention**, les scripts SQL suppriment et recréent les tables du projet. L’import vide les quatre tables avant de les recharger. Utiliser une base dédiée et sauvegarder tout travail à conserver.

Dans cette base, exécuter dans l’ordre les deux fichiers SQL avec pgAdmin ou avec les commandes suivantes.

```bash
psql -h 127.0.0.1 -U postgres -d mini_projet_arbres -v ON_ERROR_STOP=1 -f database/01-creation-tables-principales.sql
psql -h 127.0.0.1 -U postgres -d mini_projet_arbres -v ON_ERROR_STOP=1 -f database/02-creation-table-stockage-carbone.sql
python scripts/02-import.py
python scripts/03-analyse.py
python scripts/04-extraction-qgis.py
```

Les neuf CSV sont enregistrés dans [outputs/tables/](outputs/tables/). Vérifier notamment les [correspondances](outputs/tables/qualite_correspondances.csv), le [carbone par zone](outputs/tables/carbone_par_arrondissement.csv) et la [résilience par type d’espace](outputs/tables/robustesse_par_type_espace.csv).

## Cartographie dans QGIS

Télécharger ou cloner le dépôt entier, puis ouvrir le [projet QGIS en Lambert-93](outputs/cartographie/arbres_paris_lambert93.qgz). Les chemins des couches sont relatifs au dossier du projet. Le fond OpenStreetMap nécessite une connexion Internet. Les PDF sont dans [le dossier de cartographie](outputs/cartographie/).

Les mises en page finales portent les noms `Carte 1 - Répartition des arbres`, `Carte 2 - Résilience`, `Carte 3 - Carbone.` et `Carte 4 - Essences`.

Pour travailler directement sur les données exportées, ouvrir `outputs/tables/arbres_qgis.csv` comme couche de texte délimité. Sélectionner UTF-8, le séparateur point-virgule, X = `longitude`, Y = `latitude` et le SCR WGS 84 (EPSG:4326).

Pour une carte limitée aux 20 arrondissements, filtrer la couche avec `"arrondissement" LIKE 'PARIS %'`. Conserver des classes distinctes pour les arbres sans correspondance et les scores absents.
