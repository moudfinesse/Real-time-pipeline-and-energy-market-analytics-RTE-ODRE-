"""Écriture Parquet partitionnée par date de mesure (UTC)."""

import logging
from pathlib import Path
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


def write_partitions(records: list[dict[str, Any]], root: Path) -> list[Path]:
    """Écrit un fichier par jour, remplacé à chaque exécution."""
    if not records:
        return []

    df = pd.DataFrame(records)
    text_columns = df.select_dtypes(include="object").columns
    df = df.astype({column: "string" for column in text_columns})
    days = pd.to_datetime(df["date_heure"], utc=True).dt.date

    paths: list[Path] = []
    for day, group in df.groupby(days):
        folder = root / f"year={day.year}" / f"month={day.month:02d}" / f"day={day.day:02d}"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "data.parquet"
        tmp = folder / "data.tmp"
        group.to_parquet(tmp, index=False)
        tmp.replace(path)
        logger.info("%d lignes écrites dans %s", len(group), path)
        paths.append(path)
    return paths