# FRASIMED integration audit

## Source and provenance

- Dataset: FRASIMED — French Annotated Resource with Semantic Information for Medical Entities Detection.
- DOI: [10.5281/zenodo.8355629](https://doi.org/10.5281/zenodo.8355629)
- Official record: https://zenodo.org/records/8355629
- Declared licence: Creative Commons Attribution 4.0 International (CC BY 4.0).
- Scope reported by the record: 2,051 synthetic French clinical cases and 24,037 entity annotations.
- Subsets: CANTEMIST-FR (1,301 oncology notes) and DISTEMIST-FR (750 clinical cases).

The source archive must remain outside this repository. Only provenance-preserving
conversion outputs may be retained locally; do not commit source clinical text,
the archive, or generated patient-like records.

## Import status

The upstream FRASIMED preparation project documents paired `.txt` and `.ann`
files in BRAT standoff format. This repository now includes a generic,
non-destructive BRAT importer. It reads ZIP members without extracting them,
preserves original annotation IDs, labels, offsets, mentions, raw lines, notes,
normalizations, relations, attributes and events, and hashes each imported source
file.

**The actual Zenodo ZIP has not yet been inspected in the project's working
environment.** Therefore the exact archive layout, real source labels, offset
conventions and identifier namespaces are not asserted here. Run the audit and
importer against the locally downloaded archive before defining any mappings.

## Audit and import

Download the archive manually from the official Zenodo record, then run:

```bash
python scripts/audit_frasimed_archive.py /path/to/FRASIMED.zip
python scripts/import_frasimed.py /path/to/FRASIMED.zip \
  --mapping data/annotations/frasimed_mapping.json \
  --output outputs/frasimed-import.jsonl
```

The audit checks ZIP CRC integrity, computes a SHA-256 checksum and reports
member extensions and sizes. The importer never extracts or modifies the ZIP.

## Mapping policy

The project's ontology currently contains 17 concepts and five topics. FRASIMED
contains richer source labels and external identifiers, so direct collapse into
the project ontology would lose information or create false equivalences.

- The starter mapping is intentionally empty.
- Preserve every original source label and identifier.
- Map only exact labels explicitly marked `review_status: "reviewed"`.
- Topic mappings use the same explicit review gate.
- Keep SNOMED-CT and ICD-O identifiers in source-specific fields.
- Never use fuzzy matching or infer equivalence from label spelling.
- Discontinuous spans and offsets that do not match the source text remain in
  `source_annotations` and are not converted to project entities.
- Unmapped labels remain available and are counted in the import report.

Every imported record starts with `review_status: "unreviewed"`. Only after manual
review may a record be marked `adjudicated`. Both ML trainers reject train/test
records that are not adjudicated.

## Remaining validation before model training

1. Inspect the archive audit report and real directory layout.
2. Confirm character/byte/token offset semantics against source text.
3. Review all source labels and the meaning of note/normalization records.
4. Verify each identifier namespace (including ICD-O and SNOMED links).
5. Create a small manually checked fixture from the real archive.
6. Populate the mapping JSON only after semantic review.
7. Import locally, inspect unmapped labels, manually adjudicate, then create
   leakage-aware splits by `doc_id`.

## References

- Zaghir et al. (2024), *FRASIMED: A Clinical French Annotated Resource Produced through Crosslingual BERT-Based Annotation Projection*, LREC-COLING 2024.
- Zenodo record: https://doi.org/10.5281/zenodo.8355629
- Upstream BRAT preparation project: https://github.com/JamilProg/crosslingual_bert_annotation_projection

See also [the importer guide](../FRASIMED_IMPORT.md).
