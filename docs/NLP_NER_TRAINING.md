# Experimental trainable medical NER

The repository includes an optional spaCy NER training pipeline that learns the
existing concept IDs from character-span annotations. It is separate from the
deterministic lexicon extractor and requires the optional dependency:

```bash
pip install -r requirements-ml.txt
```

## Corpus requirements

The JSONL corpus must pass `scripts/validate_corpus.py` and contain explicit,
non-empty `train` and `test` splits. Create group-safe assignments with
`python scripts/split_corpus.py corpus.jsonl --output corpus-split.jsonl` before training. Every split-assigned record needs a stable
`doc_id`; all passages from one source document must remain in the same split.
The validator rejects document and identical-text leakage across splits.

Only labels present in the training split are learned. The test split is held out
until final evaluation. All train/test records must be marked `review_status:
"adjudicated"` after manual review; the trainer rejects unreviewed records. Do not use the six-row synthetic demo corpus as a training
or performance dataset.

## Train

```bash
python scripts/train_ner_model.py path/to/annotated-corpus.jsonl \
  --output models/medical-ner --epochs 20 --seed 42
```

The output is a standard spaCy pipeline and can be loaded with `spacy.load`.

## Limitations

This is an experimental baseline. Report exact concept-and-span precision, recall
and F1 on held-out documents, and include corpus provenance, licensing, language
coverage, class balance and annotation agreement. A small or synthetic corpus
cannot establish generalizable medical performance. The model does not represent
negation, temporality, experiencer, relations or clinical context and is not a
diagnostic or decision-support device.
