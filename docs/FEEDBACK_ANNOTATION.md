# Revue humaine et corpus de pertinence

## Dans le tableau de bord

Pour une notice sélectionnée, le bloc « Évaluer cette notice » propose trois états :

- **À évaluer** : aucun jugement définitif ; exclu de l'export.
- **Pertinent** : la notice correspond à la question de veille.
- **Non pertinent** : la notice ne répond pas à la question de veille.

Les thématiques détectées par le NLP peuvent être confirmées ou ajustées. Une
note libre est possible pour expliquer la décision, mais elle reste locale et
n'est pas exportée.

**Ne saisissez jamais de donnée patient, de donnée de santé identifiable ou de
texte clinique confidentiel dans les notes.** Les annotations servent à évaluer
la pertinence documentaire, pas à annoter des entités cliniques.

## Export JSONL

Après avoir évalué plusieurs notices, lancez :

```bash
python scripts/export_watch_feedback.py \
  --database data/medical_watch.sqlite3 \
  --output outputs/watch-feedback.jsonl
```

Le fichier contient un exemple par notice définitivement évaluée, avec :
- un identifiant de document stable construit à partir de la source et de son identifiant ;
- la source, l'identifiant et l'URL de provenance ;
- le titre et le texte bibliographique public ;
- le label humain relevant ou not_relevant ;
- les thématiques confirmées ;
- la méthode d'annotation human_review.

Les notes libres et les notices « à évaluer » sont exclues. Le fichier est créé
dans outputs/, ignoré par Git. Ne le versionnez pas sans vérifier les droits
de réutilisation des contenus sources.

## Usage scientifique

Ce corpus peut servir à mesurer la pertinence du classement ou à préparer un
futur classifieur de pertinence après contrôle de la cohérence inter-annotateurs,
du déséquilibre de classes et de la séparation train/validation/test par document.
Il n'est pas directement compatible avec l'entraînement NER : aucune entité ni
offset caractère n'est annoté par cette interface.

Les labels humains eux-mêmes peuvent être subjectifs. Conservez les critères
d'annotation, la requête utilisée et la provenance pour interpréter les résultats.


## Entraîner un classifieur de pertinence expérimental

Après avoir collecté suffisamment d'exemples dans les deux classes :

```bash
python scripts/split_relevance_corpus.py outputs/watch-feedback.jsonl \
  --output outputs/watch-feedback-split.jsonl
python scripts/train_relevance_model.py outputs/watch-feedback-split.jsonl \
  --output models/medical-relevance-naive-bayes.json
```

Le classifieur est un baseline Multinomial Naive Bayes sans dépendance ML
supplémentaire. Il exige des labels humains dans les deux classes, vérifie les
fuites entre splits et publie précision, rappel, F1, accuracy et matrice de
confusion sur le test. Les scores ne sont pas calibrés et ne constituent pas
une validation scientifique ou clinique. Voir [le protocole du modèle](RELEVANCE_MODEL.md).
