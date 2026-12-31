"""Tests for the non-destructive FRASIMED archive audit."""

from __future__ import annotations

import json
import zipfile

from scripts.audit_frasimed_archive import audit_archive, main


def test_audit_reports_archive_layout_and_checksum(tmp_path):
    archive_path = tmp_path / "frasimed.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("case-001.txt", "Texte synthétique.")
        archive.writestr("case-001.ann", "T1\tDisease 0 8\tmaladie")

    report = audit_archive(archive_path)

    assert report["valid_zip"] is True
    assert report["entry_count"] == 2
    assert report["file_types"] == {".ann": 1, ".txt": 1}
    assert len(report["sha256"]) == 64
    assert report["doi"] == "10.5281/zenodo.8355629"
    assert report["expected_license"] == "CC-BY-4.0"


def test_audit_reports_missing_archive(tmp_path):
    report = audit_archive(tmp_path / "missing.zip")

    assert report["valid_zip"] is False
    assert "not found" in report["integrity_error"]


def test_cli_writes_json_report(tmp_path, monkeypatch):
    archive_path = tmp_path / "source.zip"
    report_path = tmp_path / "report.json"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("readme.txt", "metadata")

    monkeypatch.setattr(
        "sys.argv",
        ["audit_frasimed_archive.py", str(archive_path), "--output", str(report_path)],
    )

    assert main() == 0
    assert json.loads(report_path.read_text(encoding="utf-8"))["valid_zip"] is True
