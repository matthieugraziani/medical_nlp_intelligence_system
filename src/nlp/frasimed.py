"""Non-destructive FRASIMED BRAT importer preserving source annotations and IDs."""

from __future__ import annotations

import hashlib
import json
import zipfile
from collections import Counter
from pathlib import PurePosixPath
from typing import Any

from src.nlp.lexicon import MEDICAL_CONCEPTS, TOPIC_TERMS

FRASIMED_DOI = "10.5281/zenodo.8355629"
FRASIMED_LICENSE = "CC-BY-4.0"


def parse_brat_annotations(annotation_text: str) -> list[dict[str, Any]]:
    """Parse BRAT standoff lines while preserving every original ID and raw line."""
    annotations: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(annotation_text.splitlines(), start=1):
        if not raw_line.strip():
            continue
        parts = raw_line.split("\t")
        annotation_id = parts[0]
        record: dict[str, Any] = {
            "annotation_id": annotation_id,
            "line_number": line_number,
            "raw_line": raw_line,
            "kind": "unknown",
        }

        if annotation_id.startswith("T") and len(parts) >= 3:
            descriptor = parts[1].split()
            if len(descriptor) < 3:
                record["parse_error"] = "Text-bound annotation has incomplete offsets."
            else:
                source_label = descriptor[0]
                span_text = " ".join(descriptor[1:])
                spans = []
                for segment in span_text.split(";"):
                    values = segment.split()
                    if len(values) != 2:
                        record["parse_error"] = "Invalid BRAT span segment."
                        spans = []
                        break
                    try:
                        start, end = int(values[0]), int(values[1])
                    except ValueError:
                        record["parse_error"] = "Non-integer BRAT offsets."
                        spans = []
                        break
                    spans.append({"start": start, "end": end})
                record.update(
                    {
                        "kind": "text_bound",
                        "source_label": source_label,
                        "spans": spans,
                        "mention": parts[2],
                    }
                )
        elif annotation_id.startswith("#") and len(parts) >= 3:
            descriptor = parts[1].split(maxsplit=1)
            record.update(
                {
                    "kind": "note",
                    "note_type": descriptor[0] if descriptor else "",
                    "target_id": descriptor[1] if len(descriptor) > 1 else "",
                    "value": parts[2],
                }
            )
        elif annotation_id.startswith(("A", "M")) and len(parts) >= 2:
            descriptor = parts[1].split(maxsplit=2)
            record.update(
                {
                    "kind": "attribute",
                    "attribute_type": descriptor[0] if descriptor else "",
                    "target_id": descriptor[1] if len(descriptor) > 1 else "",
                    "value": descriptor[2] if len(descriptor) > 2 else "",
                }
            )
        elif annotation_id.startswith("N") and len(parts) >= 2:
            descriptor = parts[1].split(maxsplit=2)
            record.update(
                {
                    "kind": "normalization",
                    "normalization_type": descriptor[0] if descriptor else "",
                    "target_id": descriptor[1] if len(descriptor) > 1 else "",
                    "value": descriptor[2] if len(descriptor) > 2 else "",
                }
            )
        elif annotation_id.startswith("R") and len(parts) >= 2:
            descriptor = parts[1].split()
            record.update(
                {
                    "kind": "relation",
                    "relation_type": descriptor[0] if descriptor else "",
                    "arguments": descriptor[1:],
                }
            )
        elif annotation_id.startswith("E") and len(parts) >= 2:
            descriptor = parts[1].split()
            record.update(
                {
                    "kind": "event",
                    "event_type": descriptor[0] if descriptor else "",
                    "arguments": descriptor[1:],
                }
            )
        else:
            record["kind"] = "unparsed"

        annotations.append(record)
    return annotations


def _subset_from_path(path: str) -> str:
    upper = path.upper()
    if "CANTEMIST" in upper:
        return "CANTEMIST-FR"
    if "DISTEMIST" in upper:
        return "DISTEMIST-FR"
    return "unknown"


