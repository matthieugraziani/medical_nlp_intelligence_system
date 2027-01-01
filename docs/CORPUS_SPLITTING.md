# Leakage-aware corpus splitting

Use the split utility after annotation and corpus validation. It assigns all passages
from the same `doc_id` to one split and also groups identical text across different
document IDs to prevent exact-text leakage.

```bash
python scripts/split_corpus.py annotated-corpus.jsonl \
  --output annotated-corpus-split.jsonl \
  --train-ratio 0.8 --validation-ratio 0.1 --test-ratio 0.1 --seed 42
```

At least three independent document groups are required so that train, validation
and test are all non-empty. The ratios are applied to groups, so record counts may
not exactly match the requested percentages when documents contain different
numbers of passages. Existing split values are rejected unless
`--overwrite-splits` is explicitly supplied.

Always inspect the output report and run:

```bash
python scripts/validate_corpus.py annotated-corpus-split.jsonl
```

This utility cannot detect semantic near-duplicates or related patient/source
documents unless they share a stable `doc_id`. Source grouping and provenance must
be curated before splitting.
