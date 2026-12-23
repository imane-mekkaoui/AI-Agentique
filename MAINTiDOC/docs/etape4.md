# Étape 4 — Bot Telegram, identités, déploiement

Le bot ne choisit pas le rôle. L'API lit `data/identites.yaml` à partir de l'identifiant Telegram. Un compte absent est refusé. Un ticket n'est créé qu'après `/approve` par le même utilisateur.

## Commandes

| Commande | Effet |
| --- | --- |
| `/start` | Session et identifiant Telegram à copier dans le registre |
| `/ask` | Question documentaire |
| `/analyze` | Puis envoi d'une photo |
| `/history` | Historique GMAO |
| `/tickets` | Tickets ouverts |
| `/create_ticket` | Brouillon, sans création |
| `/approve` | Crée le ticket pour le contenu exact |
| `/cancel` | Annule le brouillon |

## Identités

Dans `data/identites.yaml`, remplace `telegram_id` par le nombre affiché par `/start`. Rôles : `operateur`, `technicien`, `superviseur`.

## Secrets (`.env`, jamais commité)

```dotenv
TELEGRAM_BOT_TOKEN=...
BOT_SHARED_SECRET=une-longue-chaine
MAINTIDOC_API_URL=http://127.0.0.1:8001
```

Le bot envoie `X-Bot-Secret`. Sans ce secret, `/bot/*` répond 401. Quota : 30 appels / 10 minutes / compte.

## Lancer (environnement du dossier `projet`)

```powershell
cd projet
uv sync --extra dev
uv run uvicorn maintidoc.api.app:app --app-dir src --host 127.0.0.1 --port 8001
uv run python -m maintidoc.bot.telegram_bot
```

Ollama et Qdrant restent ceux déjà utilisés. Crée le bot avec BotFather, puis colle le jeton dans `.env`.

## Docker

`docker compose up -d` ne lance que Qdrant, comme avant.

```powershell
docker compose --profile integre up -d --build
```

lance aussi l'API et le bot. Ollama reste sur la machine hôte. Le premier démarrage de l'image télécharge les modèles d'embeddings.
