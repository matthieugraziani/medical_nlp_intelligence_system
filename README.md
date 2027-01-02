# Medical NLP Intelligence System

Prototype de veille automatisée sur la littérature scientifique, les essais cliniques,
les marchés publics et les informations réglementaires liées à l'IA médicale.

> **Périmètre actuel :** collecte multi-source RSS/API, veille incrémentale SQLite, classement
> heuristique explicable, tableau de bord Streamlit, génération de rapports, NLP lexical et
> premières briques ML expérimentales (Naive Bayes multi-label et NER spaCy entraînable).
> Ces modèles ne sont pas validés cliniquement ; aucune relation clinique, causale ou thérapeutique n'est inférée. Les liens
> documentaires entre sources sont des rapprochements lexicaux candidats, à vérifier.
> Les résultats sont exploratoires et ne doivent jamais guider seuls une décision clinique,
> réglementaire ou de sécurité.

---

## Arborescence

```text
medical_nlp_intelligence_system/
├── dashboard.py                 # Tableau de bord Streamlit
├── main.py                      # Orchestrateur PDF et scheduler
├── pyproject.toml               # Package Python, extras et commandes CLI
├── requirements*.txt            # Dépendances par profil
├── Dockerfile                   # Image du tableau de bord
├── docker-compose.yml            # Volumes persistants et port 8501
├── config/                      # Sources RSS, mots-clés et paramètres
├── data/annotations/            # Schéma, corpus de démonstration et mapping
├── docs/                        # Guides NLP, veille, annotation et déploiement
├── scripts/                     # Collecte, validation, entraînement et analyse
├── src/
│   ├── agents/                  # Agents technologique, réglementaire et public
│   ├── core/                    # Paramètres, scoring, utilitaires et logs
│   ├── nlp/                     # Lexique, évaluation, topic ML et NER spaCy
│   ├── notifications/           # E-mail et Slack optionnels
│   ├── reporting/               # Génération PDF
│   └── sources/                 # PubMed, essais, RSS, HTTP et SQLite
├── tests/                       # Tests unitaires et d'intégration hors réseau
└── .github/workflows/           # CI, veille quotidienne, ML et Docker
```

## Installation

Installation recommandée en mode éditable avec les extras :

```bash
python -m venv .venv
# Windows : .venv\\Scripts\\activate
# Linux/macOS : source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev,dashboard]"
# Optionnel : entraînement NER spaCy
pip install -e ".[ml]"
# Optionnel : intégrations GPT4All et Slack
pip install -e ".[notifications]"
cp .env.example .env
```

Les fichiers `requirements*.txt` restent disponibles pour les installations sans extras.

## Usage

```bash
# Lancement immédiat
python main.py --now

# Tableau de bord interactif multi-source
streamlit run dashboard.py

# Ou via Docker
docker compose up --build

# Mode scheduler (selon SCHEDULE_DAY / SCHEDULE_TIME dans .env)
python main.py

# Contrôles qualité et tests
ruff check .
pytest -v
```

---

## Première brique NLP

Le module `src.nlp` fournit une API réutilisable sans téléchargement de modèle :

```python
from src.nlp import MedicalNLP

pipeline = MedicalNLP()
result = pipeline.analyze(
    "Clinical trial on glioblastoma using MRI segmentation."
)

for mention in result.mentions:
    print(mention.concept_id, mention.text, mention.start, mention.end)

for topic in result.topics:
    print(topic.topic, topic.matches, topic.score)
```

L'extraction actuelle repose sur un petit lexique bilingue anglais/français et conserve
les offsets dans le texte original. La classification renvoie des indices lexicaux et un
score heuristique (pas une probabilité). Le vocabulaire doit être enrichi et évalué sur un
corpus annoté avant tout usage de recherche avancée ou de production.

### Évaluer le pipeline

Un petit jeu de démonstration permet de vérifier le format et le calcul des métriques :

```bash
python scripts/evaluate_nlp.py
# Ou avec votre propre corpus JSONL :
python scripts/evaluate_nlp.py chemin/vers/annotations.jsonl
```

Chaque ligne JSONL contient `text`, `entities` (avec `concept_id`, `start`, `end`
en offsets caractères) et `topics` (liste multi-label). Le rapport fournit précision,
rappel et F1 pour les entités en correspondance exacte, ainsi que les métriques micro,
macro et par thème. Le jeu fourni est synthétique et sert uniquement à tester l'outillage :
ses scores ne constituent pas une mesure de performance médicale réelle.

