# Exploitation de la veille

## Collecte planifiée

Le workflow `Daily medical watch` s'exécute chaque jour à 05:15 UTC et peut être
lancé manuellement depuis GitHub Actions. Il utilise par défaut la requête
`glioblastoma AND MRI`. Les paramètres peuvent être fournis lors d'un lancement
manuel ou configurés avec des variables de dépôt.

## Sources

- PubMed et ClinicalTrials.gov : API structurées.
- ArXiv : RSS.
- FDA, EUR-Lex / CE-MDR, HAS, ANSM et IMDRF : RSS configurés.
- BOAMP : RSS marchés publics.
- MarketWatch : flux concurrents HTTPS explicitement fournis via
  `MARKETWATCH_FEEDS`.

Chaque source possède un statut indépendant. Une source en panne n'empêche pas
les autres de fonctionner. Si aucune source configurée ne répond, la collecte
échoue explicitement.

## Résultats

Chaque exécution produit :
- `outputs/medical-watch-changes.json` : événements new / updated / unchanged.
- Un artifact GitHub Actions téléchargeable.
- Une base SQLite mise en cache par le workflow pour les exécutions suivantes.

Les artifacts expirent et le cache GitHub n'est pas une sauvegarde permanente.
Téléchargez et archivez les rapports importants si vous avez besoin d'une
rétention durable.

## Déclenchement manuel

1. Ouvrir Actions → Daily medical watch.
2. Choisir `main` dans Use workflow from.
3. Saisir la requête et les limites de collecte.
4. Lancer Run workflow.
5. Vérifier le statut de chaque source et télécharger l'artifact.

## Configuration GitHub

- `MEDICAL_WATCH_QUERY` : variable de dépôt facultative.
- `MARKETWATCH_FEEDS` : variable JSON contenant les flux concurrents HTTPS.
- `NCBI_EMAIL` : secret facultatif transmis à NCBI.


## Notifications facultatives

Le CLI planifié envoie un résumé uniquement lorsqu'il détecte de nouvelles notices,
des mises à jour ou des erreurs de source. Les canaux sont désactivés sans
configuration. Les messages contiennent les titres, les sources et les liens
bibliographiques publics ; aucun résumé complet ni donnée clinique n'est envoyé.

Variables locales ou secrets GitHub Actions :

- `WATCH_SLACK_WEBHOOK_URL` : webhook entrant Slack (`hooks.slack.com` uniquement).
- `WATCH_SMTP_HOST`, `WATCH_SMTP_PORT` : serveur SMTP avec STARTTLS.
- `WATCH_SMTP_USERNAME`, `WATCH_SMTP_PASSWORD` : identifiants SMTP facultatifs, à fournir ensemble.
- `WATCH_SMTP_FROM`, `WATCH_EMAIL_TO` : expéditeur et destinataires.

Les erreurs de notification sont consignées dans le JSON du run et ne font pas
échouer la collecte. Ne placez jamais ces valeurs dans Git ; utilisez des secrets
GitHub Actions ou un fichier `.env` local non versionné.


## Revue humaine des notices

Dans le détail d'une notice du dashboard, choisissez « Pertinent », « Non
pertinent » ou « À évaluer » et confirmez éventuellement les thématiques
détectées. Les annotations sont enregistrées localement dans la base SQLite.

Exporter uniquement les évaluations définitives :

```bash
python scripts/export_watch_feedback.py \
  --database data/medical_watch.sqlite3 \
  --output outputs/watch-feedback.jsonl
```

Le fichier exporté conserve les identifiants et URL des sources, le titre,
le texte bibliographique public, le label humain et les thèmes confirmés.
Les notes libres sont volontairement exclues. Voir [le protocole de revue](FEEDBACK_ANNOTATION.md).
