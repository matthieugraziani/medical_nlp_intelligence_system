"""BOAMP public-procurement collector using the official OpenDataSoft API."""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode

from src.sources.http import request_bytes

_API_URL = "https://boamp-datadila.opendatasoft.com/api/explore/v2.1/catalog/datasets/boamp/records"


def fetch_boamp_records(
    query: str,
    *,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Search official BOAMP notices and normalize them to watch records."""
    if not query.strip():
        raise ValueError("BOAMP query cannot be empty")
    if not 1 <= limit <= 1000:
        raise ValueError("BOAMP limit must be between 1 and 1000")

    # OpenDataSoft's search() searches the indexed text of the BOAMP dataset.
    params = urlencode(
        {
            "where": f'search("{query.strip().replace(chr(34), " ")}")',
            "limit": limit,
            "order_by": "dateparution DESC",
            "timezone": "UTC",
            "include_links": "false",
            "include_app_metas": "false",
        }
    )
    payload = request_bytes(
        f"{_API_URL}?{params}",
        headers={"Accept": "application/json", "User-Agent": "medical-nlp-intelligence-system"},
        timeout=30.0,
        max_retries=2,
    )
    response = json.loads(payload.decode("utf-8"))
    results = response.get("results", [])
    if not isinstance(results, list):
        raise RuntimeError("BOAMP API returned an unexpected records structure")

    records: list[dict[str, Any]] = []
    for item in results:
        fields = item.get("record", {}).get("fields", item.get("fields", item))
        if not isinstance(fields, dict):
            continue
        source_id = str(fields.get("idweb") or fields.get("id") or item.get("id") or "").strip()
        title = str(fields.get("objet") or fields.get("descripteur_libelle") or "").strip()
        url = str(fields.get("url_avis") or "").strip()
        if not source_id or not title or not url:
            continue
        details = [
            fields.get("descripteur_libelle"),
            fields.get("famille_libelle"),
            fields.get("nature_libelle"),
            fields.get("type_marche"),
            fields.get("nomacheteur"),
        ]
        text = " | ".join(str(value).strip() for value in details if value)
        records.append(
            {
                "source": "BOAMP",
                "source_id": source_id,
                "title": title,
                "date": str(fields.get("dateparution") or ""),
                "text": text,
                "url": url,
                "metadata": {
                    "dataset": "BOAMP",
                    "api_url": _API_URL,
                    "buyer": fields.get("nomacheteur"),
                    "department": fields.get("code_departement"),
                    "notice_type": fields.get("type_avis"),
                    "nature": fields.get("nature"),
                },
            }
        )
    return records
