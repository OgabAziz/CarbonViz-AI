
# ============================================================
# CarbonViz-AI — Interface Streamlit
# Auteur : Abdelaziz OGAB
# Master 2 — Agentic DataViz
# ============================================================

import asyncio
import json
import time
import uuid

import streamlit as st

from agent import run_agent, MODEL_NAME
from viz import build_dashboard


# ============================================================
# 1. CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="CarbonViz-AI",
    page_icon="🌍",
    layout="wide",
)

DEFAULT_PARAMS = {
    "country": "France",
    "year": 2023,
    "start_year": 1990,
    "end_year": 2025,
    "top_n": 10,
}


# ============================================================
# 2. ETAT DE LA SESSION
# ============================================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "dashboard_params" not in st.session_state:
    st.session_state.dashboard_params = DEFAULT_PARAMS.copy()

if "dashboard" not in st.session_state:
    st.session_state.dashboard = None


# ============================================================
# 3. FONCTIONS UTILITAIRES
# ============================================================

def update_dashboard(params):
    """Construit et actualise le dashboard."""

    figure = build_dashboard(**params)

    st.session_state.dashboard = figure
    st.session_state.dashboard_params = params


def display_steps(steps):
    """Affiche les appels et résultats des outils."""

    if not steps:
        return

    with st.expander("🔍 Traces d'exécution"):

        for step in steps:

            tool = step.get("tool", "Inconnu")

            if step["type"] == "tool_call":

                st.markdown(f"**Appel : `{tool}`**")
                st.json(step["args"])

            elif step["type"] == "tool_result":

                st.markdown(f"**Résultat : `{tool}`**")

                content = step["content"]

                try:
                    st.json(json.loads(content), expanded=False)

                except (ValueError, TypeError):
                    st.write(content)


def display_message(message):
    """Affiche un message de la conversation."""

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message["role"] == "assistant":

            st.caption(
                f"Temps de réponse : {message['duration']:.1f} s"
            )

            display_steps(message["steps"])


# ============================================================
# 4. BARRE LATERALE
# ============================================================

with st.sidebar:

    st.title("🌍 CarbonViz-AI")

    st.caption("Master 2 — Agentic DataViz")

    st.divider()

    st.subheader("Configuration")

    st.markdown(f"**Modèle local :** `{MODEL_NAME}`")
    st.markdown("**Source :** Our World in Data")

    st.divider()

    st.subheader("Jeu de données")

    st.metric("Observations", "48 481")
    st.metric("Pays et territoires", "224")
    st.metric("Période", "1750–2025")

    st.divider()

    with st.expander("Outils analytiques"):

        st.markdown("""
        - `get_dataset_info`
        - `get_top_emitters`
        - `get_country_history`
        - `compare_countries`
        - `get_country_statistics`
        - `make_dashboard`
        """)

    if st.button("Nouvelle conversation"):

        st.session_state.messages = []
        st.session_state.thread_id = str(uuid.uuid4())

        st.rerun()

    st.divider()

    st.caption("Abdelaziz OGAB — 2026")


# ============================================================
# 5. EN-TETE
# ============================================================

st.title("🌍 CarbonViz-AI")

st.markdown(
    "Assistant intelligent d'analyse et de "
    "visualisation des émissions mondiales de CO₂."
)

st.caption("Ollama · LangGraph · MCP · DuckDB · Plotly")

st.divider()

tab_chat, tab_dashboard = st.tabs([
    "💬 Assistant IA",
    "📊 Dashboard",
])


# ============================================================
# 6. ASSISTANT CONVERSATIONNEL
# ============================================================

