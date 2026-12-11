
"""
CarbonViz-AI — Test d'intégration MCP.

Vérifie la découverte et l'exécution des outils
via le protocole MCP et le transport stdio.
"""

import asyncio
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient


BASE_DIR = Path(__file__).resolve().parent
SERVER_PATH = BASE_DIR / "mcp_carbonviz_server.py"


async def main():

    print("=" * 60)
    print("CARBONVIZ-AI — TEST DE CONNEXION MCP")
    print("=" * 60)

    print("\nInterpréteur Python :", sys.executable)
    print("Serveur MCP :", SERVER_PATH)

    assert SERVER_PATH.is_file(), "Serveur MCP introuvable"

    # Configuration du client MCP
    client = MultiServerMCPClient({
        "carbonviz": {
            "command": sys.executable,
            "args": [str(SERVER_PATH)],
            "transport": "stdio"
        }
    })

    # Découverte des outils
    print("\n[1] Découverte des outils MCP")

    tools = await client.get_tools()

    print(f"\nNombre d'outils détectés : {len(tools)}")

    for index, tool in enumerate(tools, start=1):
        print(f"  {index}. {tool.name}")

    # Vérification des outils attendus
    expected_tools = {
        "get_dataset_info",
        "get_top_emitters",
        "get_country_history",
        "compare_countries",
        "get_country_statistics"
    }

    detected_tools = {tool.name for tool in tools}

    assert detected_tools == expected_tools, (
        f"Outils inattendus ou manquants : "
        f"{detected_tools ^ expected_tools}"
    )

    print("\n[OK] Les cinq outils sont détectés.")

    tools_by_name = {
        tool.name: tool
        for tool in tools
    }

    # Premier appel via MCP
    print("\n[2] Appel de get_dataset_info")

    result = await tools_by_name[
        "get_dataset_info"
    ].ainvoke({})

    print(result)

    # Deuxième appel via MCP avec paramètres
    print("\n[3] Appel de get_top_emitters")

    result = await tools_by_name[
        "get_top_emitters"
    ].ainvoke({
        "year": 2023,
        "metric": "co2",
        "limit": 3
    })

    print(result)

    # Troisième appel via MCP
    print("\n[4] Appel de get_country_statistics")

    result = await tools_by_name[
        "get_country_statistics"
    ].ainvoke({
        "country": "France",
        "start_year": 1990,
        "end_year": 2025,
        "metric": "co2"
    })

    print(result)

    print("\n" + "=" * 60)
    print("TEST DE COMMUNICATION MCP TERMINÉ")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