## Variables d'environnement

| Variable        | Défaut              | Description                    |
|-----------------|---------------------|--------------------------------|
| SMTP_EMAIL      | —                   | Adresse expéditeur             |
| SMTP_PASSWORD   | —                   | Mot de passe SMTP              |
| SMTP_SERVER     | smtp.gmail.com      | Serveur SMTP                   |
| SMTP_PORT       | 587                 | Port SMTP                      |
| EMAIL_RECEIVER  | —                   | Destinataire du rapport        |
| SLACK_TOKEN     | —                   | Token bot Slack (optionnel)    |
| SLACK_CHANNEL   | #general            | Canal Slack cible              |
| SCHEDULE_DAY    | monday              | Jour de lancement automatique  |
| SCHEDULE_TIME   | 09:00               | Heure de lancement automatique |
| GPT4ALL_MODEL   | —                   | Modèle GPT4All (optionnel)     |
| GPT4ALL_PATH    | —                   | Chemin vers le modèle          |
| MARKETWATCH_FEEDS | []                | Tableau JSON de flux RSS HTTPS concurrents vérifiés |

---

## Dépendances entre modules

```
main.py
 ├── src/core/settings.py    ← singleton partagé par tous
 ├── src/core/logger.py      ← factory de logger
 ├── src/agents/             ← utilisent core/ + config/
 ├── src/reporting/          ← utilise core/ + config/
 └── src/notifications/      ← utilise core/settings uniquement
```


## État du projet

- Les packages exposent explicitement leurs points d'entrée via `__init__.py`.
- Le scoring réglementaire dépend du contenu détecté et non de l'autorité émettrice.
- MarketWatch n'exporte plus de concurrents fictifs : il retourne un jeu vide tant qu'une source vérifiable n'est pas branchée.
- La CI GitHub exécute Ruff, la compilation Python et les tests Pytest.

Le moteur NLP est volontairement incrémental : après cette première infrastructure
d'évaluation, il faudra constituer un corpus médical représentatif, documenter les règles
d'annotation et mesurer les performances sur des données séparées avant d'ajouter des modèles
spécialisés (NER et classification), puis l'extraction de relations et la recherche sémantique.


## Construire un corpus médical annoté

Avant d'entraîner un modèle NER, le projet définit un protocole d'annotation reproductible :

- Guide : [docs/annotation/medical-corpus-annotation-guidelines.md](docs/annotation/medical-corpus-annotation-guidelines.md)
- Schéma JSON Schema : [data/annotations/schema.json](data/annotations/schema.json)

Le protocole précise les concepts actuellement supportés, les règles de délimitation des entités, les thèmes multi-label, la gestion des offsets, la double annotation et l'adjudication, ainsi que la séparation des données par document/source pour limiter les fuites entre train, validation et test.

Le corpus de démonstration reste synthétique. Aucun corpus clinique réel n'est ajouté automatiquement : chaque source doit être vérifiée quant à sa licence, sa provenance, ses conditions de redistribution et la présence éventuelle de données sensibles avant intégration.


### Contrôler un corpus avant évaluation

Avant d'évaluer ou d'entraîner un modèle, exécutez le contrôle qualité :

```bash
python scripts/validate_corpus.py
# Ou sur un corpus annoté :
python scripts/validate_corpus.py chemin/vers/corpus.jsonl
```

Le validateur vérifie les identifiants d'entités et de thèmes connus, les offsets, les champs de métadonnées, les annotations dupliquées et les textes identiques entre splits. Il bloque aussi un document (`doc_id`) affecté à plusieurs splits. Les avertissements de doublons doivent être examinés avant toute utilisation. Ce contrôle ne remplace ni une revue humaine des annotations, ni une vérification des licences et de la provenance.


## Audit d'intégration FRASIMED

Le projet prépare l'intégration du corpus français [FRASIMED](https://doi.org/10.5281/zenodo.8355629).
L'archive officielle décrit 2 051 cas cliniques synthétiques et 24 037 annotations d'entités.
Le registre Zenodo indique une licence CC BY 4.0 ; consultez toujours les conditions et
l'attribution à respecter avant toute redistribution.

Avant de développer un convertisseur, inspectez l'archive sans l'extraire :

