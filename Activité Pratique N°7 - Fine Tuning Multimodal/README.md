# Activité Pratique N° 7 — Fine-tuning multimodal & distillation

Extraction JSON de **factures images** avec **`Qwen/Qwen2.5-VL-3B-Instruct`**
(SFT + LoRA, cibles `q_proj` / `v_proj`), puis notions de distillation.

Vidéo du cours : [Fine Tuning Multi Modal des LLMs - Part 2](https://www.youtube.com/watch?v=1A-0Bq_lwog)

## Contenu

| Fichier | Rôle |
|---|---|
| `factures_fine_tuning_multimodal.ipynb` | Version code (Classroom) |
| `factures_fine_tuning_multimodal_explications.ipynb` | Version pédagogique (Classroom) |
| `Fine_Tuning_Multi_modal_des_LLMs_V2.pdf` | Support de cours |
| `rapport.md` | Compte rendu + tableau avant/après |
| `exemples/` | Factures hors dataset pour tests manuels |
| `reference_enseignant/` | Courbes / comparaison de référence |
| `factures/` | **À placer localement** (non versionné : trop volumineux) |

## Dataset `factures/` (fourni avec le cours)

```text
factures/
├── images/              # facture_00001.jpg … (~300 images)
├── train.jsonl          # 240
├── validation.jsonl     # 30
└── test.jsonl           # 30
```

Chaque ligne : `{"image": "images/facture_XXXXX.jpg", "label": { ... JSON facture ... }}`.

> Placez le dossier `factures/` à la racine du lab (même niveau que les notebooks)
> avant d’exécuter l’entraînement. Sur Colab : uploader `factures/` + le notebook.

## Démarche (Partie 2)

1. Préparer l’environnement (Transformers, PEFT, TRL, Datasets, Pillow…).
2. Charger `factures/{train,validation,test}.jsonl` + images.
3. Construire les prompts multimodaux (`SYSTEM_PROMPT` + image + completion JSON).
4. Évaluer le modèle de base (Prompt Engineering).
5. LoRA (`q_proj`, `v_proj`) + `SFTTrainer` / `SFTConfig`.
6. Courbes : Training Loss, Validation Loss, LR, Grad Norm.
7. Réévaluer, comparer, sauvegarder / recharger l’adaptateur.
8. Tester sur de nouvelles factures (`exemples/`).

## Partie 3 — Distillation (à expliquer dans le rapport)

| Technique | Idée |
|---|---|
| Fine-tuning | Spécialiser sur une tâche / un domaine |
| LoRA | Peu de paramètres (matrices A, B), base gelée |
| QLoRA | LoRA + quantification 4 bits (NF4) → moins de VRAM |
| Distillation | Transférer un professeur (ex. 72B) vers un élève (ex. 3B) |

Types : réponses (hard), distributions (soft), représentations (features).

## Exécution

GPU recommandé (Colab T4 / L4). Sans GPU : mode `RAPIDE = True` pour un smoke test.

```text
1. Placer factures/ à côté du notebook
2. Ouvrir factures_fine_tuning_multimodal_explications.ipynb
3. Runtime GPU → Exécuter tout
```

## Résultats de référence (test, 30 factures)

Voir `rapport.md` : **Facture exacte 63 % → 93 %** (+30 pts) après LoRA.
