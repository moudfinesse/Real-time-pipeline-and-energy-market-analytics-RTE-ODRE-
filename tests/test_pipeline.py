from datetime import UTC, datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest
import requests

from energy_pipeline.client import OdreClient, is_retryable
from energy_pipeline.main import build_where
from energy_pipeline.storage import write_partitions


def fake_session(*payloads):
    """Session simulée : aucun appel réseau pendant les tests."""
    session = MagicMock()
    session.get.return_value.json.side_effect = payloads
    return session


def test_fetch_records_parcourt_toutes_les_pages():
    session = fake_session(
        {"total_count": 3, "results": [{"id": 1}, {"id": 2}]},
        {"total_count": 3, "results": [{"id": 3}]},
    )
    records = OdreClient(session).fetch_records("jeu", "filtre", "tri")
    assert [r["id"] for r in records] == [1, 2, 3]
    assert session.get.call_count == 2


def test_fetch_records_refuse_une_fenetre_trop_grande():
    session = fake_session({"total_count": 20_000, "results": []})
    with pytest.raises(ValueError):
        OdreClient(session).fetch_records("jeu", "filtre", "tri")


@pytest.mark.parametrize(("status", "expected"), [(400, False), (429, True), (503, True)])
def test_is_retryable(status, expected):
    response = requests.Response()
    response.status_code = status
    assert is_retryable(requests.HTTPError(response=response)) is expected


def test_build_where_part_de_minuit():
    where = build_where(datetime(2026, 12, 27, 14, 30, tzinfo=UTC))
    assert "date'2026-12-26T00:00:00Z'" in where


def test_write_partitions_est_idempotent(tmp_path):
    records = [
        {"date_heure": "2026-12-26T23:45:00+00:00"},
        {"date_heure": "2026-12-27T00:00:00+00:00"},
    ]
    write_partitions(records, tmp_path)
    paths = write_partitions(records, tmp_path)
    assert len(paths) == 2
    assert sum(len(pd.read_parquet(p)) for p in paths) == 2