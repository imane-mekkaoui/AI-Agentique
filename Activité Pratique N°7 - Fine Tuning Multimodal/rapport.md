# Compte rendu — Activité Pratique N° 7

**Objectif.** Fine-tuning multimodal de `Qwen/Qwen2.5-VL-3B-Instruct` pour
extraire un JSON structuré depuis une image de facture (SFT + LoRA sur
`q_proj` / `v_proj`).

**Données.** 240 train / 30 validation / 30 test (`factures/`).

**Vidéo.** [Part 2 — Fine Tuning Multi Modal](https://www.youtube.com/watch?v=1A-0Bq_lwog)

## 1. Concepts (Partie 1 & 3)

| Notion | Rôle |
|---|---|
| SFT | Apprentissage supervisé sur paires (image + prompt → JSON) |
| Full FT | Met à jour tous les poids (coûteux) |
| LoRA / PEFT | Base gelée ; on entraîne A et B (rang faible) |
| QLoRA | LoRA + poids base en 4 bits NF4 → moins de VRAM |
| Distillation | Transfert professeur → élève (réponses, logits ou features) |

Hyperparamètres clés du TP : `r=8`, `lora_alpha=16`, `lr=1e-4`, batch 1,
accumulation 4, 2 époques, `completion_only_loss=True`,
`load_best_model_at_end` sur `eval_loss`.

## 2. Tableau comparatif (jeu de test, 30 factures)

Résultats issus du notebook Classroom exécuté :

| Métrique | Avant (%) | Après (%) | Gain (points) |
|---|---:|---:|---:|
| JSON strict | 100.00 | 100.00 | 0.00 |
| Champs exacts | 98.47 | 99.75 | +1.29 |
| **Facture exacte** | **63.33** | **93.33** | **+30.00** |
| Numéro exact | 100.00 | 100.00 | 0.00 |
| TTC exact | 100.00 | 100.00 | 0.00 |
| Lignes exactes | 73.33 | 93.33 | +20.00 |

Graphiques de référence : `reference_enseignant/comparaison.png`,
`reference_enseignant/historique.png`.

## 3. Interprétation

- Le modèle de base produit déjà un JSON valide et lit bien numéro / TTC.
- Les erreurs avant FT portent surtout sur les **lignes** et donc sur la
  **facture exacte** (tout le JSON identique).
- Après LoRA, les lignes passent de 73 % à 93 % et la facture exacte de
  63 % à 93 % (+30 pts) — cohérent avec le cours (~20–30 pts de gain).
- Surveiller `eval_loss` vs `train_loss` pour détecter un surapprentissage ;
  le meilleur checkpoint est choisi via `metric_for_best_model="eval_loss"`.

## 4. Tests hors dataset

Images dans `exemples/` (`facture_essai_01.png` …). Après entraînement,
recharger l’adaptateur (`PeftModel.from_pretrained`) et prédire sur ces
factures pour vérifier la généralisation.

## 5. Difficultés & améliorations

- **Dataset volumineux** : le dossier `factures/` n’est pas versionné ; à
  placer localement / sur Colab depuis les fichiers du cours.
- **VRAM** : batch 1 + gradient checkpointing ; QLoRA possible si 8 Go.
- **Pistes** : plus d’époques, augmenter `r`, augmenter la résolution image,
  augmenter les données / augmentation, contrainte de schéma JSON stricte,
  distillation hard à partir d’un VLM plus grand.

## 6. Lien agentique (Partie 4)

Le modèle fine-tuné peut alimenter un agent MAINTiDOC-like : photo
d’équipement / capture d’écran → extraction structurée → RAG multimodal
→ ticket GMAO (avec validation humaine).
