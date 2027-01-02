"""Offline tests for the official BOAMP OpenDataSoft collector."""

import json

import pytest

from src.sources.boamp import fetch_boamp_records


def test_fetch_boamp_records_normalizes_official_api_results(monkeypatch) -> None:
    payload = {
        "results": [
            {
                "record": {
                    "fields": {
                        "idweb": "BOAMP-2027-001",
                        "objet": "Acquisition d'un système IRM",
                        "url_avis": "https://www.boamp.fr/avis/001",
                        "dateparution": "2027-01-02",
                        "descripteur_libelle": "Équipements médicaux",
                        "famille_libelle": "Santé",
                        "nomacheteur": "Hôpital public",
                        "code_departement": "75",
                        "type_avis": "AAPC",
                    }
                }
            }
        ]
    }
    calls = []

    def fake_request(url, *, headers, timeout, max_retries):
        calls.append((url, headers, timeout, max_retries))
        return json.dumps(payload).encode("utf-8")

    monkeypatch.setattr("src.sources.boamp.request_bytes", fake_request)

    records = fetch_boamp_records("IRM", limit=10)

    assert len(records) == 1
    assert records[0]["source"] == "BOAMP"
    assert records[0]["source_id"] == "BOAMP-2027-001"
    assert records[0]["title"] == "Acquisition d'un système IRM"
    assert records[0]["metadata"]["buyer"] == "Hôpital public"
    assert "Équipements médicaux" in records[0]["text"]
    assert "where=" in calls[0][0]
    assert calls[0][2:] == (30.0, 2)


@pytest.mark.parametrize(("query", "limit", "message"), [
    ("", 10, "query"),
    ("IRM", 0, "limit"),
])
def test_fetch_boamp_records_validates_arguments(query, limit, message) -> None:
    with pytest.raises(ValueError, match=message):
        fetch_boamp_records(query, limit=limit)