def _mapped_topics(
    annotations: list[dict[str, Any]],
    mapping: dict[str, Any],
    warnings: list[str],
    document_id: str,
) -> list[str]:
    """Apply exact, explicitly reviewed source-label to topic mappings."""
    result: set[str] = set()
    topic_mapping = mapping.get("topics", {})
    for annotation in annotations:
        if annotation["kind"] != "text_bound":
            continue
        source_label = str(annotation.get("source_label", ""))
        entry = topic_mapping.get(source_label, {})
        if not isinstance(entry, dict) or entry.get("review_status") != "reviewed":
            continue
        mapped_topics = entry.get("topics", [])
        if not isinstance(mapped_topics, list):
            warnings.append(
                f"{document_id}: topic mapping for {source_label!r} must be a list."
            )
            continue
        for topic in mapped_topics:
            if isinstance(topic, str) and topic in TOPIC_TERMS:
                result.add(topic)
            else:
                warnings.append(
                    f"{document_id}: ignored unknown mapped topic {topic!r} "
                    f"for source label {source_label!r}."
                )
    return sorted(result)


def _mapped_entities(
    text: str,
    annotations: list[dict[str, Any]],
    mapping: dict[str, Any],
    warnings: list[str],
    document_id: str,
) -> list[dict[str, Any]]:
    notes_by_target: dict[str, list[dict[str, Any]]] = {}
    for item in annotations:
        if item["kind"] in {"note", "normalization", "attribute"}:
            target = str(item.get("target_id", ""))
            if target:
                notes_by_target.setdefault(target, []).append(item)

    mapped: list[dict[str, Any]] = []
    concept_mapping = mapping.get("concepts", {})
    for annotation in annotations:
        if annotation["kind"] != "text_bound":
            continue
        source_label = str(annotation.get("source_label", ""))
        entry = concept_mapping.get(source_label, {})
        target_concept = entry.get("target_concept_id") if isinstance(entry, dict) else None
        if (
            not isinstance(entry, dict)
            or entry.get("review_status") != "reviewed"
            or not isinstance(target_concept, str)
            or target_concept not in MEDICAL_CONCEPTS
        ):
            continue

        spans = annotation.get("spans", [])
        mention = str(annotation.get("mention", ""))
        if len(spans) != 1:
            warnings.append(
                f"{document_id}: {annotation['annotation_id']} has a discontinuous span; "
                "preserved but not converted to a project entity."
            )
            continue
        start, end = spans[0]["start"], spans[0]["end"]
        if not 0 <= start < end <= len(text) or text[start:end] != mention:
            warnings.append(
                f"{document_id}: {annotation['annotation_id']} offsets do not match "
                "the mention text; preserved but not mapped."
            )
            continue

        identifier_scheme = str(entry.get("identifier_scheme", "source_note"))
        source_identifiers = []
        for note in notes_by_target.get(annotation["annotation_id"], []):
            value = str(note.get("value", ""))
            if not value:
                continue
            if note["kind"] == "normalization" and ":" in value:
                scheme = value.split(":", 1)[0]
            elif note["kind"] == "note":
                scheme = identifier_scheme
            else:
                scheme = str(
                    note.get("attribute_type")
                    or note.get("note_type")
                    or "source_annotation"
                )
            source_identifiers.append(
                {
                    "scheme": scheme,
                    "value": value,
                    "annotation_id": note["annotation_id"],
                }
            )
        mapped.append(
            {
                "concept_id": target_concept,
                "start": start,
                "end": end,
                "source_annotation_id": annotation["annotation_id"],
                "source_label": source_label,
                "source_identifiers": source_identifiers,
            }
        )
    return mapped


