# Veille médicale incrémentale

Le script `scripts/track_medical_watch.py` exécute la recherche unifiée PubMed +
ClinicalTrials.gov, puis compare les résultats à un historique SQLite local.

## Exécution

```bash
python scripts/track_medical_watch.py "glioblastoma AND MRI"
```

La base est créée dans `data/medical_watch.sqlite3` par défaut. Pour choisir un
emplacement et exporter le rapport :

```bash
python scripts/track_medical_watch.py "glioblastoma AND MRI" \
  --database data/medical_watch.sqlite3 \
  --output outputs/medical-watch-changes.json
```

## Détection

- **new** : identifiant source jamais observé (PMID ou NCT ID).
- **updated** : contenu normalisé différent de la dernière version enregistrée.
- **unchanged** : contenu identique ; seule la date de dernière observation est actualisée.

Les événements retournés ne contiennent que les enregistrements nouveaux ou modifiés.
Les données sont conservées localement dans SQLite ; aucune notification externe n'est
envoyée. La base est un historique technique, pas un dossier médical.

## Limites

La détection compare les champs renvoyés par les connecteurs et le pipeline NLP.
Elle ne garantit pas de récupérer toutes les mises à jour depuis la dernière exécution :
la couverture dépend des limites de recherche et du nombre de résultats demandé.
Les changements d'essais ne seront visibles que si l'essai réapparaît dans les résultats
de la requête. Le contenu PubMed reste limité aux métadonnées et résumés publics.
