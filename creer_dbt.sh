#!/usr/bin/env bash
# À lancer depuis la racine du dépôt : bash creer_dbt.sh
set -euo pipefail
mkdir -p dbt/models/staging

cat > dbt/dbt_project.yml << 'EOF'
name: energy
version: "1.0"
profile: energy
models:
  energy:
    staging:
      +materialized: view
EOF

# Aucun secret ici : dbt utilise les identifiants gcloud.
cat > dbt/profiles.yml << 'EOF'
energy:
  target: dev
  outputs:
    dev:
      type: bigquery
      method: oauth
      project: real-time-pipeline-and-energy
      dataset: energy_dbt
      location: EU
      threads: 4
EOF

cat > dbt/models/staging/_sources.yml << 'EOF'
version: 2

sources:
  - name: raw
    schema: energy_raw
    tables:
      - name: eco2mix_regional

models:
  - name: stg_eco2mix
    columns:
      - name: code_region
        data_tests: [not_null]
      - name: mesure_at
        data_tests: [not_null]
EOF

cat > dbt/models/staging/stg_eco2mix.sql << 'EOF'
select
    code_insee_region                       as code_region,
    libelle_region                          as region,
    safe_cast(date_heure as timestamp)      as mesure_at,
    safe_cast(consommation as float64)      as consommation_mw,
    safe_cast(thermique as float64)         as thermique_mw,
    safe_cast(nucleaire as float64)         as nucleaire_mw,
    safe_cast(eolien as float64)            as eolien_mw,
    safe_cast(solaire as float64)           as solaire_mw,
    safe_cast(hydraulique as float64)       as hydraulique_mw,
    safe_cast(bioenergies as float64)       as bioenergies_mw
from {{ source('raw', 'eco2mix_regional') }}
EOF

echo "Projet dbt créé dans dbt/"