# Real-time pipeline and energy market analytics - RTE/ODRE

[![CI](https://github.com/moudfinesse/Real-time-pipeline-and-energy-market-analytics-RTE-ODRE-/actions/workflows/ci.yml/badge.svg)](https://github.com/moudfinesse/Real-time-pipeline-and-energy-market-analytics-RTE-ODRE-/actions/workflows/ci.yml)

Pipeline Python qui collecte les données écologiques régionales françaises depuis l'API ODRE, les organise en fichiers Parquet, puis les charge dans Google Cloud Storage et BigQuery pour les transformer avec dbt.

Le pipeline vise principalement les données `eco2mix-regional-tr` : consommation, productions thermique, nucléaire, éolienne, solaire, hydraulique et bioénergies par région.

## Architecture

```text
API ODRE / Explore
        |
        v
Client Python + pagination + retries
        |
        v
Parquet partitionné par date
data/raw/eco2mix/year=.../month=.../day=.../data.parquet
        |
        v
Google Cloud Storage
gs://real-time-pipeline-and-energy-raw/raw/eco2mix/
        |
        v
BigQuery : energy_raw.eco2mix_regional
        |
        v
dbt : energy_dbt.stg_eco2mix
```

## Fonctionnalités

- Récupération paginée de l'API ODRE avec limite de sécurité sur les fenêtres trop grandes.
- Nouvel essai automatique sur les erreurs réseau, les réponses HTTP `429` et les erreurs serveur `5xx`.
- Écriture idempotente d'un fichier Parquet par jour de mesure.
- Chargement reconstructif de tout l'historique local dans une table BigQuery.
- Infrastructure GCP reproductible avec Terraform.
- Transformation dbt en vue staging BigQuery.
- Tests unitaires et contrôle de qualité Ruff dans GitHub Actions.

## Structure du projet

```text
.
├── src/energy_pipeline/
│   ├── client.py       # Appels à l'API ODRE et pagination
│   ├── main.py         # Extraction des deux derniers jours
│   ├── storage.py      # Écriture des partitions Parquet locales
│   └── load.py         # Upload GCS puis chargement BigQuery
├── dbt/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   └── models/staging/
├── terraform/
│   └── main.tf         # Bucket GCS, dataset BigQuery et APIs
├── tests/
├── pyproject.toml
└── creer_dbt.sh        # Génère la configuration dbt de référence
```

## Prérequis

- Python 3.11 ou supérieur
- Google Cloud CLI
- Compte Google Cloud disposant des rôles nécessaires sur les services utilisés
- Terraform 1.5 ou supérieur
- dbt avec l'adaptateur BigQuery

L'implantation actuelle utilise les valeurs fixes suivantes :

- Projet GCP : `real-time-pipeline-and-energy`
- Bucket GCS : `real-time-pipeline-and-energy-raw`
- Dataset BigQuery brut : `energy_raw`
- Dataset dbt : `energy_dbt`
- Région : `EU`

## Installation locale

```bash
git clone https://github.com/moudfinesse/Real-time-pipeline-and-energy-market-analytics-RTE-ODRE-.git
cd Real-time-pipeline-and-energy-market-analytics-RTE-ODRE-

python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Authentifiez-vous auprès de Google Cloud :

```bash
gcloud auth application-default login
gcloud config set project real-time-pipeline-and-energy
```

## Provisionner l'infrastructure

Depuis la racine du dépôt :

```bash
cd terraform
terraform init
terraform plan
terraform apply
cd ..
```

Cette configuration active les APIs Cloud Storage et BigQuery, crée le bucket brut sécurisé et le dataset `energy_raw`.

Pour remplacer le projet ou la région, modifiez les variables `project_id` et `location` dans [terraform/main.tf](terraform/main.tf).

## Extraire les données

```bash
python -m energy_pipeline.main
```

L'extraction demande les données à partir du début du jour situé deux jours avant l'exécution jusqu'à l'instant courant. Les fichiers sont écrits dans `data/raw/eco2mix/`.

Répertoire ignoré par Git, `data/` peut être recréé à chaque exécution.

## Charger dans Google Cloud

Après l'extraction :

```bash
python -m energy_pipeline.load
```

Le module :

1. téléverse tous les Parquet locaux vers `gs://real-time-pipeline-and-energy-raw/raw/eco2mix/` ;
2. reconstruit la table `real-time-pipeline-and-energy.energy_raw.eco2mix_regional` depuis tous les objets GCS ;
3. utilise `WRITE_TRUNCATE`, donc la table est remplacée sans créer de doublons.

## Exécuter dbt

Installez séparément l'adaptateur dbt BigQuery si nécessaire :

```bash
pip install dbt-bigquery
```

Puis lancez les modèles avec les profils du dépôt :

```bash
dbt deps --project-dir dbt --profiles-dir dbt
dbt run --project-dir dbt --profiles-dir dbt
dbt test --project-dir dbt --profiles-dir dbt
```

Le modèle staging [stg_eco2mix.sql](dbt/models/staging/stg_eco2mix.sql) normalise les noms de régions et convertit les mesures horaires en types BigQuery.

La configuration utilise les identifiants Google Cloud disponibles via OAuth local :

```bash
gcloud auth application-default login
```

Le script `creer_dbt.sh` peut recréer la configuration dbt de base, mais il n'a pas besoin d'être lancé lorsque les fichiers présents dans `dbt/` sont déjà utilisés.

```bash
bash creer_dbt.sh
```

## Tests et qualité

```bash
ruff check .
pytest
```

Les tests couvrent notamment la pagination ODRE, les limites de fenêtre, les reprises HTTP, la construction du filtre temporel et l'écriture idempotente des partitions.

## Workflow automatisé

Le workflow GitHub Actions [.github/workflows/ci.yml](.github/workflows/ci.yml) s'exécute à chaque push et pull request avec Python 3.12 :

```bash
pip install -e ".[dev]"
ruff check .
pytest
```

## Personnalisation

Les principales constantes sont définies dans les modules Python :

- Dataset ODRE et fenêtre d'extraction : [main.py](src/energy_pipeline/main.py)
- URL API, taille de page et nombre maximal de lignes : [client.py](src/energy_pipeline/client.py)
- Projet GCP, bucket, table et chemin GCS : [load.py](src/energy_pipeline/load.py)

Si vous utilisez une autre infrastructure GCP, mettez aussi à jour ces valeurs ainsi que les profils dbt.