```bash
python scripts/audit_frasimed_archive.py /chemin/FRASIMED.zip
python scripts/audit_frasimed_archive.py /chemin/FRASIMED.zip --output frasimed-audit.json
```

Le rapport fournit le SHA-256, vérifie l'intégrité ZIP et inventorie les formats et tailles.
L'archive et les textes sources ne sont pas ajoutés au dépôt. La politique de mapping
`data/annotations/frasimed_mapping.json` conserve les labels originaux et interdit les
correspondances approximatives. Aucun label FRASIMED n'est encore converti automatiquement :
le format réel de l'archive et ses offsets doivent d'abord être inspectés.

Voir [le protocole d'audit FRASIMED](docs/annotation/frasimed-integration-audit.md).


### Cas de test oncologique synthétique

Le fichier `data/annotations/demo_oncology_case.jsonl` contient trois exemples synthétiques construits à partir de catégories médicales observées dans un cas clinique utilisé pour le prototypage. Le texte clinique source n'est pas recopié dans le dépôt et aucune donnée patient n'est incluse. Ce fixture vérifie l'extraction de concepts rénaux, de médicaments et d'imagerie, ainsi que les thèmes associés.

```bash
pytest tests/test_nlp_oncology_case.py -v
python scripts/evaluate_nlp.py data/annotations/demo_oncology_case.jsonl
```

Ce test fonctionnel ne constitue ni une validation clinique, ni une mesure de performance généralisable : le lexique et les annotations sont limités à trois exemples synthétiques.


### Analyser un document médical local

Pour tester le pipeline sur un fichier texte UTF-8 sans ajouter son contenu au dépôt :

```bash
python scripts/analyze_medical_document.py chemin/vers/document.txt
# Écrire le résultat structuré dans un fichier JSON :
python scripts/analyze_medical_document.py chemin/vers/document.txt --output analyse.json
```

Le rapport contient les mentions reconnues, leurs offsets dans le texte d'origine, les thèmes détectés et les limites du moteur. Le document est lu localement ; son contenu n'est pas envoyé à une API ni enregistré dans le dépôt. Vérifiez les résultats manuellement : l'extraction reste lexicale et exploratoire.


### Connecteur de littérature scientifique PubMed

Le module `src.sources.pubmed` interroge l'API officielle NCBI E-utilities (ESearch puis EFetch) et retourne des notices structurées : PMID, titre, résumé, auteurs, revue, date de publication et DOI lorsqu'il est disponible.

```python
from src.sources import PubMedClient

client = PubMedClient(email="contact@example.org")
articles = client.search('("glioblastoma"[Title/Abstract]) AND ("artificial intelligence"[Title/Abstract])', retmax=20)
for article in articles:
    print(article.pmid, article.title, article.doi)
```

Le connecteur déduplique les PMID, valide les paramètres et ne télécharge pas les textes intégraux. Les notices et résumés récupérés sont des contenus externes : conservez leur provenance et leurs conditions d'utilisation. Le pipeline NLP peut ensuite analyser `article.title + "\\n" + article.abstract`, mais ses résultats restent exploratoires et nécessitent une revue humaine. Les tests utilisent uniquement des réponses XML synthétiques et n'appellent pas le réseau.


### Analyser les publications PubMed avec le NLP

Le script suivant combine la recherche PubMed avec le pipeline NLP déterministe du projet. Il enrichit chaque notice avec les mentions médicales et les indices thématiques trouvés dans le titre et le résumé :

```bash
python scripts/analyze_pubmed.py 'glioblastoma AND MRI' --retmax 20 --output pubmed-analysis.json
```

L'option `--email` permet de transmettre une adresse de contact à NCBI. Le rapport conserve les identifiants PubMed et DOI pour la traçabilité. Les scores thématiques restent heuristiques ; les résultats doivent être relus et ne constituent pas une analyse clinique validée. Les tests de cette intégration sont hors ligne et utilisent des notices synthétiques.

### Connecteur d'essais cliniques ClinicalTrials.gov

Le module `src.sources.clinicaltrials` interroge l'API publique ClinicalTrials.gov v2
et normalise les métadonnées des études : identifiant NCT, titre, statut, conditions,
interventions, phases, sponsor et dates de début/fin.

```python
from src.sources import ClinicalTrialsClient

client = ClinicalTrialsClient()
trials = client.search("glioblastoma AND MRI", page_size=20)

for trial in trials:
    print(trial.nct_id, trial.status, trial.title)
```

Le connecteur déduplique les identifiants NCT et valide la requête et la taille de page.
Il ne récupère pas les données individuelles des participants, n'évalue pas la qualité
méthodologique d'un essai et ne détermine pas l'éligibilité d'un patient. Les statuts et
métadonnées proviennent du registre public et peuvent évoluer. Les tests sont hors ligne
et utilisent des réponses synthétiques.

### Flux unifié de veille PubMed et ClinicalTrials.gov

Le script `scripts/unified_medical_watch.py` interroge les deux connecteurs avec une
requête, rassemble les résultats dans un schéma commun, déduplique chaque source par
son identifiant (PMID ou NCT ID), trie les entrées par date et applique le pipeline NLP
aux titres et aux résumés disponibles.

```bash
python scripts/unified_medical_watch.py 'glioblastoma AND MRI' --retmax 20 --page-size 20 --max-trials 100 --output medical-watch.json
```

Chaque entrée conserve sa source, son identifiant, son URL de référence, sa date et ses
métadonnées propres. Attention : la date PubMed correspond à la publication, tandis que
la date ClinicalTrials.gov utilisée ici correspond au début de l'étude ; leur ordre
chronologique est donc indicatif et ne signifie pas que les événements sont comparables.
Le connecteur ClinicalTrials.gov suit les jetons de pagination lorsque `--max-trials` est défini ; `--page-size` contrôle la taille de chaque page API. Le flux n'effectue pas de rapprochement sémantique entre publications et essais. Les
résultats NLP sont lexicaux, heuristiques et soumis à une revue humaine. Les tests utilisent
des données synthétiques sans appels réseau.


### Classement explicable des nouveautés

Le flux unifié attribue à chaque notice un score de priorité de 0 à 100, un libellé et des raisons de classement. Le score combine la couverture des termes de la requête, leur présence dans le titre, les concepts et thèmes détectés par le lexique NLP, ainsi que la disponibilité d'un résumé. Il sert uniquement à trier les notices par rapport à la requête : ce n'est ni une probabilité, ni une mesure de qualité scientifique ou de niveau de preuve. Voir [la méthode et ses limites](docs/WATCH_SCORING.md).


## Tableau de bord de la veille

Le tableau de bord Streamlit permet de lancer une collecte à la demande, consulter les notices conservées dans SQLite, filtrer par source et rechercher dans les titres, résumés et métadonnées.

```bash
pip install -r requirements-dashboard.txt
streamlit run dashboard.py
```

Par défaut, la base locale est `data/medical_watch.sqlite3`. Elle peut être déplacée avec la variable `MEDICAL_WATCH_DATABASE`. Pour alimenter le tableau de bord avec la veille quotidienne GitHub Actions, téléchargez l'artifact `medical-watch-report-...` depuis le run : il contient le rapport JSON et la base SQLite. Extrayez-les en conservant leurs chemins relatifs à la racine du dépôt.

La collecte programmée conserve une base SQLite via le cache GitHub Actions et publie une copie de la base avec le rapport. Les artifacts expirent selon la rétention configurée ; ils ne constituent pas une sauvegarde permanente. Le classement reste heuristique et nécessite une revue humaine.


### Robustesse des connecteurs HTTP

Les connecteurs PubMed et ClinicalTrials.gov réessaient automatiquement les erreurs réseau et les réponses serveur temporaires avec un délai exponentiel borné. Les erreurs HTTP permanentes ne sont pas masquées. PubMed récupère les notices par lots pour éviter de construire une URL EFetch excessivement longue. Les tests de reprise réseau sont simulés et n'appellent pas les services externes.


### Classification thématique entraînable

Une première brique ML multi-label (Multinomial Naive Bayes one-vs-rest) est disponible séparément du pipeline lexical. Elle exige un corpus JSONL annoté avec des splits explicites `train` et `test`, ainsi qu'un `doc_id` stable par document. Le modèle est entraîné uniquement sur `train` et évalué sur `test` :

```bash
python scripts/train_topic_model.py path/to/annotated-corpus.jsonl --output models/medical-topic-naive-bayes.json
```

Le corpus synthétique fourni n'a pas de splits et n'est pas un jeu d'entraînement valable. Les scores du modèle ne sont pas des probabilités calibrées et ne constituent pas une validation clinique. Voir [la documentation du classifieur](docs/NLP_TOPIC_MODEL.md). Le schéma d'annotation a également été réaligné sur les concepts et thèmes présents dans le lexique.


### Extraction d'entités entraînable (NER)

Une pipeline NER spaCy expérimentale est disponible en option. Elle apprend les identifiants de concepts à partir des offsets caractère du corpus annoté et exige des splits explicites `train` / `test`, avec `doc_id` stable par document :

```bash
pip install -r requirements-ml.txt
python scripts/train_ner_model.py path/to/annotated-corpus.jsonl --output models/medical-ner --epochs 20
```

Le corpus de démonstration n'est pas un jeu d'entraînement valable. Le modèle est un point de départ technique, non un modèle médical validé. Voir [la documentation NER](docs/NLP_NER_TRAINING.md).


### Créer les splits du corpus sans fuite de documents

Avant d'entraîner le classifieur ou le NER, assignez les documents entiers aux splits :

```bash
python scripts/split_corpus.py annotated-corpus.jsonl --output annotated-corpus-split.jsonl --seed 42
python scripts/validate_corpus.py annotated-corpus-split.jsonl
```

Le script regroupe les passages par `doc_id` et maintient aussi les textes strictement identiques dans le même split. Il exige au moins trois groupes indépendants. Voir [la procédure de découpage](docs/CORPUS_SPLITTING.md).


### Veille élargie aux flux RSS

La collecte incrémentale combine maintenant les API PubMed et ClinicalTrials.gov avec les flux ArXiv, les flux réglementaires FDA / CE-MDR / HAS / ANSM / IMDRF et le flux BOAMP. MarketWatch accepte en plus des flux concurrents HTTPS configurés explicitement dans `MARKETWATCH_FEEDS`. Le rapport expose un statut par source ; une panne isolée ne bloque pas les autres sources. Les signaux réglementaires, concurrents et marchés publics sont des heuristiques de tri, pas des évaluations juridiques.


## Déploiement Docker

Le tableau de bord est fourni avec un `Dockerfile` et un `docker-compose.yml` :

```bash
docker compose up --build
```

Ouvrez ensuite http://localhost:8501. Les répertoires `data/` et `outputs/` sont montés en volumes pour conserver la base SQLite et les rapports entre les redémarrages. Le fichier `.env` n'est pas copié dans l'image.

## Commandes installées

Après `pip install -e ".[dev,dashboard]"` :

- `medical-watch` : lancer une collecte incrémentale multi-source.
- `medical-nlp-split-corpus` : créer les splits sans fuite par document.
- `medical-nlp-train-topic` : entraîner le classifieur thématique.
- `medical-nlp-train-ner` : entraîner le modèle NER spaCy (extra `ml` requis).


Le tableau de bord présente aussi l'état des connecteurs, les nouveautés/mises à jour détectées, des filtres par source, score et thème, ainsi qu'un export CSV des résultats filtrés.


### Configurer MarketWatch

La veille concurrentielle accepte uniquement des flux RSS/Atom HTTPS explicitement configurés par l'opérateur. Renseignez `MARKETWATCH_FEEDS` dans `.env` sous forme de tableau JSON :

```dotenv
MARKETWATCH_FEEDS='[{"name":"Example MedTech","url":"https://example.org/feed.xml","theme":"Medical imaging"}]'
```

Remplacez cet exemple par des flux officiels réellement vérifiés. Sans flux configuré, MarketWatch indique `not_configured` et n'invente aucune entreprise, levée de fonds ou actualité. Pour la collecte planifiée GitHub Actions, ajoutez le même JSON dans la variable de dépôt `MARKETWATCH_FEEDS` (Settings → Secrets and variables → Actions → Variables). Docker Compose transmet automatiquement cette variable depuis le fichier `.env` local.


### Import FRASIMED sans perte d'annotations

Le dépôt inclut un importeur BRAT non destructif pour l'archive FRASIMED. Il conserve les IDs, labels, offsets, notes, relations et identifiants source. Seules les correspondances exactes marquées `reviewed` peuvent alimenter l'ontologie du projet ; le mapping reste vide par défaut.

```bash
python scripts/audit_frasimed_archive.py /path/to/FRASIMED.zip
python scripts/import_frasimed.py /path/to/FRASIMED.zip --output outputs/frasimed-import.jsonl
```

L'archive, les textes importés et les données cliniques générées ne sont pas versionnés. Voir [le guide d'import FRASIMED](docs/FRASIMED_IMPORT.md).


