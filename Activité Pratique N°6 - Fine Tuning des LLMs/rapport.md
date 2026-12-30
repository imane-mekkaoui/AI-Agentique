# Rapport — Activité Pratique N° 6

**Objectif.** Fine-tuning LoRA de `Qwen/Qwen2.5-1.5B-Instruct` pour classer une tâche
en JSON `{categorie, priorite, bloquant}`.

**Données.** `train.jsonl` (24) · `val.jsonl` (7)

## Étape 1 — Modèle de base

| Métrique | Score |
|---|---:|
| JSON valide | 29 % |
| Catégorie | 14 % |
| Priorité | 29 % |
| Bloquant | 14 % |
| Correspondance exacte | **0 %** |

Le modèle de base ajoute souvent un bloc Markdown et un champ `description` en trop.

## Étape 2 — Après LoRA

| Métrique | Base | Fine-tuné | Fusionné |
|---|---:|---:|---:|
| JSON valide | 29 % | **100 %** | 100 % |
| Catégorie | 14 % | **86 %** | 86 % |
| Priorité | 29 % | **71 %** | 71 % |
| Bloquant | 14 % | **71 %** | 71 % |
| Correspondance exacte | 0 % | **57 %** | 57 % |

L’adaptateur est sauvegardé, rechargé avec le modèle de base, puis fusionné.
Le modèle fusionné reproduit les scores LoRA (comportement identique, sans PEFT à l’inférence).

## Conclusion

Le fine-tuning corrige surtout le **format JSON** et améliore nettement les trois champs.
Les erreurs restantes portent surtout sur la priorité / le caractère bloquant de cas ambigus.
