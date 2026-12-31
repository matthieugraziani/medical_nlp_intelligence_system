"""Inspect a FRASIMED ZIP archive without extracting or modifying its contents."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

FRASIMED_DOI = "10.5281/zenodo.8355629"
FRASIMED_URL = "https://zenodo.org/records/8355629"
EXPECTED_LICENSE = "CC-BY-4.0"


def sha256_file(path: Path) -> str:
    """Return the SHA-256 checksum of a file using bounded memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit_archive(path: str | Path) -> dict[str, Any]:
    """Report archive integrity and layout; never extract archive members."""
    archive_path = Path(path)
    report: dict[str, Any] = {
        "source": "FRASIMED",
        "doi": FRASIMED_DOI,
        "source_url": FRASIMED_URL,
        "expected_license": EXPECTED_LICENSE,
        "archive": str(archive_path),
        "valid_zip": False,
        "sha256": None,
        "entry_count": 0,
        "total_uncompressed_bytes": 0,
        "file_types": {},
        "entries": [],
        "integrity_error": None,
        "warnings": [
            "This tool audits archive structure only; it does not validate annotation "
            "semantics, redistribution rights of individual upstream components, or "
            "clinical validity.",
            "Do not commit the source archive or clinical text to this repository.",
        ],
    }

    if not archive_path.is_file():
        report["integrity_error"] = f"Archive not found: {archive_path}"
        return report

    report["sha256"] = sha256_file(archive_path)
    try:
        with zipfile.ZipFile(archive_path) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                report["integrity_error"] = f"CRC check failed for member: {bad_member}"
                return report

            members = [item for item in archive.infolist() if not item.is_dir()]
            extensions = Counter(
                Path(item.filename).suffix.lower() or "[no extension]" for item in members
            )
            report.update(
                {
                    "valid_zip": True,
                    "entry_count": len(members),
                    "total_uncompressed_bytes": sum(item.file_size for item in members),
                    "file_types": dict(sorted(extensions.items())),
                    "entries": [
                        {
                            "path": item.filename,
                            "size_bytes": item.file_size,
                            "compressed_bytes": item.compress_size,
                            "encrypted": bool(item.flag_bits & 0x1),
                        }
                        for item in members
                    ],
                }
            )
            if any(item.flag_bits & 0x1 for item in members):
                report["warnings"].append(
                    "Some archive members are encrypted and cannot be inspected."
                )
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        report["integrity_error"] = f"{type(exc).__name__}: {exc}"

    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Path to the downloaded FRASIMED ZIP archive.")
    parser.add_argument(
        "--output",
        help="Optional path for the JSON report (stdout is used when omitted).",
    )
    args = parser.parse_args()

    report = audit_archive(args.archive)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if report["valid_zip"] else 1


if __name__ == "__main__":
    sys.exit(main())
