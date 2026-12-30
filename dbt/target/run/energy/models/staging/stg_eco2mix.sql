

  create or replace view `real-time-pipeline-and-energy`.`energy_dbt`.`stg_eco2mix`
  OPTIONS()
  as select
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
from `real-time-pipeline-and-energy`.`energy_raw`.`eco2mix_regional`;

