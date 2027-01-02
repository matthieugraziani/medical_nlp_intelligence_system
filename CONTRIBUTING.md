# Contributing

Merci de contribuer à Medical NLP Intelligence System. Le projet est un prototype de veille et d'analyse documentaire ; les contributions doivent préserver la traçabilité des sources, la reproductibilité et les limites d'usage médical.

## Environnement de développement

```bash
python -m venv .venv
# Windows : .venv\\Scripts\\activate
# Linux/macOS : source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev,dashboard]"
```

Installer les extras uniquement si nécessaires :

```bash
pip install -e ".[ml]"
pip install -e ".[notifications]"
pip install -e ".[docs]"
```

## Vérifications locales

```bash
ruff check .
python -m compileall -q main.py dashboard.py config scripts src tests
pytest
mkdocs build --strict
```

Les tests doivent rester déterministes et hors réseau. Utiliser des réponses HTTP simulées et des fixtures locales. Ne jamais intégrer de véritables dossiers patients, identifiants, secrets ou données médicales personnelles.

## Données et modèles

- Documenter la source, la licence, la date d'acquisition et la version de tout dataset.
- Conserver la provenance des documents et des annotations.
- Séparer les données de démonstration synthétiques des corpus réels.
- Éviter les fuites entre entraînement, validation et test ; documenter les stratégies de split.
- Publier les métriques par classe et les limites, pas uniquement un score agrégé.
- Ne pas présenter les sorties comme un diagnostic, une recommandation thérapeutique ou une preuve clinique.
- Ne pas versionner de corpus confidentiels, de données de santé personnelles ou de poids de modèles non redistribuables.

## Pull requests

Utiliser une branche dédiée et un titre Conventional Commit. Décrire le problème, la solution, les tests, les changements de données et les limites. Mettre à jour README, documentation et CHANGELOG lorsque nécessaire.
