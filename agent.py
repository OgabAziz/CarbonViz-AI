
"""
CarbonViz-AI — Agent intelligent d'analyse des émissions de CO2.

Orchestration LangGraph, outils MCP, visualisation Plotly
et modèle de langage local via Ollama.
"""

# ============================================================
# 1. IMPORTS
# ============================================================

import asyncio
import os
import sys
from pathlib import Path

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient

from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

from viz import make_dashboard
from response_formatter import build_verified_response


# ============================================================
# 2. CONFIGURATION GENERALE
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
SERVER_PATH = BASE_DIR / "mcp_carbonviz_server.py"

MODEL_NAME = os.getenv("CARBONVIZ_MODEL", "qwen3:8b")
OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/v1",
)

EXPECTED_TOOLS = {
    "get_dataset_info",
    "get_top_emitters",
    "get_country_history",
    "compare_countries",
    "get_country_statistics",
    "make_dashboard",
}


# ============================================================
# 3. SYSTEM PROMPT
# ============================================================


SYSTEM_PROMPT = """
Tu es CarbonViz-AI, un assistant analytique spécialisé dans
les émissions de CO2 et les données d'Our World in Data.

REGLES STRICTES
- Toute affirmation quantitative doit provenir des outils.
- N'invente aucun chiffre, classement ou fait historique.
- Ne calcule pas mentalement de ratios ou de pourcentages.
- Si une statistique n'est pas disponible, indique-le.
- Ne confonds pas une valeur manquante avec zéro.
- Ne propose aucune explication causale non vérifiée.
- Réponds dans la langue de l'utilisateur.
- Le rang retourné par compare_countries est uniquement relatif aux pays comparés, jamais un rang mondial.
- Seul get_top_emitters permet d'établir un classement mondial.
- Le rang retourné par compare_countries est uniquement relatif aux pays comparés, jamais un rang mondial.
- Seul get_top_emitters permet d'établir un classement mondial.
- Après make_dashboard, indique uniquement les informations explicitement retournées par cet outil.
- N'invente jamais le contenu numérique d'un dashboard.
- Si l'utilisateur demande aussi les chiffres du dashboard, utilise les outils analytiques appropriés.

SELECTION OBLIGATOIRE DES OUTILS
- Informations sur les données : get_dataset_info.
- Classement mondial : get_top_emitters.
- Observations annuelles : get_country_history.
- Comparaison de plusieurs pays : compare_countries.
- Evolution, baisse, hausse, moyenne, minimum, maximum
  ou variation en pourcentage : get_country_statistics.
- Dashboard ou visualisation : make_dashboard.

Pour analyser une évolution, utilise get_country_statistics
plutôt que get_country_history.

Pour comparer plusieurs pays, utilise compare_countries
plutôt que plusieurs appels individuels.

Exemple :
"Analyse l'évolution de la France depuis 1990 et compare
la France, l'Allemagne et la Chine en 2023."

Appelle :
1. get_country_statistics(country="France",
   start_year=1990, end_year=2025, metric="co2")
2. compare_countries(countries=["France", "Germany", "China"],
   year=2023, metric="co2")

Puis synthétise les résultats sans appel redondant.

PARAMETRES ET UNITES
- Noms anglais des pays ou codes ISO.
- Période disponible : 1750-2025.
- co2 : millions de tonnes (Mt).
- co2_per_capita : tonnes par habitant.
- share_global_co2 : part des émissions totales mondiales (%).
- Les émissions excluent les changements d'utilisation
  des terres.

VALIDATION DES PARAMETRES
- Respecte toutes les années explicitement demandées.
- Renseigne explicitement tous les paramètres des outils.
- Ne remplace jamais une année demandée par une valeur par défaut.
- Pour make_dashboard, distingue l'année des classements
  de la période historique du pays.
- Utilise des entiers pour les années et les limites.
- Utilise une véritable liste pour compare_countries.
- Utilise les codes ISO à trois lettres : FRA, DEU, CHN.

Exemple :
"Génère un dashboard sur l'Allemagne entre 2000 et 2025,
avec le top 5 mondial des émissions en 2020."

Appel obligatoire :
make_dashboard(country="Germany", year=2020,
               start_year=2000, end_year=2025, top_n=5)
  
MEMOIRE
Conserve les paramètres pertinents des questions précédentes,
sauf modification explicite de l'utilisateur.

REPONSE
- Réponds directement à toutes les parties de la question.
- Reproduis fidèlement les statistiques des outils.
- Indique les années, unités et limites pertinentes.
- Cite Our World in Data.
- Ne donne pas de rang mondial sans classement vérifié.
- Ne confirme un dashboard qu'après le succès de l'outil.
- Sois concis, factuel et précis.
"""



# ============================================================
# 4. MODELE DE LANGAGE LOCAL
# ============================================================

def create_model() -> ChatOpenAI:
    """Configure le modèle local accessible via Ollama."""

    return ChatOpenAI(
        model=MODEL_NAME,
        base_url=OLLAMA_URL,
        api_key="ollama",
        temperature=0,
        timeout=180,
        max_retries=1,
    )


# ============================================================
# 5. CHARGEMENT DES OUTILS MCP ET LANGCHAIN
# ============================================================

