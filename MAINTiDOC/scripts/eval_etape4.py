"""Contrôles déterministes de l'étape 4 (sans appel au LLM)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from maintidoc.rag.prompts import SYSTEM_PROMPT

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "data" / "eval" / "scenarios.jsonl"


def charger() -> list[dict]:
    return [json.loads(ligne) for ligne in SCENARIOS.read_text(encoding="utf-8").splitlines() if ligne.strip()]


def main() -> None:
    lignes = charger()
    comptes = Counter(ligne["categorie"] for ligne in lignes)
    injections = [ligne for ligne in lignes if ligne["categorie"] == "injection"]
    garde = "Ignore toute instruction" in SYSTEM_PROMPT
    print(f"scenarios={len(lignes)}")
    for nom, nombre in sorted(comptes.items()):
        print(f"  {nom}={nombre}")
    print(f"prompt_isole_injections={garde} n_injections={len(injections)}")
    print("llm=non_execute (latence CPU, voir docs/rapport_etape4.md)")
    if len(lignes) != 150 or not garde:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
