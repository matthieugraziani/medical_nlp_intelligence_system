"""Client for the public ClinicalTrials.gov API v2.

Only publicly available study metadata is retrieved. This module does not assess
trial quality, eligibility, or clinical relevance.
"""

from __future__ import annotations

import json
import urllib.parse
from dataclasses import asdict, dataclass
from typing import Any

from src.sources.http import request_bytes

_BASE_URL = "https://clinicaltrials.gov/api/v2/studies"


@dataclass(frozen=True)
class ClinicalTrial:
    """Normalized public clinical-trial record."""

    nct_id: str
    title: str
    status: str
    conditions: tuple[str, ...]
    interventions: tuple[str, ...]
    phases: tuple[str, ...]
    sponsor: str
    start_date: str
    completion_date: str
    source: str = "ClinicalTrials.gov"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        result = asdict(self)
        for key in ("conditions", "interventions", "phases"):
            result[key] = list(result[key])
        return result


class ClinicalTrialsClient:
    """Search ClinicalTrials.gov API v2 and normalize study metadata."""

    def __init__(self, *, timeout: float = 20.0, max_retries: int = 2) -> None:
        self.timeout = timeout
        self.max_retries = max_retries

    def _fetch_json(self, params: dict[str, str]) -> dict[str, Any]:
        url = _BASE_URL + "?" + urllib.parse.urlencode(params)
        content = request_bytes(
            url,
            headers={"User-Agent": "medical-nlp-intelligence-system"},
            timeout=self.timeout,
            max_retries=self.max_retries,
        )
        return json.loads(content.decode("utf-8"))

    @staticmethod
    def _date(value: Any) -> str:
        if not isinstance(value, dict):
            return ""
        return str(value.get("date", "") or "")

    @classmethod
    def _parse_study(cls, study: dict[str, Any]) -> ClinicalTrial | None:
        protocol = study.get("protocolSection") or {}
        identification = protocol.get("identificationModule") or {}
        nct_id = str(identification.get("nctId", "") or "").strip()
        if not nct_id:
            return None

        status_module = protocol.get("statusModule") or {}
        design = protocol.get("designModule") or {}
        conditions_module = protocol.get("conditionsModule") or {}
        interventions_module = protocol.get("armsInterventionsModule") or {}
        sponsor_module = protocol.get("sponsorCollaboratorsModule") or {}
        start = status_module.get("startDateStruct") or {}
        completion = status_module.get("completionDateStruct") or {}

        interventions = []
        for item in interventions_module.get("interventions") or []:
            name = str(item.get("name", "") or "").strip()
            if name:
                interventions.append(name)

        lead_sponsor = sponsor_module.get("leadSponsor") or {}
        return ClinicalTrial(
            nct_id=nct_id,
            title=str(
                identification.get("briefTitle")
                or identification.get("officialTitle")
                or ""
            ).strip(),
            status=str(status_module.get("overallStatus", "") or ""),
            conditions=tuple(
                str(item).strip()
                for item in (conditions_module.get("conditions") or [])
                if str(item).strip()
            ),
            interventions=tuple(interventions),
            phases=tuple(str(item) for item in (design.get("phases") or [])),
            sponsor=str(lead_sponsor.get("name", "") or ""),
            start_date=cls._date(start),
            completion_date=cls._date(completion),
        )

    def search(
        self,
        query: str,
        *,
        page_size: int = 20,
        max_results: int | None = None,
    ) -> list[ClinicalTrial]:
        """Search studies, following API page tokens up to an optional total limit."""
        if not query.strip():
            raise ValueError("ClinicalTrials.gov query must not be empty")
        if not 1 <= page_size <= 1000:
            raise ValueError("page_size must be between 1 and 1000")
        if max_results is not None and not 1 <= max_results <= 10000:
            raise ValueError("max_results must be between 1 and 10000")

        result_limit = max_results if max_results is not None else page_size
        records: list[ClinicalTrial] = []
        seen_ids: set[str] = set()
        seen_tokens: set[str] = set()
        page_token: str | None = None

        while len(records) < result_limit:
            params = {
                "query.term": query,
                "pageSize": str(page_size),
                "format": "json",
            }
            if page_token:
                params["pageToken"] = page_token
            payload = self._fetch_json(params)

            for study in payload.get("studies") or []:
                record = self._parse_study(study)
                if record and record.nct_id not in seen_ids:
                    records.append(record)
                    seen_ids.add(record.nct_id)
                    if len(records) >= result_limit:
                        break

            next_token = str(payload.get("nextPageToken", "") or "")
            if not next_token or next_token in seen_tokens:
                break
            seen_tokens.add(next_token)
            page_token = next_token

            if max_results is None:
                break

        return records[:result_limit]
