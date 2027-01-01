# Medical NLP Intelligence System

Plateforme expérimentale de veille scientifique et réglementaire multi-source,
avec suivi incrémental, NLP explicable, premières briques ML entraînables et
tableau de bord Streamlit.

## Fonctionnalités

- Collecte PubMed et ClinicalTrials.gov via API.
- Flux RSS ArXiv, autorités réglementaires et BOAMP.
- Flux concurrents HTTPS configurables par l'opérateur.
- Détection incrémentale des notices nouvelles, modifiées et inchangées avec SQLite.
- Classement lexical explicable et filtres de veille.
- Rapprochement documentaire candidat entre publications et essais partageant des concepts médicaux.
- Classifieur thématique Naive Bayes et pipeline NER spaCy expérimentaux.
- Import BRAT FRASIMED sans perte des IDs ni des annotations sources.
- Dashboard Streamlit avec indicateurs, tendances mensuelles par source et export CSV.
- Interface de revue humaine de la pertinence, export JSONL et classifieur Naive Bayes expérimental entraînable.
- Rapports JSON, notifications facultatives et déploiement Docker.

## Démarrage rapide

```bash
pip install -e ".[dev,dashboard]"
streamlit run dashboard.py
```

Ou avec Docker :

```bash
docker compose up --build
```

Voir [les indicateurs et tendances](ANALYTICS.md), [le guide de revue humaine](FEEDBACK_ANNOTATION.md) et [le classifieur de pertinence](RELEVANCE_MODEL.md).

Voir [l'état global du projet](PROJECT_STATUS.md) pour les prérequis opérationnels restants.\n\n## Limites importantes

Le système est un outil de tri et de veille, pas un dispositif médical. Les scores et liens documentaires
sont heuristiques et les modèles ML expérimentaux. La qualité dépend de la
couverture des sources et d'un corpus annoté, revu et licencié. L'importeur
FRASIMED est testé sur des fixtures BRAT synthétiques ; le ZIP réel doit encore
être audité localement avant de créer des mappings. Voir [Confidentialité](DATA_PRIVACY.md)
et [Sécurité](SECURITY.md).