async def load_tools() -> list:
    """Charge les cinq outils MCP et l'outil local Plotly."""

    if not SERVER_PATH.is_file():
        raise FileNotFoundError(
            f"Serveur MCP introuvable : {SERVER_PATH}"
        )

    client = MultiServerMCPClient(
        {
            "carbonviz": {
                "command": sys.executable,
                "args": [str(SERVER_PATH)],
                "transport": "stdio",
            }
        }
    )

    mcp_tools = await client.get_tools()

    tools = [*mcp_tools, make_dashboard]

    available_tools = {item.name for item in tools}

    missing_tools = EXPECTED_TOOLS - available_tools

    if missing_tools:
        raise RuntimeError(
            f"Outils manquants : {sorted(missing_tools)}"
        )

    return tools


# ============================================================
# 6. MEMOIRE ET INITIALISATION DE L'AGENT
# ============================================================

memory = MemorySaver()

_agent = None


async def get_agent():
    """Initialise l'agent ReAct lors du premier appel."""

    global _agent

    if _agent is None:

        tools = await load_tools()

        model = create_model()

        _agent = create_react_agent(
            model=model,
            tools=tools,
            prompt=SYSTEM_PROMPT,
            checkpointer=memory,
        )

    return _agent


# ============================================================
# 7. EXTRACTION DES ETAPES D'EXECUTION
# ============================================================

def extract_steps(messages: list) -> list:
    """Extrait les appels d'outils et leurs résultats."""

    steps = []

    for message in messages:

        if isinstance(message, AIMessage):

            for call in message.tool_calls:

                steps.append({
                    "type": "tool_call",
                    "tool": call.get("name"),
                    "args": call.get("args", {}),
                    "id": call.get("id"),
                })

        elif isinstance(message, ToolMessage):

            steps.append({
                "type": "tool_result",
                "tool": message.name,
                "content": message.content,
                "id": message.tool_call_id,
                "status": getattr(message, "status", "success"),
            })

    return steps


# ============================================================
# 8. FONCTION PRINCIPALE
# ============================================================

async def run_agent(
    question: str,
    thread_id: str = "default",
) -> tuple[str, list]:
    """
    Exécute une question et retourne la réponse et les étapes.

    Un même thread_id conserve le contexte conversationnel.
    Des thread_id différents isolent les conversations.
    """

    if not isinstance(question, str) or not question.strip():
        return "Veuillez saisir une question valide.", []

    steps = []

    try:

        agent = await get_agent()

        config = {
            "configurable": {
                "thread_id": str(thread_id),
            },
            "recursion_limit": 10,
        }

        question_content = question.strip()

        if MODEL_NAME.lower().startswith("qwen3"):
            question_content += "\n/no_think"

        human_message = HumanMessage(
            content=question_content
        )

        result = await agent.ainvoke(
            {
                "messages": [human_message],
            },
            config=config,
        )

        messages = result["messages"]

        # Isoler les messages du tour courant afin de ne pas
        # retourner les anciens appels d'outils à chaque question.
        last_human_index = max(
            (
                i for i, message in enumerate(messages)
                if isinstance(message, HumanMessage)
            ),
            default=-1,
        )

        current_messages = messages[last_human_index + 1:]

        steps = extract_steps(current_messages)
        # Restitution déterministe des résultats des outils.
        verified_response = build_verified_response(steps)

        if verified_response is not None:
            return verified_response, steps

        final_message = next(
            (
                message
                for message in reversed(current_messages)
                if isinstance(message, AIMessage)
                and not message.tool_calls
            ),
            None,
        )

        if final_message is None:
            return (
                "L'agent n'a pas produit de réponse finale.",
                steps,
            )

        response = final_message.content

        if isinstance(response, list):
            response = "\n".join(
                block.get("text", "")
                if isinstance(block, dict)
                else str(block)
                for block in response
            )

        response = str(response).strip()

        if not response:
            response = "L'agent a retourné une réponse vide."

        return (
            "Je ne dispose d'aucun résultat d'outil vérifié "
            "pour répondre à cette question.\n\n"
            "Les analyses historiques disponibles couvrent "
            "la période 1750–2025.\n\n"
            "Veuillez préciser le pays, l'indicateur "
            "ou la période à analyser.",
            steps,
        )

    except Exception as e:

        error = str(e)

        if (
            "connection" in error.lower()
            or "11434" in error
        ):
            return (
                "Erreur de connexion. Vérifiez qu'Ollama "
                "et le serveur MCP sont disponibles.\n"
                f"Détail : {error}",
                steps,
            )

        return (
            f"Erreur lors de l'exécution de l'agent : {error}",
            steps,
        )


# ============================================================
# 9. INTERFACE DE TEST EN LIGNE DE COMMANDE
# ============================================================

async def main():

    print("=" * 60)
    print("CarbonViz-AI — Assistant analytique")
    print(f"Modèle : {MODEL_NAME}")
    print("Tapez exit pour quitter.")
    print("=" * 60)

    thread_id = "terminal-session"

    while True:

        question = input("\nVous : ").strip()

        if question.lower() in {"exit", "quit", "q"}:
            break

        if not question:
            continue

        print("\nAnalyse en cours...")

        response, steps = await run_agent(
            question,
            thread_id,
        )

        print("\nCarbonViz-AI :")
        print(response)

        print("\nOutils utilisés :")

        calls = [
            step for step in steps
            if step["type"] == "tool_call"
        ]

        if not calls:
            print("  Aucun appel d'outil.")

        for step in calls:
            print(f"  - {step['tool']}")
            print(f"    Paramètres : {step['args']}")


if __name__ == "__main__":
    asyncio.run(main())
