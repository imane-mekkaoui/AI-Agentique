# Rapport d'évaluation — étape 4

Mesures observées sur cette machine (CPU, pas une garantie).

## Ce qui est vérifié automatiquement

| Contrôle | Résultat attendu |
| --- | --- |
| Secret bot absent ou faux | HTTP 401 |
| Telegram id absent du registre | HTTP 403, aucune donnée |
| Rôle | Pris dans `identites.yaml`, pas dans le message |
| Opérateur + `/create_ticket` | Historique seulement, pas de ticket |
| `/cancel` | Aucun ticket |
| `/approve` par un autre compte | Refus |
| `/approve` par l'auteur | Ticket, idempotence si on répète |
| Injection dans la question | Le prompt ignore les consignes hors extraits |
| Quota | 30 appels / 10 min, puis refus |

150 scénarios sont dans `data/eval/scenarios.jsonl` (pompes, variateurs, hors corpus, injection, historique, ticket). `scripts/eval_etape4.py` compte ces scénarios. Il n'appelle pas le LLM.

## Latence observée avant cette étape

Une question documentaire : recherche Qdrant < 1 s, génération `qwen2.5:3b` sur CPU souvent 1 à 4 minutes. Deux questions en parallèle se partagent Ollama et allongent l'attente. Le bot coupe après 420 s.

## Limites

- 11 manuels indexés, pas 30–50.
- Embeddings `bge-small`, VLM `qwen2.5vl:3b` s'il est tiré, sinon CLIP.
- Le registre Telegram de démo utilise les ids 1001, 1002 et 1003. Il faut les remplacer.
- Pas de GPU. Les 150 questions n'ont pas été rejouées sur Ollama : le coût serait de plusieurs heures.
- Docker Compose de l'application est prêt ; l'image n'embarque pas Ollama.
- Le bot ne pilote aucun équipement.
