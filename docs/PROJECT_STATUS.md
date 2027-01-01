# État global du projet

## Périmètre logiciel livré

Le dépôt fournit désormais les briques suivantes :

- Collecte structurée PubMed et ClinicalTrials.gov.
- Collecte RSS scientifique, réglementaire et marchés publics, avec flux concurrents configurables.
- Veille incrémentale SQLite avec détection des notices nouvelles, modifiées et inchangées.
- Scoring lexical explicable, classification descriptive du type d'étude et rapprochement documentaire candidat entre sources.
- Tableau de bord Streamlit avec filtres, indicateurs, tendances séparées par source, export CSV et revue humaine.
- Notifications Slack et e-mail facultatives, désactivées sans secrets.
- Export JSONL des annotations humaines, découpage sans fuite et classifieur de pertinence expérimental avec évaluation et inférence.
- Tests automatisés, documentation stricte, build Docker, CodeQL, Bandit, audit des dépendances et scan des secrets.

## Éléments à finaliser dans l'environnement d'exploitation

Ces étapes dépendent de données, secrets ou choix d'infrastructure qui ne doivent pas être inventés ni ajoutés au dépôt :

1. **Test réel de bout en bout** : lancer manuellement Actions → Daily medical watch depuis la branche main après les dernières fusions. Vérifier les statuts de chaque source et télécharger le JSON/SQLite de l'artifact.
2. **Persistance durable** : le cache GitHub Actions est une commodité, pas une sauvegarde permanente. Les artifacts expirent après 30 jours. Pour une exploitation continue, choisir une base managée ou un stockage objet durable.
3. **Notifications** : ajouter les secrets Slack/SMTP uniquement si ces canaux sont souhaités.
4. **Flux concurrents** : fournir une variable MARKETWATCH_FEEDS contenant les flux HTTPS réellement autorisés à surveiller.
5. **Corpus humain** : annoter un volume suffisant et équilibré de notices pertinentes/non pertinentes avant de prétendre à une performance du classifieur. Aucun modèle de pertinence pré-entraîné n'est livré.
6. **FRASIMED** : auditer l'archive réelle localement avant de créer les mappings. Les tests actuels utilisent des fixtures synthétiques ; aucune donnée source n'a été importée ou commitée.
7. **Déploiement** : Docker Compose permet un lancement local. Aucun hébergement cloud, base externe ou supervision de production n'est configuré par défaut.

## Critères de passage en exploitation

- Un run Daily medical watch sur main est terminé avec succès et ses sources sont contrôlées.
- La persistance SQLite est remplacée ou complétée par un stockage durable adapté au besoin.
- Les secrets et variables sont définis dans l'environnement, jamais dans Git.
- Les licences et conditions d'utilisation des flux et textes collectés sont vérifiées.
- Le corpus humain est revu, documenté et séparé sans fuite avant tout entraînement.
- Les métriques du modèle sont publiées avec le corpus, les classes, la langue et les limites.
- Une revue de sécurité, de sauvegarde et de supervision est réalisée avant une exploitation continue.

## Limites non négociables

Ce projet est un prototype de veille et de tri documentaire. Les scores, liens entre notices,
types d'étude et prédictions ML sont heuristiques ou expérimentaux. Ils ne constituent pas
une mesure du niveau de preuve, une validation clinique, une recommandation thérapeutique,
un dispositif médical ou une aide autonome à la décision pour un patient.
