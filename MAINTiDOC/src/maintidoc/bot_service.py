"""Actions du bot, avec identité et quota imposés côté serveur."""

from __future__ import annotations

import logging
import time
from uuid import uuid4

from langgraph.types import Command

from maintidoc.identites import Identite, resoudre
from maintidoc.mcp_client import appeler
from maintidoc.mcp_service import extraire_equipment_id
from maintidoc.models import UserRole
from maintidoc.workflow import graphe

logger = logging.getLogger("maintidoc.bot")

FENETRE_S = 600
MAX_APPELS = 30
_APPELS: dict[int, list[float]] = {}


def reinitialiser_quota() -> None:
    """Vide le compteur (tests)."""
    _APPELS.clear()


def _limiter(telegram_id: int) -> None:
    maintenant = time.time()
    recents = [t for t in _APPELS.get(telegram_id, []) if maintenant - t < FENETRE_S]
    if len(recents) >= MAX_APPELS:
        raise PermissionError("Limite d'appels atteinte. Réessayez dans quelques minutes.")
    recents.append(maintenant)
    _APPELS[telegram_id] = recents


def exiger(telegram_id: int) -> Identite:
    """Identifie le compte Telegram puis applique le quota."""
    _limiter(int(telegram_id))
    try:
        ident = resoudre(int(telegram_id))
    except PermissionError:
        logger.warning("bot_refuse telegram_id=%s", telegram_id)
        raise
    logger.info("bot_ok telegram_id=%s user=%s role=%s", ident.telegram_id, ident.user_id, ident.role.value)
    return ident


def historique(telegram_id: int, equipment_id: str, question: str = "") -> dict:
    ident = exiger(telegram_id)
    eid = extraire_equipment_id(question, equipment_id)
    return {
        "user_id": ident.user_id,
        "role": ident.role.value,
        "equipment_id": eid,
        "historique": appeler("get_equipment_history", equipment_id=eid),
    }


def tickets(telegram_id: int, equipment_id: str, question: str = "") -> dict:
    ident = exiger(telegram_id)
    eid = extraire_equipment_id(question, equipment_id)
    return {
        "user_id": ident.user_id,
        "role": ident.role.value,
        "equipment_id": eid,
        "tickets_ouverts": appeler("get_open_tickets", equipment_id=eid),
    }


def _etat(thread_id: str) -> dict:
    snap = graphe.get_state({"configurable": {"thread_id": thread_id}})
    values = dict(snap.values or {})
    return {
        "thread_id": thread_id,
        "status": "pending_approval" if snap.next else "done",
        "equipment_id": values.get("equipment_id"),
        "historique": values.get("historique"),
        "tickets_ouverts": values.get("tickets_ouverts"),
        "draft_title": values.get("draft_title"),
        "draft_description": values.get("draft_description"),
        "message": values.get("message"),
        "ticket": values.get("ticket"),
        "decision": values.get("decision"),
        "user_id": values.get("user_id"),
        "role": values.get("role"),
    }


def preparer_ticket(telegram_id: int, equipment_id: str, question: str) -> dict:
    """Démarre le graphe. Le rôle vient du registre."""
    ident = exiger(telegram_id)
    thread_id = str(uuid4())
    graphe.invoke(
        {
            "question": question or "Préparer un ticket",
            "user_id": ident.user_id,
            "role": ident.role.value,
            "equipment_id": equipment_id,
        },
        {"configurable": {"thread_id": thread_id}},
    )
    etat = _etat(thread_id)
    if ident.role == UserRole.OPERATEUR:
        etat["message"] = etat.get("message") or "Rôle opérateur : consultation uniquement, pas de ticket."
    return etat


def reprendre(telegram_id: int, thread_id: str, approved: bool) -> dict:
    """Approuve ou annule. Seul l'auteur du brouillon peut trancher."""
    ident = exiger(telegram_id)
    config = {"configurable": {"thread_id": thread_id}}
    snap = graphe.get_state(config)
    values = snap.values or {}
    if not snap.next:
        raise PermissionError("Aucune action en attente.")
    if values.get("user_id") != ident.user_id:
        logger.warning(
            "bot_approbation_refuse thread=%s attendu=%s recu=%s",
            thread_id,
            values.get("user_id"),
            ident.user_id,
        )
        raise PermissionError("L'approbation doit venir du même utilisateur.")
    graphe.invoke(Command(resume={"approved": approved}), config)
    return _etat(thread_id)
