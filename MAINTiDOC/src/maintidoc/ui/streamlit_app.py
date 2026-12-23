"""Interface Streamlit : affichage métier, sans jargon informatique."""

from __future__ import annotations

import base64
import os
from pathlib import Path

import httpx
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
API_URL = os.getenv("MAINTIDOC_API_URL", "http://127.0.0.1:8001")
ROOT = Path(__file__).resolve().parents[3]

ROLES = {
    "operateur": "Opérateur (lecture)",
    "technicien": "Technicien",
    "superviseur": "Superviseur",
}

st.set_page_config(page_title="MAINTiDOC", layout="centered")
st.title("MAINTiDOC")
st.caption("Assistant pour les manuels de maintenance. Aucun pilotage de machine.")

with st.sidebar:
    st.subheader("Votre profil")
    role_label = st.selectbox("Rôle", options=list(ROLES.values()), index=1)
    role = next(code for code, label in ROLES.items() if label == role_label)
    user_id = st.text_input("Votre nom", value="tech-demo")
    st.divider()
    st.caption("Posez une question sur un manuel, ou préparez un ticket.")

onglet_doc, onglet_gmao = st.tabs(["Poser une question", "Ticket GMAO"])


def message_erreur(exc: Exception) -> str:
    if isinstance(exc, httpx.HTTPStatusError):
        return "La demande n'a pas pu être traitée. Vérifiez votre question et réessayez."
    return "Le service est momentanément indisponible. Réessayez dans un instant."


def afficher_doc(data: dict) -> None:
    clarification = data.get("clarification")
    uncertainty = data.get("uncertainty")
    if clarification or uncertainty == "high":
        st.warning(
            clarification
            or "Les informations du manuel sont insuffisantes. Précisez l'équipement ou la page."
        )
    elif uncertainty == "medium":
        st.info("Réponse partielle : vérifiez aussi le manuel si besoin.")
    else:
        st.success("Réponse basée sur les manuels.")

    st.markdown("### Réponse")
    st.write(data.get("answer", ""))

    citations = data.get("citations") or []
    figures = [
        cite
        for cite in citations
        if cite.get("modality") == "image" and cite.get("image_path")
    ]
    if figures:
        st.markdown("### Figure du manuel")
        for cite in figures:
            local = Path(cite["image_path"])
            if not local.is_absolute():
                local = ROOT / cite["image_path"]
            if local.exists():
                st.image(
                    str(local),
                    caption=f"{cite.get('title', 'Manuel')} — page {cite.get('page', '?')}",
                )

    st.markdown("### Où trouver ça dans le manuel")
    if not citations:
        st.info("Aucune page citée.")
        return
    for cite in citations:
        titre = cite.get("title") or "Manuel"
        page = cite.get("page", "?")
        st.markdown(f"- **{titre}**, page **{page}**")
        excerpt = (cite.get("excerpt") or "").strip()
        if excerpt and "description clip" not in excerpt.casefold():
            st.caption(excerpt[:180] + ("…" if len(excerpt) > 180 else ""))


with onglet_doc:
    st.write("Posez votre question. Vous pouvez joindre une photo de l'équipement.")
    question = st.text_area(
        "Votre question",
        height=90,
        placeholder="Ex. : Quelles précautions avant d'ouvrir un variateur Danfoss ?",
        key="q_doc",
    )
    photo = st.file_uploader("Photo (optionnel)", type=["png", "jpg", "jpeg", "webp"])
    if st.button("Obtenir une réponse", type="primary") and (question.strip() or photo):
        payload = {
            "question": question.strip()
            or "Que montre cette photographie d'équipement ?",
            "user_id": user_id.strip() or "tech-demo",
            "role": role,
        }
        if photo is not None:
            payload["photo_b64"] = base64.b64encode(photo.getvalue()).decode("ascii")
            st.image(photo, caption="Photo envoyée", width=240)
        with st.spinner("Recherche dans les manuels…"):
            try:
                response = httpx.post(f"{API_URL}/ask", json=payload, timeout=420.0)
                response.raise_for_status()
                afficher_doc(response.json())
            except httpx.HTTPError as exc:
                st.error(message_erreur(exc))

with onglet_gmao:
    st.write(
        "Consulte l'historique puis prépare un ticket. "
        "La création exige **Approuver le ticket**."
    )
    q_gmao = st.text_area(
        "Demande",
        value="Voyant sur VLT FC 302, consulter l'historique et préparer un ticket.",
        key="q_gmao",
    )
    eq = st.text_input("Équipement (optionnel)", value="VLT-FC302-01")
    if st.button("Consulter GMAO"):
        try:
            response = httpx.post(
                f"{API_URL}/workflow",
                json={
                    "question": q_gmao.strip() or "Consulter l'historique.",
                    "user_id": user_id.strip() or "tech-demo",
                    "role": role,
                    "equipment_id": eq.strip(),
                },
                timeout=60.0,
            )
            response.raise_for_status()
            st.session_state["gmao"] = response.json()
            st.rerun()
        except httpx.HTTPError as exc:
            st.error(message_erreur(exc))

    data = st.session_state.get("gmao")
    if data:
        st.caption(f"Statut : {data.get('status')}")
        st.text(data.get("historique") or "")
        st.text(data.get("tickets_ouverts") or "")
        if data.get("draft_title"):
            st.subheader("Brouillon")
            st.write(data["draft_title"])
            st.text(data.get("draft_description") or "")
        if data.get("message"):
            st.info(data["message"])
        if data.get("ticket"):
            st.success(data["ticket"])
        if data.get("status") == "pending_approval":
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Approuver le ticket"):
                    try:
                        r = httpx.post(
                            f"{API_URL}/workflow/resume",
                            json={
                                "thread_id": data["thread_id"],
                                "approved": True,
                                "user_id": user_id.strip() or "tech-demo",
                            },
                            timeout=30.0,
                        )
                        r.raise_for_status()
                        st.session_state["gmao"] = r.json()
                        st.rerun()
                    except httpx.HTTPError as exc:
                        st.error(message_erreur(exc))
            with c2:
                if st.button("Refuser"):
                    try:
                        r = httpx.post(
                            f"{API_URL}/workflow/resume",
                            json={
                                "thread_id": data["thread_id"],
                                "approved": False,
                                "user_id": user_id.strip() or "tech-demo",
                            },
                            timeout=30.0,
                        )
                        r.raise_for_status()
                        st.session_state["gmao"] = r.json()
                        st.rerun()
                    except httpx.HTTPError as exc:
                        st.error(message_erreur(exc))
