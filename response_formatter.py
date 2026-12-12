
"""
CarbonViz-AI — Couche de restitution déterministe.

Construit les réponses analytiques à partir des résultats
réels des outils, sans génération numérique par le LLM.
"""

import json


SOURCE = "Our World in Data — Global Carbon Budget (2026)"


def normalize_content(content):
    """Normalise les résultats MCP et LangChain."""

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return "\n".join(
            item.get("text", "")
            if isinstance(item, dict)
            else str(item)
            for item in content
        )

    if isinstance(content, dict):
        return json.dumps(content, ensure_ascii=False)

    return str(content)


def format_number(value, decimals=3):
    """Formate un nombre selon les conventions françaises."""

    if value is None:
        return "Non disponible"

    if not isinstance(value, (int, float)):
        return str(value)

    return (
        f"{value:,.{decimals}f}"
        .replace(",", " ")
        .replace(".", ",")
    )


def format_dataset_info(data):
    """Présente les métadonnées du dataset."""

    lines = [
        "### Informations sur le jeu de données",
        "",
        f"- **Dataset :** {data['dataset']}",
        f"- **Observations :** {format_number(data['observations'], 0)}",
        f"- **Variables :** {data['nombre_variables']}",
        f"- **Pays et territoires :** {data['pays_et_territoires']}",
        f"- **Période :** {data['premiere_annee']}–{data['derniere_annee']}",
        "",
        "#### Indicateurs disponibles",
        "",
        "| Indicateur | Unité |",
        "|---|---|",
    ]

    for name, unit in data.get("indicateurs", {}).items():
        lines.append(f"| {name} | {unit} |")

    lines.append("\n**Limites :**")

    for limitation in data.get("limites", []):
        lines.append(f"- {limitation}")

    lines.append(f"\n**Source :** {data.get('source', SOURCE)}")

    return "\n".join(lines)


def format_ranking(data):
    """Présente un classement mondial vérifié."""

    metric = data["indicateur"]
    unit = data["unite"]
    year = data["annee"]

    label = (
        "Émissions de CO₂ par habitant"
        if metric == "co2_per_capita"
        else "Émissions totales de CO₂"
    )

    lines = [
        f"### {label} — {year}",
        "",
        "| Rang | Pays ou territoire | Valeur |",
        "|---:|---|---:|",
    ]

    for row in data["classement"]:

        value = format_number(row["valeur"])

        lines.append(
            f"| {row['rang']} | {row['pays']} "
            f"| {value} {unit} |"
        )

    lines.append(
        f"\n**Nombre de résultats :** "
        f"{data['nombre_resultats']}"
    )

    return "\n".join(lines)


def format_history(data):
    """Présente les observations historiques disponibles."""

    lines = [
        f"### Historique — {data['pays']}",
        "",
        f"**Indicateur :** {data['indicateur']}",
        f"**Unité :** {data['unite']}",
        "",
        "| Année | Valeur |",
        "|---:|---:|",
    ]

    for row in data["historique"]:
        lines.append(
            f"| {row['annee']} "
            f"| {format_number(row['valeur'])} |"
        )

    lines.extend([
        "",
        f"- Valeurs disponibles : {data['valeurs_disponibles']}",
        f"- Valeurs manquantes : {data['valeurs_manquantes']}",
        f"- Années sans observation : {data['annees_sans_observation']}",
    ])

    return "\n".join(lines)


def format_comparison(data):
    """Présente un classement relatif aux pays comparés."""

    lines = [
        f"### Comparaison des pays — {data['annee']}",
        "",
        f"**Indicateur :** {data['indicateur']}",
        "",
        "| Rang parmi les pays comparés | Pays | Valeur |",
        "|---:|---|---:|",
    ]

    for row in data["comparaison"]:

        lines.append(
            f"| {row['rang']} | {row['pays']} "
            f"| {format_number(row['valeur'])} "
            f"{data['unite']} |"
        )

    lines.append(
        "\nCe classement concerne uniquement les pays "
        "comparés. Il ne constitue pas un classement mondial."
    )

    if data.get("donnees_indisponibles"):

        lines.append("\n**Données indisponibles :**")

        for item in data["donnees_indisponibles"]:

            if isinstance(item, dict):
                details = " — ".join(
                    str(value) for value in item.values()
                )
            else:
                details = str(item)

            lines.append(f"- {details}")

    if not data.get("comparaison_complete", False):
        lines.append("\nLa comparaison est incomplète.")

    return "\n".join(lines)


