# Classifieur expérimental de pertinence

## Pipeline

1. Annoter des notices dans le dashboard.
2. Exporter les labels définitifs avec le CLI de revue humaine.
3. Créer les splits :

```bash
python scripts/split_relevance_corpus.py outputs/watch-feedback.jsonl \
  --output outputs/watch-feedback-split.jsonl \
  --train-ratio 0.8 --validation-ratio 0.1 --test-ratio 0.1 --seed 42
```

4. Entraîner et évaluer :

```bash
python scripts/train_relevance_model.py outputs/watch-feedback-split.jsonl \
  --output models/medical-relevance-naive-bayes.json
```

Le modèle exige un ensemble d'entraînement contenant les deux classes humaines
(relevant et not_relevant). Les exemples non évalués ne sont pas exportés. Les
splits regroupent les notices par identifiant de document et par texte identique
pour éviter les fuites exactes.

## Modèle

Le baseline est un classifieur multinomial Naive Bayes avec lissage de Laplace.
Il ne nécessite pas scikit-learn. Le modèle sérialisé contient le vocabulaire,
les fréquences et les paramètres.

Les scores renvoyés sont des scores relatifs de classement, pas des probabilités
calibrées. Le seuil par défaut est 0,5 et n'est pas optimisé automatiquement.
Le split validation est réservé à une future sélection du seuil ou à une
comparaison de modèles ; le test reste réservé à l'évaluation finale.

## Métriques

Le rapport de test inclut :
- accuracy ;
- précision, rappel, F1 et support par classe ;
- F1 macro ;
- matrice de confusion.

Ne publiez pas de métriques comme preuve de performance avant d'avoir un corpus
suffisamment large, équilibré, annoté selon des critères stables et séparé sans
fuite. Le baseline est expérimental, spécifique à la requête et à la langue du
corpus ; il n'est pas validé cliniquement.

## Limites

Le modèle ne détermine pas la pertinence pour un patient, ne recommande pas un
traitement et n'évalue pas la qualité des preuves. Il classe uniquement la
pertinence documentaire par rapport aux labels humains. La qualité dépend de la
diversité des sources, de l'équilibre des classes et de la cohérence des
annotations.


## Utiliser le modèle dans le dashboard

Après entraînement, placez le fichier JSON sous
`models/medical-relevance-naive-bayes.json` (ce dossier est ignoré par Git).
Le dashboard le charge automatiquement s'il existe. Un chemin différent peut
être fourni via `MEDICAL_WATCH_RELEVANCE_MODEL`.

Les prédictions apparaissent dans le tableau et les filtres. Elles sont
explicitement marquées expérimentales. Les scores sont relatifs, non calibrés,
et ne remplacent pas la revue humaine.

Pour générer un export indépendant :

```bash
python scripts/predict_watch_relevance.py \
  --database data/medical_watch.sqlite3 \
  --model models/medical-relevance-naive-bayes.json \
  --output outputs/watch-relevance-predictions.jsonl
```
