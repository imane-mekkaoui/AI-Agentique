"""Routes appelées par le bot. Le client ne choisit pas le rôle."""

from __future__ import annotations

import hmac
import logging

from fastapi import APIRouter, Header, HTTPException

from maintidoc.bot_service import historique, preparer_ticket, reprendre, tickets
from maintidoc.config import get_settings
from maintidoc.models import BotAskRequest, BotEquipRequest, BotResumeRequest

logger = logging.getLogger("maintidoc.bot.api")
router = APIRouter(prefix="/bot", tags=["bot"])


def secret_ok(recu: str, attendu: str) -> bool:
    """Compare le secret partagé. Un secret vide refuse tout."""
    if not attendu or not recu:
        return False
    return hmac.compare_digest(recu.encode(), attendu.encode())


def exiger_secret(x_bot_secret: str | None) -> None:
    if not secret_ok(x_bot_secret or "", get_settings().bot_shared_secret):
        raise HTTPException(status_code=401, detail="Client bot non autorisé.")


def _garde(exc: PermissionError) -> HTTPException:
    texte = str(exc)
    code = 429 if "Limite" in texte else 403
    return HTTPException(status_code=code, detail=texte)


@router.post("/history")
def bot_history(payload: BotEquipRequest, x_bot_secret: str | None = Header(default=None)) -> dict:
    exiger_secret(x_bot_secret)
    try:
        return historique(payload.telegram_user_id, payload.equipment_id, payload.question)
    except PermissionError as exc:
        raise _garde(exc) from exc


@router.post("/tickets")
def bot_tickets(payload: BotEquipRequest, x_bot_secret: str | None = Header(default=None)) -> dict:
    exiger_secret(x_bot_secret)
    try:
        return tickets(payload.telegram_user_id, payload.equipment_id, payload.question)
    except PermissionError as exc:
        raise _garde(exc) from exc


@router.post("/workflow")
def bot_workflow(payload: BotEquipRequest, x_bot_secret: str | None = Header(default=None)) -> dict:
    exiger_secret(x_bot_secret)
    try:
        return preparer_ticket(payload.telegram_user_id, payload.equipment_id, payload.question)
    except PermissionError as exc:
        raise _garde(exc) from exc


@router.post("/resume")
def bot_resume(payload: BotResumeRequest, x_bot_secret: str | None = Header(default=None)) -> dict:
    exiger_secret(x_bot_secret)
    try:
        return reprendre(payload.telegram_user_id, payload.thread_id, payload.approved)
    except PermissionError as exc:
        raise _garde(exc) from exc


@router.post("/ask")
def bot_ask(payload: BotAskRequest, x_bot_secret: str | None = Header(default=None)) -> dict:
    """Question documentaire. Le rôle est celui du registre."""
    exiger_secret(x_bot_secret)
    try:
        from maintidoc.bot_service import exiger
        from maintidoc.api.app import repondre

        ident = exiger(payload.telegram_user_id)
    except PermissionError as exc:
        raise _garde(exc) from exc
    question = payload.question.strip() or "Que montre cette photographie d'équipement ?"
    logger.info("bot_ask user=%s role=%s photo=%s", ident.user_id, ident.role.value, bool(payload.photo_b64))
    reponse = repondre(question, ident.role, payload.photo_b64)
    return reponse.model_dump()


def create_bot_app():
    """Petite app sans chargement des modèles, pour les tests d'identité."""
    from fastapi import FastAPI

    api = FastAPI()
    api.include_router(router)
    return api
