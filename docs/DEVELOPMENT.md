# Développement

## Environnement

```bash
python -m venv .venv
# Activez .venv, puis :
python -m pip install --upgrade pip
pip install -e ".[dev,dashboard]"
```

Extras facultatifs :

```bash
pip install -e ".[ml]"             # spaCy NER
pip install -e ".[notifications]" # GPT4All / Slack
pip install -e ".[docs]"          # MkDocs Material
```

## Qualité et tests

```bash
ruff check .
python -m compileall -q main.py dashboard.py config scripts src tests
pytest -q
```

Les tests sont hors réseau et utilisent des réponses simulées ainsi que des
archives BRAT synthétiques. Le workflow ML installe spaCy et exécute en plus le
smoke test d'entraînement NER. La CI construit aussi le package et l'image Docker.

## Commandes CLI

```bash
medical-watch "glioblastoma AND MRI" --retmax 20 --page-size 20 --rss-limit 20
medical-nlp-split-corpus annotated.jsonl --output split.jsonl --seed 42
medical-nlp-train-topic split.jsonl --output models/topic.json
medical-nlp-train-ner split.jsonl --output models/ner
```

Les deux commandes d'entraînement exigent des splits train/test et
`review_status: "adjudicated"` sur chaque notice utilisée.

## Contribution

- Créer une branche dédiée.
- Ajouter des tests hors réseau.
- Ne pas commiter de corpus brut, d'archives, de bases ou de modèles générés.
- Conserver les identifiants et la provenance des corpus externes.
- Ouvrir une PR et attendre les contrôles CI avant fusion.
