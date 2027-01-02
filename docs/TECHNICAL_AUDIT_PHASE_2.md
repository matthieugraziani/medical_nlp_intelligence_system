# Medical NLP Intelligence System — phase 2 technical audit

Date: 2027-01-02
Scope: static review of annotation validation, deterministic concept extraction, relevance classification, corpus splitting, NER training, evaluation metrics, and CI configuration.

## Fixed in this change — annotation validation

The evaluation loader previously accepted any string as a concept/topic label and used `isinstance(value, int)` for character offsets. In Python, booleans are integers, so `true` could pass as offset 1. Duplicate entity annotations were also silently collapsed later by set-based scoring.

The loader now:
- requires a non-empty text field;
- validates concept IDs against the current medical lexicon;
- validates topics against the current topic lexicon;
- requires actual integer offsets (rejecting booleans) and valid source-text spans;
- rejects duplicate entity spans and duplicate topics.

Regression tests cover each rejected input and a valid annotation record.

## Existing strengths confirmed

- The deterministic extractor is explicitly described as lexicon/rule-based, not statistical NER or diagnosis.
- Relevance training requires human-reviewed labels and explicit train/test splits.
- Relevance splitting groups by document ID and identical text to reduce direct leakage.
- NER training requires explicit train/test splits and adjudicated records, and reports exact-span held-out metrics.
- Corpus validation checks known concept/topic IDs, duplicate annotations, offset validity, document leakage and identical-text leakage.
- CI includes tests, compilation, strict documentation build and package distribution checks when enabled.

## Remaining limitations

### Demo data is not a training/evaluation corpus

The checked-in gold demo has six short examples. It is suitable for smoke tests only. It cannot support credible generalization claims, robust class-wise estimates, language-specific performance claims, or clinical validation. No real-world annotated corpus or trained production model is included in the repository tree reviewed.

### Annotation quality and agreement are not measured

The code supports review status and adjudication gates, but no inter-annotator agreement report or adjudication analytics were identified in the reviewed training path. A domain-reviewed annotation protocol and agreement measurements are needed before performance claims.

### Relevance classifier remains a baseline

The implementation is a multinomial Naive Bayes model with relative class scores, fixed thresholding and a held-out test report. Scores are explicitly not calibrated probabilities. There is no demonstrated comparison against TF-IDF/logistic regression, linear SVM, transformer baselines, or source/time-based external validation in the reviewed workflow.

### NER remains experimental and limited

The optional spaCy model learns the supplied concept IDs with a generic `xx` tokenizer. Its evaluation is exact concept-and-span matching. The current pipeline does not represent negation, temporality, experiencer, relations or clinical context; multilingual performance and domain transfer are unproven.

### Evaluation protocol needs dataset provenance

Future published metrics should record corpus version/hash, source, collection period, language, class distribution, split seed, document-group counts, annotation protocol, and model/config version. A time-based or external-source holdout would better test surveillance drift than a random group split alone.

## Validation status

- Static source review completed for the reviewed NLP modules and related tests/docs.
- New validation tests added.
- No medical claims or clinical performance claims are made.
- CI status is not assumed; it must be read from the PR checks after GitHub Actions completes.
