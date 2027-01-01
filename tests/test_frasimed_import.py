"""Offline tests for BRAT parsing and provenance-preserving FRASIMED import."""

from __future__ import annotations

import zipfile

from src.nlp.frasimed import import_frasimed_archive, parse_brat_annotations


def test_parse_brat_preserves_annotation_ids_and_record_types() -> None:
    annotations = parse_brat_annotations(
        "T1\tMORFOLOGIA_NEOPLASIA 0 12\tGlioblastoma\n"
        "#1\tAnnotatorNotes T1\t8010/3\n"
        "N1\tReference T1 SNOMEDCT:123\n"
        "R1\tRelated Arg1:T1 Arg2:T2\n"
    )

    assert [item["annotation_id"] for item in annotations] == ["T1", "#1", "N1", "R1"]
    assert annotations[0]["source_label"] == "MORFOLOGIA_NEOPLASIA"
    assert annotations[0]["spans"] == [{"start": 0, "end": 12}]
    assert annotations[1]["target_id"] == "T1"
    assert annotations[2]["value"] == "SNOMEDCT:123"
    assert annotations[3]["arguments"] == ["Arg1:T1", "Arg2:T2"]


def test_import_preserves_raw_annotations_and_only_applies_reviewed_mapping(
    tmp_path,
) -> None:
    archive_path = tmp_path / "frasimed.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr(
            "CANTEMIST-FR/case-001.txt",
            "Glioblastoma is a synthetic diagnosis.",
        )
        archive.writestr(
            "CANTEMIST-FR/case-001.ann",
            "T1\tMORFOLOGIA_NEOPLASIA 0 12\tGlioblastoma\n"
            "#1\tAnnotatorNotes T1\t8010/3\n"
            "N1\tReference T1 SNOMEDCT:123\n",
        )

    mapping = {
        "concepts": {
            "MORFOLOGIA_NEOPLASIA": {
                "target_concept_id": "glioblastoma",
                "review_status": "reviewed",
                "identifier_scheme": "ICD-O-3.1",
            }
        },
        "topics": {
            "MORFOLOGIA_NEOPLASIA": {
                "review_status": "reviewed",
                "topics": ["oncology"],
            }
        },
    }
    report = import_frasimed_archive(str(archive_path), mapping)
    record = report["records"][0]

    assert report["documents"] == 1
    assert report["source_annotations"] == 3
    assert report["mapped_entities"] == 1
    assert record["entities"][0]["concept_id"] == "glioblastoma"
    assert record["entities"][0]["source_annotation_id"] == "T1"
    assert record["entities"][0]["source_identifiers"][0]["value"] == "8010/3"
    assert record["entities"][0]["source_identifiers"][0]["scheme"] == "ICD-O-3.1"
    assert record["entities"][0]["source_identifiers"][1]["scheme"] == "SNOMEDCT"
    assert record["topics"] == ["oncology"]
    assert record["source_annotations"][2]["annotation_id"] == "N1"
    assert record["source_metadata"]["doi"] == "10.5281/zenodo.8355629"
    assert len(record["source_metadata"]["text_sha256"]) == 64
    assert len(record["source_metadata"]["annotation_sha256"]) == 64
    assert record["review_status"] == "unreviewed"


def test_import_keeps_unmapped_source_labels_without_collapsing(tmp_path) -> None:
    archive_path = tmp_path / "frasimed.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("DISTEMIST-FR/case-002.txt", "Une maladie rare.")
        archive.writestr(
            "DISTEMIST-FR/case-002.ann",
            "T1\tMALADIE 4 11\tmaladie\n",
        )

    report = import_frasimed_archive(str(archive_path), {"concepts": {}, "topics": {}})
    record = report["records"][0]

    assert record["entities"] == []
    assert record["source_annotations"][0]["source_label"] == "MALADIE"
    assert report["unmapped_labels"] == {"MALADIE": 1}


def test_import_reports_missing_pairs_and_respects_document_limit(tmp_path) -> None:
    archive_path = tmp_path / "frasimed.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for number in range(3):
            archive.writestr(f"CANTEMIST-FR/case-{number}.txt", "Texte synthétique.")
            archive.writestr(f"CANTEMIST-FR/case-{number}.ann", "")
        archive.writestr("DISTEMIST-FR/orphan.ann", "")

    report = import_frasimed_archive(
        str(archive_path),
        {"concepts": {}, "topics": {}},
        max_documents=2,
    )

    assert report["documents"] == 2
    assert any("orphan .ann" in warning for warning in report["warnings"])