def import_frasimed_archive(
    archive_path: str,
    mapping: dict[str, Any] | None = None,
    *,
    max_documents: int | None = None,
) -> dict[str, Any]:
    """Read paired .txt/.ann members from ZIP without extracting or modifying them."""
    if max_documents is not None and max_documents < 1:
        raise ValueError("max_documents must be positive")

    active_mapping = mapping or {}
    records: list[dict[str, Any]] = []
    warnings: list[str] = []
    annotation_count = 0
    mapped_count = 0
    unmapped_labels: Counter[str] = Counter()

    with zipfile.ZipFile(archive_path) as archive:
        members = {
            PurePosixPath(item.filename).as_posix(): item
            for item in archive.infolist()
            if not item.is_dir()
        }
        text_paths = sorted(
            path for path in members if PurePosixPath(path).suffix.lower() == ".txt"
        )
        paired_ann_paths = {
            str(PurePosixPath(path).with_suffix(".ann"))
            for path in text_paths
            if str(PurePosixPath(path).with_suffix(".ann")) in members
        }

        for text_path in text_paths:
            if max_documents is not None and len(records) >= max_documents:
                break
            ann_path = str(PurePosixPath(text_path).with_suffix(".ann"))
            if ann_path not in members:
                warnings.append(f"{text_path}: matching .ann file not found.")
                continue
            try:
                text_bytes = archive.read(text_path)
                ann_bytes = archive.read(ann_path)
                text = text_bytes.decode("utf-8-sig")
                ann_text = ann_bytes.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                warnings.append(f"{text_path}: UTF-8 decoding failed: {exc}")
                continue

            annotations = parse_brat_annotations(ann_text)
            document_id = str(PurePosixPath(text_path).with_suffix(""))
            subset = _subset_from_path(text_path)
            record_warnings: list[str] = []
            entities = _mapped_entities(
                text,
                annotations,
                active_mapping,
                record_warnings,
                document_id,
            )
            warnings.extend(record_warnings)

            text_bound = [
                item for item in annotations if item["kind"] == "text_bound"
            ]
            annotation_count += len(annotations)
            mapped_count += len(entities)
            for item in text_bound:
                if not any(
                    entity["source_annotation_id"] == item["annotation_id"]
                    for entity in entities
                ):
                    unmapped_labels[str(item.get("source_label", "[unknown]"))] += 1

            source_identifiers = [
                {
                    "target_id": item.get("target_id"),
                    "annotation_id": item["annotation_id"],
                    "scheme": (
                        str(item.get("value", "")).split(":", 1)[0]
                        if item["kind"] == "normalization"
                        and ":" in str(item.get("value", ""))
                        else str(
                            item.get("note_type")
                            or item.get("normalization_type")
                            or item.get("attribute_type")
                            or "source_annotation"
                        )
                    ),
                    "value": item.get("value", ""),
                    "kind": item["kind"],
                }
                for item in annotations
                if item["kind"] in {"note", "normalization", "attribute"}
            ]
            records.append(
                {
                    "text": text,
                    "entities": entities,
                    "topics": _mapped_topics(
                        annotations,
                        active_mapping,
                        warnings,
                        document_id,
                    ),
                    "language": "fr",
                    "review_status": "unreviewed",
                    "doc_id": f"FRASIMED:{document_id}",
                    "source_dataset": "FRASIMED",
                    "source_subset": subset,
                    "source_document_id": document_id,
                    "source_annotations": annotations,
                    "source_identifiers": source_identifiers,
                    "source_metadata": {
                        "doi": FRASIMED_DOI,
                        "license": FRASIMED_LICENSE,
                        "text_member": text_path,
                        "annotation_member": ann_path,
                        "text_sha256": hashlib.sha256(text_bytes).hexdigest(),
                        "annotation_sha256": hashlib.sha256(ann_bytes).hexdigest(),
                    },
                }
            )

        for path in sorted(members):
            if PurePosixPath(path).suffix.lower() == ".ann" and path not in paired_ann_paths:
                warnings.append(f"{path}: orphan .ann file has no matching .txt file.")

    return {
        "source": "FRASIMED",
        "doi": FRASIMED_DOI,
        "license": FRASIMED_LICENSE,
        "documents": len(records),
        "source_annotations": annotation_count,
        "mapped_entities": mapped_count,
        "unmapped_labels": dict(sorted(unmapped_labels.items())),
        "records": records,
        "warnings": warnings,
        "mapping_policy": "Exact reviewed mappings only; all original annotations and IDs are preserved.",
    }


def load_mapping(path: str) -> dict[str, Any]:
    """Load the reviewed FRASIMED mapping file."""
    with open(path, encoding="utf-8") as stream:
        payload = json.load(stream)
    if not isinstance(payload, dict):
        raise ValueError("FRASIMED mapping must be a JSON object")
    if not isinstance(payload.get("concepts", {}), dict):
        raise ValueError("FRASIMED concepts mapping must be a JSON object")
    if not isinstance(payload.get("topics", {}), dict):
        raise ValueError("FRASIMED topics mapping must be a JSON object")
    return payload