def format_statistics(data):
    """Présente les statistiques calculées par DuckDB."""

    stats = data["statistiques"]
    evolution = data["evolution"]
    quality = data["qualite_donnees"]
    period = data["periode_demandee"]
    unit = data["unite"]

    lines = [
        f"### Analyse statistique — {data['pays']}",
        "",
        f"**Période demandée :** {period['debut']}–{period['fin']}",
        f"**Indicateur :** {data['indicateur']}",
        f"**Unité :** {unit}",
        "",
        "| Indicateur statistique | Valeur |",
        "|---|---:|",
        f"| Moyenne | {format_number(stats['moyenne'])} |",
        f"| Médiane | {format_number(stats['mediane'])} |",
        f"| Écart-type | {format_number(stats['ecart_type_population'])} |",
        f"| Minimum ({stats['minimum']['annee']}) | "
        f"{format_number(stats['minimum']['valeur'])} |",
        f"| Maximum ({stats['maximum']['annee']}) | "
        f"{format_number(stats['maximum']['valeur'])} |",
        "",
        "#### Évolution",
        "",
        f"- Première valeur ({evolution['premiere_annee_disponible']}) : "
        f"{format_number(evolution['premiere_valeur'])} {unit}",
        f"- Dernière valeur ({evolution['derniere_annee_disponible']}) : "
        f"{format_number(evolution['derniere_valeur'])} {unit}",
    ]

    absolute = evolution.get("variation_absolue")
    relative = evolution.get("variation_relative_pct")

    if absolute is not None:
        lines.append(
            f"- Variation absolue : "
            f"{format_number(absolute)} {unit}"
        )
    else:
        lines.append("- Variation absolue : non calculable.")

    if relative is not None:
        lines.append(
            f"- **Variation relative : "
            f"{format_number(relative)} %**"
        )

        if relative < 0:
            lines.append("- Tendance entre les deux bornes : baisse.")
        elif relative > 0:
            lines.append("- Tendance entre les deux bornes : hausse.")
        else:
            lines.append("- Tendance entre les deux bornes : stable.")

    else:
        lines.append("- Variation relative : non calculable.")

    lines.extend([
        "",
        "#### Qualité des données",
        "",
        f"- Valeurs disponibles : {quality['valeurs_disponibles']}",
        f"- Valeurs manquantes : {quality['valeurs_manquantes']}",
        f"- Couverture : {format_number(quality['couverture_pct'], 2)} %",
    ])

    for warning in data.get("avertissements", []):
        lines.append(f"- Attention : {warning}")

    return "\n".join(lines)


FORMATTERS = {
    "get_dataset_info": format_dataset_info,
    "get_top_emitters": format_ranking,
    "get_country_history": format_history,
    "compare_countries": format_comparison,
    "get_country_statistics": format_statistics,
}


def build_verified_response(steps):
    """
    Construit une réponse à partir des résultats du tour courant.

    Ne réutilise pas les affirmations numériques du LLM.
    Retourne None si aucun résultat d'outil n'est disponible.
    """

    calls = {
        step.get("id"): step
        for step in steps
        if step.get("type") == "tool_call"
        and step.get("id")
    }

    sections = []

    for step in steps:

        if step.get("type") != "tool_result":
            continue

        call = calls.get(step.get("id"), {})
        tool_name = step.get("tool") or call.get("tool")

        content = normalize_content(
            step.get("content", "")
        ).strip()

        if step.get("status") == "error":

            sections.append(
                f"### Erreur de l'outil `{tool_name}`\n\n"
                f"{content}"
            )

            continue

        if tool_name == "make_dashboard":

            if content.startswith(
                "Dashboard généré avec succès."
            ):

                sections.append(
                    "### Dashboard généré\n\n"
                    + content
                )

            else:

                sections.append(
                    "### Échec de génération du dashboard\n\n"
                    + content
                )

            continue

        try:
            data = json.loads(content)

            if not isinstance(data, dict):
                raise ValueError("Format JSON inattendu.")

            if "error" in data:

                sections.append(
                    "### Données indisponibles ou requête invalide\n\n"
                    + str(data["error"])
                )

                continue

            formatter = FORMATTERS.get(tool_name)

            if formatter is None:
                raise ValueError("Outil non reconnu.")

            sections.append(formatter(data))

        except (ValueError, KeyError, TypeError) as error:

            sections.append(
                f"### Résultat non interprétable — `{tool_name}`\n\n"
                f"Le résultat n'a pas pu être formaté : {error}.\n\n"
                "Consultez la trace d'exécution pour vérifier "
                "le résultat brut."
            )

    if not sections:
        return None

    sections.append(
        "---\n"
        "**Source des données d'émissions :** " + SOURCE + ".\n\n"
        "Les émissions de CO₂ excluent les changements "
        "d'utilisation des terres. Les agrégats géographiques "
        "sont exclus des classements."
    )

    return "\n\n".join(sections)
