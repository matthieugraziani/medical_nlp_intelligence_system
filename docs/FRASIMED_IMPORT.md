# Import FRASIMED

FRASIMED is distributed as paired French `.txt` documents and BRAT standoff
`.ann` annotations. The upstream project documents this input format. The
importer reads ZIP members directly and never extracts or modifies the archive.

## Import

Download the official archive from the
[Zenodo record](https://doi.org/10.5281/zenodo.8355629), then run locally:

```bash
python scripts/audit_frasimed_archive.py /path/to/FRASIMED.zip
python scripts/import_frasimed.py /path/to/FRASIMED.zip \
  --mapping data/annotations/frasimed_mapping.json \
  --output outputs/frasimed-import.jsonl
```

The importer preserves each BRAT annotation ID, source label, offsets, mention,
raw line, relation, attribute, note and normalization record. It also retains
source identifiers and the relative document path. The source archive and
generated clinical text are not committed to Git.

## Mapping policy

Only exact source-label mappings with `review_status: "reviewed"` and a target
concept present in the project ontology are converted to project entities.
Unknown or unmapped labels remain in `source_annotations` and are counted in
`unmapped_labels`. No fuzzy matching or automatic SNOMED-CT / ICD-O collapse
is performed. A mapped record remains `review_status: "unreviewed"` until the
project's own manual review process marks it adjudicated.

Topic mappings use the same explicit review gate: each source label can map to a
list of project topic labels only when its mapping entry has
`review_status: "reviewed"`. Unknown topic IDs are ignored with a warning.

Topic mappings use the same explicit review gate: each source label can map to a
list of project topic labels only when its mapping entry has
`review_status: "reviewed"`. Unknown topic IDs are ignored with a warning.

Normalization identifiers with an explicit namespace prefix retain that prefix
(e.g. `SNOMEDCT`); free-text notes use the identifier scheme only when that
scheme is explicitly declared in the reviewed mapping.

The default mapping is intentionally empty. Do not populate it until the
archive's actual labels, note semantics, offset convention and identifier
namespaces have been inspected. In particular, do not infer that every
`AnnotatorNotes` value is an ICD-O or SNOMED code.

## Training gate

After import, inspect the report and manually review the labels and offsets.
Set `review_status: "adjudicated"` only after this review, then create
train/validation/test splits by `doc_id`. Both ML trainers reject records that
are not adjudicated. The training
CLIs require explicit splits and adjudicated records; the raw import is not
directly accepted as a training corpus.

## Provenance

- Dataset: FRASIMED, DOI 10.5281/zenodo.8355629.
- Declared licence: CC BY 4.0.
- Cite Zaghir et al., LREC-COLING 2024, pages 7450–7460.
