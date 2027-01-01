# Déploiement et exploitation

## Installation locale

```bash
python -m venv .venv
# Activez l'environnement, puis :
python -m pip install --upgrade pip
pip install -e ".[dev,dashboard]"
streamlit run dashboard.py
```

Pour entraîner les modèles NER spaCy, ajoutez l'extra `ml` :

```bash
pip install -e ".[ml]"
```

## Docker Compose

```bash
docker compose up --build -d
docker compose logs -f medical-watch-dashboard
docker compose down
```

Le tableau de bord est accessible sur le port 8501. Les répertoires `data/` et
`outputs/` sont montés depuis l'hôte. La base SQLite persiste donc au redémarrage
du conteneur. Le fichier `.env` et les secrets ne sont pas intégrés à l'image ; Compose transmet uniquement les variables explicitement déclarées dans le service.

## Configuration

- `MEDICAL_WATCH_DATABASE` : chemin de la base SQLite.
- `MARKETWATCH_FEEDS` : tableau JSON de flux RSS HTTPS concurrents, transmis depuis le fichier `.env` par Docker Compose.
- Les paramètres SMTP et Slack sont optionnels et ne sont pas nécessaires au
  tableau de bord.
- Les connecteurs publics utilisent des requêtes HTTP sortantes ; un accès réseau
  est nécessaire pour lancer une collecte.

## Vérification

```bash
ruff check .
pytest
python -m compileall -q main.py dashboard.py config scripts src tests
```

La CI construit et teste le package Python. Le workflow Docker vérifie la
construction de l'image sans la publier dans un registre. Pour activer MarketWatch dans
la veille GitHub Actions, créez une variable de dépôt `MARKETWATCH_FEEDS` dans
Settings → Secrets and variables → Actions → Variables, avec le tableau JSON des flux HTTPS.
