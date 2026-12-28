"""Envoie les Parquet locaux dans GCS puis recharge la table brute BigQuery."""

import logging
from pathlib import Path
from google.cloud import storage
from google.cloud import bigquery
#from google.cloud import bigquery, storage

PROJECT_ID = "real-time-pipeline-and-energy"
BUCKET = f"{PROJECT_ID}-raw"
TABLE_ID = f"{PROJECT_ID}.energy_raw.eco2mix_regional"
LOCAL_DIR = Path("data/raw/eco2mix")
PREFIX = "raw/eco2mix"

logger = logging.getLogger(__name__)


def upload_to_gcs() -> None:
    bucket = storage.Client(project=PROJECT_ID).bucket(BUCKET)
    for path in sorted(LOCAL_DIR.rglob("*.parquet")):
        name = f"{PREFIX}/{path.relative_to(LOCAL_DIR).as_posix()}"
        bucket.blob(name).upload_from_filename(path)
        logger.info("Envoyé : gs://%s/%s", BUCKET, name)


def load_to_bigquery() -> None:
    """Reconstruit la table depuis tout l'historique GCS (idempotent)."""
    client = bigquery.Client(project=PROJECT_ID)
    config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    uri = f"gs://{BUCKET}/{PREFIX}/*.parquet"
    client.load_table_from_uri(uri, TABLE_ID, job_config=config).result()
    logger.info("%d lignes dans %s", client.get_table(TABLE_ID).num_rows, TABLE_ID)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    upload_to_gcs()
    load_to_bigquery()


if __name__ == "__main__":
    main()