"""Registre des comptes Telegram autorisés (étape 4)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from maintidoc.config import get_settings
from maintidoc.models import UserRole


@dataclass(frozen=True)
class Identite:
    """Identité applicative liée à un compte Telegram."""

    telegram_id: int
    user_id: str
    role: UserRole
    nom: str


def charger(path: Path | None = None) -> dict[int, Identite]:
    """Charge le registre. Un fichier absent équivaut à une liste vide."""
    cible = path or get_settings().resolve_identities()
    if not cible.is_file():
        return {}
    brut = yaml.safe_load(cible.read_text(encoding="utf-8")) or {}
    table: dict[int, Identite] = {}
    for ligne in brut.get("utilisateurs", []):
        if ligne.get("telegram_id") is None:
            continue
        ident = Identite(
            telegram_id=int(ligne["telegram_id"]),
            user_id=str(ligne["user_id"]),
            role=UserRole(str(ligne["role"])),
            nom=str(ligne.get("nom") or ligne["user_id"]),
        )
        table[ident.telegram_id] = ident
    return table


def resoudre(telegram_id: int, path: Path | None = None) -> Identite:
    """Retourne l'identité autorisée ou refuse le compte."""
    ident = charger(path).get(int(telegram_id))
    if ident is None:
        raise PermissionError("Compte messagerie non autorisé.")
    return ident
