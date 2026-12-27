"""Point d'entrée : python -m energy_pipeline.main"""

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path

from energy_pipeline.client import OdreClient
from energy_pipeline.storage import write_partitions

DATASET = "eco2mix-regional-tr"
OUTPUT_DIR = Path("data/raw/eco2mix")


def build_where(now: datetime, days_back: int = 1) -> str:
    """Part de minuit pour que chaque partition réécrite soit complète."""
    start = (now - timedelta(days=days_back)).replace(hour=0, minute=0, second=0, microsecond=0)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    return f"date_heure >= date'{start:{fmt}}' AND date_heure <= date'{now:{fmt}}'"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    records = OdreClient().fetch_records(
        DATASET, build_where(datetime.now(UTC)), order_by="date_heure, code_insee_region"
    )
    if not records:
        logging.getLogger(__name__).warning("Aucune donnée reçue.")
        return
    write_partitions(records, OUTPUT_DIR)


if __name__ == "__main__":
    main()