# Experimental trainable topic classifier

The project now includes an optional, dependency-free multi-label text classifier:
one-vs-rest Multinomial Naive Bayes. It is separate from the existing deterministic
lexicon pipeline.

## Corpus requirements

The training JSONL must use the existing annotation structure and explicit split
metadata. Generate leakage-aware assignments with
`python scripts/split_corpus.py corpus.jsonl --output corpus-split.jsonl`. Every record assigned to a split must have a stable `doc_id`. Keep all
passages from one source document in one split. The corpus validator rejects document
or identical-text leakage across train, validation and test.

At minimum, provide non-empty `train` and `test` splits. The model is fitted only
on `train`; final metrics are calculated only on `test`. All records in both
splits must have `review_status: "adjudicated"`; unreviewed projected or synthetic
annotations are rejected. The current synthetic
demonstration corpus has no split metadata and must not be used to claim model
performance.

## Train

```bash
python scripts/train_topic_model.py path/to/annotated-corpus.jsonl \
  --output models/medical-topic-naive-bayes.json
```

The model is serialized as JSON and can be loaded with:

```python
from src.nlp.topic_model import TopicNaiveBayes

model = TopicNaiveBayes.load("models/medical-topic-naive-bayes.json")
scores = model.predict_scores("Glioblastoma MRI segmentation study")
topics = model.predict_topics("Glioblastoma MRI segmentation study")
```

## Interpretation

The output scores are model ranking scores, not calibrated probabilities. Report
micro and per-topic precision, recall and F1 on the held-out test split. Small,
synthetic, single-source or weakly annotated corpora are not sufficient for a
generalizable medical NLP claim. Review the corpus provenance, licensing, language
coverage, class balance and annotation agreement before training. This classifier
does not extract entities, relations, negation, temporality or clinical context and
must not be used for diagnosis or treatment decisions.
