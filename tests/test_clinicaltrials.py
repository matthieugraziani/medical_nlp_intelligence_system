"""Offline tests for ClinicalTrials.gov API v2 normalization."""

import pytest

from src.sources.clinicaltrials import ClinicalTrialsClient


STUDY = {
    "protocolSection": {
        "identificationModule": {
            "nctId": "NCT01234567",
            "briefTitle": "A synthetic oncology study",
        },
        "statusModule": {
            "overallStatus": "RECRUITING",
            "startDateStruct": {"date": "2025-01"},
            "completionDateStruct": {"date": "2027-06"},
        },
        "conditionsModule": {"conditions": ["Glioblastoma", "Brain tumor"]},
        "armsInterventionsModule": {
            "interventions": [{"name": "MRI-guided radiotherapy"}]
        },
        "designModule": {"phases": ["PHASE2"]},
        "sponsorCollaboratorsModule": {
            "leadSponsor": {"name": "Example University"}
        },
    }
}


def test_search_normalizes_and_deduplicates_studies(monkeypatch) -> None:
    client = ClinicalTrialsClient()
    calls = []

    def fake_fetch(params):
        calls.append(params)
        return {"studies": [STUDY, STUDY, {"protocolSection": {}}]}

    monkeypatch.setattr(client, "_fetch_json", fake_fetch)
    records = client.search("glioblastoma", page_size=10)

    assert len(records) == 1
    record = records[0]
    assert record.nct_id == "NCT01234567"
    assert record.title == "A synthetic oncology study"
    assert record.status == "RECRUITING"
    assert record.conditions == ("Glioblastoma", "Brain tumor")
    assert record.interventions == ("MRI-guided radiotherapy",)
    assert record.phases == ("PHASE2",)
    assert record.sponsor == "Example University"
    assert record.start_date == "2025-01"
    assert record.to_dict()["conditions"] == ["Glioblastoma", "Brain tumor"]
    assert calls[0]["query.term"] == "glioblastoma"
    assert calls[0]["pageSize"] == "10"


def test_search_rejects_empty_query() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        ClinicalTrialsClient().search("  ")


def test_search_rejects_invalid_page_size() -> None:
    with pytest.raises(ValueError, match="page_size"):
        ClinicalTrialsClient().search("oncology", page_size=0)


def test_search_handles_empty_results(monkeypatch) -> None:
    client = ClinicalTrialsClient()
    monkeypatch.setattr(client, "_fetch_json", lambda params: {"studies": []})
    assert client.search("no matching study") == []


def test_search_follows_page_tokens_until_max_results(monkeypatch) -> None:
    second_study = {
        "protocolSection": {
            "identificationModule": {
                "nctId": "NCT76543210",
                "briefTitle": "A second synthetic study",
            }
        }
    }
    client = ClinicalTrialsClient()
    responses = iter(
        [
            {"studies": [STUDY], "nextPageToken": "next-page"},
            {"studies": [STUDY, second_study]},
        ]
    )
    calls = []

    def fake_fetch(params):
        calls.append(params)
        return next(responses)

    monkeypatch.setattr(client, "_fetch_json", fake_fetch)
    records = client.search("glioblastoma", page_size=1, max_results=2)

    assert [record.nct_id for record in records] == ["NCT01234567", "NCT76543210"]
    assert calls[0]["pageSize"] == "1"
    assert calls[1]["pageToken"] == "next-page"


def test_search_validates_max_results() -> None:
    with pytest.raises(ValueError, match="max_results"):
        ClinicalTrialsClient().search("oncology", max_results=0)
