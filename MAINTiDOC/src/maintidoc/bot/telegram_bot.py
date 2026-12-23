"""Bot Telegram : questions, photos, historique et tickets avec approbation.

Le bot ne décide pas du rôle. Il envoie l'identifiant Telegram à l'API,
qui lit data/identites.yaml.
"""

from __future__ import annotations

import base64
import logging

import httpx
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from maintidoc.config import get_settings

logger = logging.getLogger("maintidoc.telegram")
LIMITE = 3500


def _client() -> httpx.Client:
    reglages = get_settings()
    return httpx.Client(
        base_url=reglages.maintidoc_api_url.rstrip("/"),
        headers={"X-Bot-Secret": reglages.bot_shared_secret},
        timeout=420.0,
    )


def _texte(reponse: httpx.Response) -> str:
    if reponse.status_code < 400:
        return ""
    try:
        detail = str(reponse.json().get("detail", ""))
    except Exception:
        detail = ""
    if reponse.status_code == 401:
        return "Accès refusé."
    if reponse.status_code == 403:
        if "non autorisé" in detail.casefold():
            return "Votre compte n'est pas autorisé. Demandez l'accès à l'administrateur."
        if "même utilisateur" in detail.casefold():
            return "Seul l'auteur du brouillon peut approuver."
        if "Limite" in detail:
            return "Trop de demandes. Réessayez dans quelques minutes."
        return "Action non autorisée pour votre rôle."
    if reponse.status_code == 429:
        return "Trop de demandes. Réessayez dans quelques minutes."
    return "La demande n'a pas pu être traitée. Réessayez."


async def _envoyer(update: Update, texte: str) -> None:
    message = update.effective_message
    if message is None:
        return
    morceaux = [texte[i : i + LIMITE] for i in range(0, max(len(texte), 1), LIMITE)]
    for morceau in morceaux:
        await message.reply_text(morceau)


def _uid(update: Update) -> int:
    utilisateur = update.effective_user
    if utilisateur is None:
        raise PermissionError("Message sans expéditeur.")
    return int(utilisateur.id)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _envoyer(
        update,
        "MAINTiDOC. Aucun pilotage de machine.\n"
        "/ask question\n"
        "/analyze puis une photo\n"
        "/history [equipement]\n"
        "/tickets [equipement]\n"
        "/create_ticket [equipement] demande\n"
        "/approve  /cancel\n"
        f"Ton identifiant Telegram : {_uid(update)}",
    )


async def ask(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    question = " ".join(context.args).strip()
    if not question:
        await _envoyer(update, "Usage : /ask Quelle est la procédure d'alignement NK ?")
        return
    await _question(update, question, None)


async def analyze(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    context.user_data["attente_photo"] = " ".join(context.args).strip()
    await _envoyer(update, "Envoie la photographie. La légende sert de question.")


async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if message is None or not message.photo:
        return
    fichier = await message.photo[-1].get_file()
    brut = await fichier.download_as_bytearray()
    question = (message.caption or context.user_data.pop("attente_photo", "") or "").strip()
    await _question(update, question, base64.b64encode(bytes(brut)).decode("ascii"))


async def _question(update: Update, question: str, photo_b64: str | None) -> None:
    with _client() as client:
        reponse = client.post(
            "/bot/ask",
            json={
                "telegram_user_id": _uid(update),
                "question": question,
                "photo_b64": photo_b64,
            },
        )
    erreur = _texte(reponse)
    if erreur:
        await _envoyer(update, erreur)
        return
    data = reponse.json()
    lignes = [data.get("answer") or ""]
    if data.get("clarification"):
        lignes.append(data["clarification"])
    elif data.get("uncertainty") == "high":
        lignes.append("Les informations du manuel sont insuffisantes. Précisez l'équipement.")
    citations = data.get("citations") or []
    if citations:
        lignes.append("Manuel :")
        for cite in citations:
            lignes.append(f"- {cite.get('title')} — page {cite.get('page')}")
    await _envoyer(update, "\n".join(lignes))


async def history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _equipement(update, context, "/bot/history", "historique")


async def tickets_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _equipement(update, context, "/bot/tickets", "tickets_ouverts")


async def _equipement(update: Update, context: ContextTypes.DEFAULT_TYPE, chemin: str, champ: str) -> None:
    equipement = context.args[0] if context.args else ""
    question = " ".join(context.args[1:]) if len(context.args) > 1 else ""
    with _client() as client:
        reponse = client.post(
            chemin,
            json={
                "telegram_user_id": _uid(update),
                "equipment_id": equipement,
                "question": question,
            },
        )
    erreur = _texte(reponse)
    if erreur:
        await _envoyer(update, erreur)
        return
    data = reponse.json()
    await _envoyer(update, f"{data.get('equipment_id')}\n{data.get(champ, '')}")


async def create_ticket(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not context.args:
        await _envoyer(update, "Usage : /create_ticket VLT-FC302-01 voyant thermique")
        return
    equipement = context.args[0]
    question = " ".join(context.args[1:]).strip() or "Préparer un ticket"
    with _client() as client:
        reponse = client.post(
            "/bot/workflow",
            json={
                "telegram_user_id": _uid(update),
                "equipment_id": equipement,
                "question": question,
            },
        )
    erreur = _texte(reponse)
    if erreur:
        await _envoyer(update, erreur)
        return
    data = reponse.json()
    if data.get("status") == "pending_approval":
        context.user_data["thread_id"] = data["thread_id"]
        await _envoyer(
            update,
            "Brouillon (rien n'est créé tant que tu n'as pas /approve) :\n"
            f"{data.get('draft_title')}\n\n{data.get('draft_description')}\n\n"
            "/approve ou /cancel",
        )
        return
    await _envoyer(update, data.get("message") or "Consultation seule.")


async def _reprendre(update: Update, context: ContextTypes.DEFAULT_TYPE, approved: bool) -> None:
    thread_id = context.user_data.get("thread_id")
    if not thread_id:
        await _envoyer(update, "Aucun brouillon en attente.")
        return
    with _client() as client:
        reponse = client.post(
            "/bot/resume",
            json={
                "telegram_user_id": _uid(update),
                "thread_id": thread_id,
                "approved": approved,
            },
        )
    erreur = _texte(reponse)
    if erreur:
        await _envoyer(update, erreur)
        return
    context.user_data.pop("thread_id", None)
    data = reponse.json()
    await _envoyer(update, data.get("message") or data.get("ticket") or "Terminé.")


async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _reprendre(update, context, True)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await _reprendre(update, context, False)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    reglages = get_settings()
    if not reglages.telegram_bot_token:
        raise SystemExit("TELEGRAM_BOT_TOKEN manquant dans .env")
    if not reglages.bot_shared_secret:
        raise SystemExit("BOT_SHARED_SECRET manquant dans .env")
    application = Application.builder().token(reglages.telegram_bot_token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("ask", ask))
    application.add_handler(CommandHandler("analyze", analyze))
    application.add_handler(CommandHandler("history", history))
    application.add_handler(CommandHandler("tickets", tickets_cmd))
    application.add_handler(CommandHandler("create_ticket", create_ticket))
    application.add_handler(CommandHandler("approve", approve))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(MessageHandler(filters.PHOTO, photo))
    logger.info("telegram_pret api=%s", reglages.maintidoc_api_url)
    application.run_polling()


if __name__ == "__main__":
    main()
