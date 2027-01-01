"""Tests for the local medical document analysis CLI."""

import json

from scripts.analyze_medical_document import analyze_file, main


def test_analyze_file_returns_mentions_and_topics(tmp_path) -> None:
    document = tmp_path / "sample.txt"
    document.write_text(
        "Le néphroblastome est une tumeur rénale. Une IRM est réalisée.",
        encoding="utf-8",
    )

    report = analyze_file(document)

    assert report["source_file"] == "sample.txt"
    assert report["character_count"] > 0
    assert {item["concept_id"] for item in report["mentions"]} >= {
        "nephroblastoma",
        "renal_tumor",
        "magnetic_resonance_imaging",
    }
    assert "oncology" in {item["topic"] for item in report["topics"]}
    assert report["limitations"]


def test_cli_writes_json_output(tmp_path, monkeypatch) -> None:
    document = tmp_path / "sample.txt"
    output = tmp_path / "result.json"
    document.write_text("Le néphroblastome est une tumeur rénale.", encoding="utf-8")
    monkeypatch.setattr(
        "sys.argv",
        ["analyze_medical_document.py", str(document), "--output", str(output)],
    )

    assert main() == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["source_file"] == "sample.txt"


def test_cli_returns_error_for_missing_input(tmp_path, monkeypatch) -> None:
    missing = tmp_path / "missing.txt"
    monkeypatch.setattr(
        "sys.argv", ["analyze_medical_document.py", str(missing)]
    )

    assert main() == 2