## Sécurité et données

La CI de sécurité vérifie les dépendances, les motifs de secrets et les vulnérabilités du code Python. Dependabot surveille les dépendances Python et GitHub Actions. Les archives FRASIMED, les textes cliniques bruts, les fichiers NIfTI, les bases SQLite et les modèles générés restent locaux et sont exclus de Git et du contexte Docker. Voir [la politique de données](docs/DATA_PRIVACY.md).


La posture de sécurité et l'exception temporaire liée à une dépendance transitive Pillow sont documentées dans [docs/SECURITY.md](docs/SECURITY.md).


## Releases

Les versions sont définies dans `pyproject.toml`. Après mise à jour du changelog, pousser un tag `vX.Y.Z` pour déclencher la construction des distributions wheel/sdist et la création d'une GitHub Release. Aucune publication PyPI automatique n'est activée. Voir [le guide de release](docs/RELEASES.md).


### Alertes facultatives

Le workflow peut notifier les nouveautés et mises à jour par Slack (webhook entrant)
ou par e-mail (SMTP STARTTLS). Sans secrets configurés, aucun message n'est envoyé.
La configuration et les variables sont décrites dans [le guide d'exploitation](docs/OPERATIONS.md).


### Indicateurs et tendances

Le tableau de bord présente les volumes par source, les priorités heuristiques,
les types d'étude identifiés et les tendances mensuelles séparées par source.
Les dates PubMed, essais cliniques et flux réglementaires ne sont pas comparées
comme s'il s'agissait du même type d'événement. Voir [la documentation analytique](docs/ANALYTICS.md).


### Revue humaine et corpus de pertinence

Le tableau de bord permet de marquer une notice comme pertinente, non pertinente
ou à revoir, puis d'ajouter des thématiques confirmées. Les annotations restent
dans la base SQLite locale. Pour exporter les exemples évalués :

```bash
python scripts/export_watch_feedback.py --database data/medical_watch.sqlite3 --output outputs/watch-feedback.jsonl
```

L'export exclut les notices encore « à évaluer » et n'inclut pas les notes libres.
Il sert de base d'évaluation ou de futur entraînement après revue de la qualité
et des splits ; il n'est pas directement un corpus NER.


### Classifieur expérimental de pertinence

Après avoir annoté suffisamment de notices pertinentes et non pertinentes,
créez des splits sans fuite puis entraînez le baseline :

```bash
python scripts/split_relevance_corpus.py outputs/watch-feedback.jsonl --output outputs/watch-feedback-split.jsonl
python scripts/train_relevance_model.py outputs/watch-feedback-split.jsonl --output models/medical-relevance-naive-bayes.json
```

Le modèle est entraîné uniquement sur les labels humains et évalué sur un test
séparé. Voir [la documentation du classifieur](docs/RELEVANCE_MODEL.md).


Après entraînement, le dashboard charge automatiquement le modèle local s'il
existe sous models/medical-relevance-naive-bayes.json. Pour exporter les
prédictions indépendamment :

```bash
python scripts/predict_watch_relevance.py --database data/medical_watch.sqlite3 --model models/medical-relevance-naive-bayes.json --output outputs/watch-relevance-predictions.jsonl
```

Les scores sont expérimentaux et non calibrés ; les décisions humaines restent prioritaires.


### État du projet et prérequis d'exploitation

Voir [l'état global du projet](docs/PROJECT_STATUS.md) pour les fonctionnalités livrées,
les limites et les actions externes nécessaires avant une exploitation continue.


## Activation des automatisations GitHub

Tous les workflows GitHub Actions sont volontairement conditionnés par la variable de dépôt `ENABLE_GITHUB_ACTIONS`. Pour activer les tests, les scans de sécurité, la veille planifiée, les builds Docker, la documentation et les releases, définir **Settings → Secrets and variables → Actions → Variables → New repository variable** avec le nom `ENABLE_GITHUB_ACTIONS` et la valeur `true`. Tant que cette variable n'est pas exactement égale à `true`, les jobs restent ignorés, y compris les lancements manuels. Les workflows de veille peuvent aussi nécessiter les secrets et variables documentés ci-dessus.