with tab_chat:

    st.subheader("Assistant analytique")

    if not st.session_state.messages:

        st.info(
            "Posez une question sur les émissions de CO₂ "
            "ou demandez la génération d'un dashboard."
        )

        with st.expander("Exemples de questions"):

            st.markdown("""
            - Quels sont les 10 plus grands émetteurs
              de CO₂ en 2023 ?
            - Comment les émissions françaises ont-elles
              évolué depuis 1990 ?
            - Quels pays émettent le plus de CO₂
              par habitant en 2023 ?
            - Génère un dashboard sur la France
              entre 1990 et 2025.
            """)

    for message in st.session_state.messages:
        display_message(message)

    question = st.chat_input(
        "Posez votre question..."
    )

    if question:

        st.session_state.messages.append({
            "role": "user",
            "content": question,
        })

        with st.chat_message("user"):
            st.markdown(question)

        start = time.perf_counter()
        steps = []

        with st.spinner("Analyse en cours..."):

            try:

                response, steps = asyncio.run(
                    run_agent(
                        question,
                        st.session_state.thread_id,
                    )
                )

                # Actualisation après génération par l'agent
                for step in steps:

                    if (
                        step["type"] == "tool_result"
                        and step.get("tool") == "make_dashboard"
                        and step.get("status") != "error"
                        and "Dashboard généré avec succès."
                        in str(step.get("content", ""))
                    ):

                        for call in steps:

                            if (
                                call["type"] == "tool_call"
                                and call.get("id") == step.get("id")
                            ):

                                params = {
                                    **DEFAULT_PARAMS,
                                    **call["args"],
                                }

                                try:
                                    update_dashboard(params)

                                    response += (
                                        "\n\nLe dashboard est disponible "
                                        "dans l'onglet Dashboard."
                                    )

                                except Exception as exc:
                                    response += (
                                        f"\n\nErreur d'affichage : {exc}"
                                    )

            except Exception as exc:

                response = f"Erreur lors de l'analyse : {exc}"

        message = {
            "role": "assistant",
            "content": response,
            "steps": steps,
            "duration": time.perf_counter() - start,
        }

        st.session_state.messages.append(message)

        display_message(message)


# ============================================================
# 7. DASHBOARD INTERACTIF
# ============================================================

with tab_dashboard:

    st.subheader("Dashboard des émissions de CO₂")

    params = st.session_state.dashboard_params

    with st.expander("⚙️ Personnaliser le dashboard"):

        with st.form("dashboard_form"):

            country = st.text_input(
                "Pays",
                value=params["country"],
            )

            col1, col2 = st.columns(2)

            with col1:

                year = st.number_input(
                    "Année des classements",
                    1750, 2025,
                    int(params["year"]),
                )

                start_year = st.number_input(
                    "Début de la période",
                    1750, 2025,
                    int(params["start_year"]),
                )

            with col2:

                top_n = st.number_input(
                    "Nombre de pays",
                    1, 20,
                    int(params["top_n"]),
                )

                end_year = st.number_input(
                    "Fin de la période",
                    1750, 2025,
                    int(params["end_year"]),
                )

            submitted = st.form_submit_button(
                "Générer le dashboard"
            )

        if submitted:

            try:

                update_dashboard({
                    "country": country.strip(),
                    "year": int(year),
                    "start_year": int(start_year),
                    "end_year": int(end_year),
                    "top_n": int(top_n),
                })

                st.success("Dashboard actualisé.")

            except Exception as exc:
                st.error(str(exc))

    # Dashboard initial
    if st.session_state.dashboard is None:

        try:
            update_dashboard(DEFAULT_PARAMS.copy())

        except Exception as exc:
            st.error(str(exc))

    if st.session_state.dashboard is not None:

        figure = st.session_state.dashboard

        st.plotly_chart(
            figure,
            use_container_width=True,
        )

        st.download_button(
            "⬇️ Télécharger le dashboard HTML",
            data=figure.to_html(
                full_html=True,
                include_plotlyjs=True,
            ),
            file_name="carbonviz_dashboard.html",
            mime="text/html",
        )

    st.caption(
        "Source : Our World in Data — Global Carbon Budget (2026). "
        "Émissions hors changements d'utilisation des terres."
    )


# ============================================================
# 8. PIED DE PAGE
# ============================================================

st.divider()

st.caption(
    "CarbonViz-AI | Abdelaziz OGAB | Master 2 — Agentic DataViz"
)
