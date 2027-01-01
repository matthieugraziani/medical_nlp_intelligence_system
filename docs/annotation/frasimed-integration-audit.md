# FRASIMED integration audit

## Source

- Dataset: FRASIMED — French Annotated Resource with Semantic Information for Medical Entities Detection
- DOI: [10.5281/zenodo.8355629](https://doi.org/10.5281/zenodo.8355629)
- Official record: https://zenodo.org/records/8355629
- Declared licence on the Zenodo record: Creative Commons Attribution 4.0 International (CC BY 4.0)
- Scope reported by the record: 2,051 synthetic French clinical cases and 24,037 entity annotations.
- Subsets: CANTEMIST-FR (1,301 oncology notes) and DISTEMIST-FR (750 clinical cases).

The source record and the associated publication must be cited in any derived dataset or publication. Keep the source archive outside this repository; this project stores audit reports and conversion outputs only when their redistribution is permitted.

## Why integration is staged

The project's current lexicon contains a small set of broad concepts. FRASIMED includes richer disease annotations and external identifiers (including SNOMED-CT and ICD-O links). Collapsing those labels into the current nine concepts would discard information and could create false equivalences.

The archive's exact file layout and annotation serialization must be inspected before implementing a parser. This PR therefore adds a reproducible, non-destructive archive audit rather than guessing that the source uses a particular annotation format.

## Audit the downloaded archive

Download the archive manually from the official Zenodo record after reviewing its current terms. Then run:

```bash
python scripts/audit_frasimed_archive.py /path/to/FRASIMED.zip
# Save a machine-readable report:
python scripts/audit_frasimed_archive.py /path/to/FRASIMED.zip --output frasimed-audit.json
```

The command computes a SHA-256 checksum, checks ZIP CRC integrity, reports file extensions and member sizes, and does not extract or modify files. The JSON report can be retained as a local audit artifact. Do not commit the source archive, source clinical text, or generated patient-like records.

## Mapping policy

The starter mapping is in `data/annotations/frasimed_mapping.json`.

- Preserve each source label and source identifier.
- Add a mapping only after reviewing the actual source schema and the semantic definition.
- Do not use fuzzy matching or infer equivalence from label spelling.
- Keep unmapped entities intact and report them explicitly.
- Keep SNOMED-CT and ICD-O identifiers in source-specific fields; do not overwrite them with project concept IDs.
- Do not treat synthetic cases as real patient records or as evidence of clinical performance.

## Next implementation gate

Before adding a FRASIMED converter, record and review:

1. The archive's exact directory and file layout.
2. The annotation format and offset convention.
3. Whether offsets are character, byte, or token offsets.
4. The source entity types and identifier namespaces.
5. The licence and attribution requirements for each included component.
6. A small, manually inspected conversion fixture with expected offsets and labels.

Only then should a source-specific parser produce an intermediate representation. A later normalizer can map reviewed concepts to the project's ontology while retaining all original source annotations and unmapped labels.

## References

- Zaghir et al. (2024), *FRASIMED: A Clinical French Annotated Resource Produced through Crosslingual BERT-Based Annotation Projection*, LREC-COLING 2024.
- Zenodo record: https://doi.org/10.5281/zenodo.8355629


## BRAT importer

The upstream FRASIMED preparation repository documents paired `.txt` and
`.ann` inputs in BRAT standoff format. The project now provides
`scripts/import_frasimed.py`, which reads those members directly from the ZIP,
preserves every annotation ID and raw record, and applies only exact mappings
explicitly marked as reviewed. It does not extract the archive or commit the
resulting clinical text. See [the importer guide](../FRASIMED_IMPORT.md).
