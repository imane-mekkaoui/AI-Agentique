# Activité Pratique N° 6 — Fine-tuning LoRA (Qwen2.5-1.5B)

Adapter **`Qwen/Qwen2.5-1.5B-Instruct`** à une classification de tâches.
À partir d’un texte libre, le modèle répond **uniquement** par un JSON :

```json
{"categorie": "bug", "priorite": "haute", "bloquant": true}
```

> L’énoncé parle parfois de `category` / `validation.jsonl`.  
> Les fichiers fournis utilisent **`categorie`** et **`val.jsonl`**.

## Contenu (fichiers Classroom)

| Fichier | Rôle |
|---|---|
| `finetune_classification.ipynb` | Notebook principal du cours (étapes 1 et 2, LoRA, fusion) |
| `fine_tune_test.ipynb` | Notebook de test / exploration du modèle de base |
| `fine_tuning_lora.ipynb` | Version alternative structurée (chemins `data/`) |
| `train.jsonl` / `val.jsonl` | Jeux fournis avec l’énoncé |
| `data/` | Copie des JSONL (+ alias `validation.jsonl`) |
| `Fine_Tuning_des_LLMs_V2.pdf` | Support de cours (si présent) |

## Démarche demandée

1. **Étape 1** — charger le modèle de base, évaluer sur `val.jsonl` (référence).
2. **Étape 2** — SFT LoRA sur `train.jsonl` → sauver l’adaptateur → recharger base+LoRA → réévaluer → fusionner et sauver le modèle fusionné.

## Exécution

**GPU obligatoire** (Google Colab T4 recommandé). Pas de GPU NVIDIA sur ce PC.

```text
1. Ouvrir Google Colab (Runtime → GPU)
2. Uploader : finetune_classification.ipynb + train.jsonl + val.jsonl
3. Exécuter toutes les cellules
```

Ou ouvrir `fine_tuning_lora.ipynb` avec le dossier `data/`.

## Critères d’évaluation typiques

- JSON valide (sans bloc Markdown)
- Exactitude `categorie` / `priorite` / `bloquant`
- Correspondance exacte des 3 champs
- Champs en trop
