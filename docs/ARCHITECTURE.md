# Architecture

## Vue d'ensemble

```mermaid
flowchart TD
    UI[Streamlit dashboard] --> TRACK[Incremental watch CLI]
    SCHED[GitHub Actions schedule] --> TRACK
    TRACK --> FULL[Unified multi-source feed]
    FULL --> API[PubMed and ClinicalTrials.gov APIs]
    FULL --> RSS[ArXiv, regulators, BOAMP and configured competitors]
    API --> NLP[Deterministic NLP and relevance scoring]
    RSS --> NLP
    NLP --> LINK[Candidate cross-source linking]
    LINK --> STORE[(SQLite watch store)]
    STORE --> JSON[JSON change report]
    STORE --> UI
    UI --> FEEDBACK[(SQLite human feedback)]
    FEEDBACK --> EXPORT[Local relevance JSONL]\n    EXPORT --> SPLITREL[Leakage-aware relevance splits]\n    SPLITREL --> RELMODEL[Experimental relevance model]
    JSON --> ART[GitHub Actions artifact]
    CORPUS[Reviewed annotation corpus] --> SPLIT[Leakage-aware split]
    SPLIT --> TOPIC[Naive Bayes topic model]
    SPLIT --> NER[spaCy NER model]
    BRAT[FRASIMED ZIP] --> IMPORT[Non-destructive BRAT importer]
    IMPORT --> REVIEW[Manual mapping and adjudication]
    REVIEW --> CORPUS
```

## Modules

| Module | Responsibility |
|---|---|
| `src/sources/http.py` | HTTPS-only requests, retry/backoff, redirect downgrade protection |
| `src/sources/pubmed.py` | PubMed E-utilities metadata and abstract retrieval |
| `src/sources/clinicaltrials.py` | ClinicalTrials.gov API v2 client |
| `src/sources/rss.py` | RSS/Atom normalization for public feeds |
| `src/sources/watch_store.py` | SQLite persistence and new/updated/unchanged detection |
| `scripts/full_medical_watch.py` | Unified API + RSS collection and source health |
| `src/nlp/pipeline.py` | Deterministic lexicon-based entity/topic analysis |
| `src/nlp/study_design.py` | Explainable study-design classification from publication metadata and text |
| `src/core/record_linking.py` | Candidate links between records sharing explicit medical concepts and lexical terms |
| `src/nlp/topic_model.py` | Experimental multi-label Naive Bayes classifier |
| `src/nlp/ner_training.py` | Optional spaCy NER training pipeline |
| `src/nlp/frasimed.py` | Provenance-preserving BRAT importer |
| `dashboard.py` | Filtering, source health, record details, analytics charts and CSV export |
| `src/reporting/watch_analytics.py` | Source-specific monthly trends and distribution summaries |
| `src/nlp/feedback.py` | Local human relevance labels and provenance-preserving JSONL export |\n| `src/nlp/relevance.py` | Human-label split validation and experimental multinomial Naive Bayes relevance model |

## Data flow

1. Structured APIs and RSS sources are queried independently.
2. Each item is normalized to a source ID, title, date, summary and URL.
3. NLP and source-specific heuristics assign triage scores and explanations; scientific records receive a study-design label where evidence is explicit.
4. Candidate cross-source links are created only when medical concept IDs and text terms overlap; they are descriptive links, not clinical relations.
5. Human relevance labels are stored separately from source records and exported locally for future evaluation.\n6. A relevance baseline can be trained only on explicitly split human-reviewed examples; metrics are reported on the held-out test split.
4. SQLite compares the current record hash with the last stored version.
5. The report lists new, updated and unchanged items and source errors.
6. Dashboard and GitHub artifact expose the same report.

## Separation of concerns

The deterministic lexicon pipeline is the production fallback and does not
require trained weights. The experimental ML models are separate and only accept
explicit train/test splits whose records are marked adjudicated. FRASIMED source
labels are not collapsed into project concepts without reviewed mappings.
