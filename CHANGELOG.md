# Changelog

## [Unreleased]

### Changed
- Gate every GitHub Actions workflow behind the ENABLE_GITHUB_ACTIONS=true repository variable.
- Document the automation activation switch and contribution/security procedures.


All notable changes to this project are documented here.

The format follows Keep a Changelog and the project uses Semantic Versioning.

## [0.1.0] - 2027-01-01

### Added
- Multi-source medical watch using PubMed, ClinicalTrials.gov, ArXiv and configured RSS feeds.
- Incremental SQLite tracking for new, updated and unchanged records.
- Streamlit dashboard with source health, filtering and CSV export.
- Experimental multi-label topic classifier and spaCy NER training pipeline.
- Leakage-aware corpus splitting and provenance-preserving FRASIMED BRAT importer.
- Docker deployment, CI, security scans, Dependabot and MkDocs documentation.

### Security
- HTTPS-only HTTP connector with downgrade redirect protection.
- Defused XML parsing for PubMed responses.
- Data hygiene rules for raw corpora, clinical imaging, databases and generated models.
