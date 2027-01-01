# Politique de données et de confidentialité du dépôt

## Ne jamais versionner

- L'archive source FRASIMED ou toute autre archive de corpus.
- Les textes cliniques bruts, cas cliniques individuels et exports patient-like.
- Les volumes NIfTI / DICOM et autres données d'imagerie.
- Les bases SQLite locales, caches, rapports et exports de collecte.
- Les modèles entraînés et les jeux de données construits localement.
- Les fichiers .env, tokens, identifiants ou secrets.

Les règles .gitignore et .dockerignore bloquent les formats les plus courants.
Elles ne remplacent pas une revue avant commit. Ne pas utiliser la commande
'git add -f' pour contourner ces règles avec des données cliniques.

## FRASIMED

L'importeur lit le ZIP localement sans l'extraire et écrit le JSONL sous
outputs/, qui est ignoré par Git. Il conserve la provenance, les IDs et les
annotations d'origine. Le mapping source reste vide tant que les labels réels
n'ont pas été audités et revus.

## Données de test

Les tests versionnés utilisent des exemples synthétiques. Ne jamais copier un
rapport clinique individuel dans tests/, data/annotations/ ou la documentation.
Si un document est utilisé pour une vérification manuelle locale, conserver les
résultats en dehors du dépôt.

## Contrôle avant publication

1. Vérifier git status --short.
2. Examiner git diff --cached --stat et git diff --cached.
3. Lancer Ruff et les tests.
4. Vérifier qu'aucune archive, base, image médicale ou donnée personnelle n'est
   incluse dans le commit.
5. Conserver les licences et citations des corpus publics utilisés.


## Retours de revue humaine

Les évaluations de pertinence et notes de revue sont stockées dans la base SQLite
locale ignorée par Git. Ne saisissez aucune donnée patient, donnée de santé
identifiable ou information confidentielle dans les notes. L'export JSONL ne
contient pas les notes libres et est écrit sous outputs/, également ignoré.
