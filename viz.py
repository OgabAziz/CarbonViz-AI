import json
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots
from langchain_core.tools import tool

from mcp_carbonviz_server import (
    get_top_emitters,
    get_country_history,
    get_country_statistics,
)


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

ASSETS_DIR = BASE_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

DASHBOARD_PATH = ASSETS_DIR / "dashboard.html"

SOURCE = "Our World in Data — Global Carbon Budget (2026)"

BACKGROUND_COLOR = "#0F172A"
PANEL_COLOR = "#1E293B"
TEXT_COLOR = "#F8FAFC"
MUTED_COLOR = "#94A3B8"
GRID_COLOR = "#334155"

GREEN_COLOR = "#10B981"
BLUE_COLOR = "#3B82F6"
ORANGE_COLOR = "#F97316"

# ============================================================
# VALIDATION DES PARAMETRES
# ============================================================

def validate_dashboard_parameters(
    country: str,
    year: int,
    start_year: int,
    end_year: int,
    top_n: int,
) -> None:
    """Valide les paramètres nécessaires à la génération du dashboard."""

    if not isinstance(country, str) or not country.strip():
        raise ValueError("Le nom du pays ne peut pas être vide.")

    if not 1750 <= year <= 2025:
        raise ValueError(
            "L'année du classement doit être comprise entre 1750 et 2025."
        )

    if not 1750 <= start_year <= end_year <= 2025:
        raise ValueError(
            "La période doit respecter : "
            "1750 <= start_year <= end_year <= 2025."
        )

    if not 1 <= top_n <= 20:
        raise ValueError(
            "Le nombre de pays doit être compris entre 1 et 20."
        )

# ============================================================
# DECODAGE DES REPONSES MCP
# ============================================================

def parse_tool_response(response: str, tool_name: str) -> dict:
    """Décode une réponse JSON et vérifie l'absence d'erreur."""

    try:
        data = json.loads(response)

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Réponse JSON invalide provenant de {tool_name}."
        ) from exc

    if not isinstance(data, dict):
        raise ValueError(
            f"Format de réponse inattendu pour {tool_name}."
        )

    if "error" in data:
        raise ValueError(
            f"{tool_name} : {data['error']}"
        )

    return data

# ============================================================
# RECUPERATION DES DONNEES DU DASHBOARD
# ============================================================

def fetch_dashboard_data(
    country: str,
    year: int,
    start_year: int,
    end_year: int,
    top_n: int,
) -> dict:
    """Récupère les données analytiques nécessaires au dashboard."""

    validate_dashboard_parameters(
        country,
        year,
        start_year,
        end_year,
        top_n,
    )

    country = country.strip()

    # 1. Classement des émissions totales
    top_total = parse_tool_response(
        get_top_emitters(
            year=year,
            metric="co2",
            limit=top_n,
        ),
        "get_top_emitters (co2)",
    )

    # 2. Classement des émissions par habitant
    top_capita = parse_tool_response(
        get_top_emitters(
            year=year,
            metric="co2_per_capita",
            limit=top_n,
        ),
        "get_top_emitters (co2_per_capita)",
    )

    # 3. Historique des émissions du pays
    history = parse_tool_response(
        get_country_history(
            country=country,
            start_year=start_year,
            end_year=end_year,
            metric="co2",
        ),
        "get_country_history",
    )

    # 4. Statistiques descriptives et évolution
    statistics = parse_tool_response(
        get_country_statistics(
            country=country,
            start_year=start_year,
            end_year=end_year,
            metric="co2",
        ),
        "get_country_statistics",
    )

    # Vérification de la disponibilité des données
    if not top_total["classement"]:
        raise ValueError(
            f"Aucune donnée d'émissions totales pour {year}."
        )

    if not top_capita["classement"]:
        raise ValueError(
            f"Aucune donnée d'émissions par habitant pour {year}."
        )

    if history["valeurs_disponibles"] == 0:
        raise ValueError(
            f"Aucune donnée historique disponible pour {country}."
        )

    return {
        "top_total": top_total,
        "top_capita": top_capita,
        "history": history,
        "statistics": statistics,
    }

# ============================================================
# STRUCTURE DU DASHBOARD
# ============================================================

def create_dashboard_figure() -> go.Figure:
    """Crée la structure générale du dashboard Plotly."""

    fig = make_subplots(
        rows=3,
        cols=6,

        specs=[
            [
                {"type": "indicator", "colspan": 2},
                None,
                {"type": "indicator", "colspan": 2},
                None,
                {"type": "indicator", "colspan": 2},
                None,
            ],
            [
                {"type": "xy", "colspan": 3},
                None,
                None,
                {"type": "xy", "colspan": 3},
                None,
                None,
            ],
            [
                {"type": "xy", "colspan": 6},
                None,
                None,
                None,
                None,
                None,
            ],
        ],

        subplot_titles=(
            "",
            "",
            "",
            "Principaux émetteurs de CO₂",
            "Émissions par habitant",
            "Évolution historique des émissions",
        ),

        row_heights=[0.16, 0.46, 0.38],
        vertical_spacing=0.09,
        horizontal_spacing=0.04,
    )

    return fig

# ============================================================
# INDICATEURS CLES DE PERFORMANCE
# ============================================================

def add_dashboard_kpis(
    fig: go.Figure,
    data: dict,
) -> None:
    """Ajoute les trois indicateurs clés au dashboard."""

    top_total = data["top_total"]["classement"][0]
    top_capita = data["top_capita"]["classement"][0]

    statistics = data["statistics"]
    evolution = statistics["evolution"]

    country = statistics["pays"]
    year = data["top_total"]["annee"]

    variation = evolution["variation_relative_pct"]

    first_year = evolution["premiere_annee_disponible"]
    last_year = evolution["derniere_annee_disponible"]

    # KPI 1 : premier émetteur mondial
    fig.add_trace(
        go.Indicator(
            mode="number",
            value=top_total["valeur"],
            number={
                "suffix": " Mt",
                "valueformat": ",.0f",
                "font": {
                    "size": 38,
                    "color": ORANGE_COLOR,
                },
            },
            title={
                "text": (
                    f"Premier émetteur — {year}"
                    f"<br><b>{top_total['pays']}</b>"
                ),
                "font": {
                    "size": 15,
                    "color": TEXT_COLOR,
                },
            },
        ),
        row=1,
        col=1,
    )

    # KPI 2 : évolution historique du pays
    if variation is not None:

        if variation < 0:
            variation_color = GREEN_COLOR
        elif variation > 0:
            variation_color = ORANGE_COLOR
        else:
            variation_color = MUTED_COLOR

        fig.add_trace(
            go.Indicator(
                mode="number",
                value=variation,
                number={
                    "suffix": " %",
                    "valueformat": "+.2f",
                    "font": {
                        "size": 38,
                        "color": variation_color,
                    },
                },
                title={
                    "text": (
                        f"Évolution — {country}"
                        f"<br>{first_year}–{last_year}"
                    ),
                    "font": {
                        "size": 15,
                        "color": TEXT_COLOR,
                    },
                },
            ),
            row=1,
            col=3,
        )

    else:
        fig.add_annotation(
            x=0.5,
            y=0.92,
            xref="paper",
            yref="paper",
            text=(
                f"<b>{country}</b>"
                "<br>Évolution non calculable"
            ),
            showarrow=False,
            font={
                "size": 15,
                "color": MUTED_COLOR,
            },
        )

    # KPI 3 : premier émetteur par habitant
    fig.add_trace(
        go.Indicator(
            mode="number",
            value=top_capita["valeur"],
            number={
                "suffix": " t/hab.",
                "valueformat": ".2f",
                "font": {
                    "size": 38,
                    "color": BLUE_COLOR,
                },
            },
            title={
                "text": (
                    f"Premier par habitant — {year}"
                    f"<br><b>{top_capita['pays']}</b>"
                ),
                "font": {
                    "size": 15,
                    "color": TEXT_COLOR,
                },
            },
        ),
        row=1,
        col=5,
    )

# ============================================================
# GRAPHIQUE 1 : EMISSIONS TOTALES
# ============================================================

def add_total_emissions_chart(
    fig: go.Figure,
    data: dict,
) -> None:
    """Ajoute le classement des émissions totales de CO2."""

    ranking = data["top_total"]["classement"]
    year = data["top_total"]["annee"]

    countries = [item["pays"] for item in ranking]
    values = [item["valeur"] for item in ranking]

    shares = [
        item["part_mondiale_co2_total_pct"]
        for item in ranking
    ]

    fig.add_trace(
        go.Bar(
            x=values,
            y=countries,
            orientation="h",
            name="Émissions totales",

            marker={
                "color": values,
                "colorscale": "YlOrRd",
                "showscale": False,
            },

            text=values,
            texttemplate="%{x:,.0f} Mt",
            textposition="outside",
            cliponaxis=False,

            customdata=shares,

            hovertemplate=(
                "<b>%{y}</b><br>"
                "Émissions : %{x:,.2f} Mt<br>"
                "Part mondiale : %{customdata:.2f} %"
                "<extra></extra>"
            ),
        ),
        row=2,
        col=1,
    )

    fig.update_yaxes(
        categoryorder="array",
        categoryarray=countries[::-1],
        automargin=True,
        row=2,
        col=1,
    )

    fig.update_xaxes(
        title_text=f"Émissions de CO₂ en {year} (Mt)",
        range=[0, max(values) * 1.20],
        gridcolor=GRID_COLOR,
        row=2,
        col=1,
    )

# ============================================================
# GRAPHIQUE 2 : EVOLUTION HISTORIQUE
# ============================================================

def add_country_history_chart(
    fig: go.Figure,
    data: dict,
) -> None:
    """Ajoute l'évolution historique des émissions du pays."""

    history = data["history"]
    country = history["pays"]

    statistics = data["statistics"]
    evolution = statistics["evolution"]

    observations = {
        item["annee"]: item["valeur"]
        for item in history["historique"]
    }

    start_year = history["annee_debut_demandee"]
    end_year = history["annee_fin_demandee"]

    years = list(range(start_year, end_year + 1))

    values = [
        observations.get(year)
        for year in years
    ]

    fig.add_trace(
        go.Scatter(
            x=years,
            y=values,

            mode="lines+markers",
            name=country,

            line={
                "color": GREEN_COLOR,
                "width": 3,
            },

            marker={
                "size": 5,
                "color": GREEN_COLOR,
            },

            fill="tozeroy",
            fillcolor="rgba(16, 185, 129, 0.12)",

            connectgaps=False,

            hovertemplate=(
                f"<b>{country}</b><br>"
                "Année : %{x}<br>"
                "Émissions : %{y:,.2f} Mt"
                "<extra></extra>"
            ),
        ),
        row=3,
        col=1,
    )

    # Ligne de référence : première valeur disponible
    first_value = evolution["premiere_valeur"]
    first_year = evolution["premiere_annee_disponible"]

    if first_value is not None:

        fig.add_hline(
            y=first_value,
            line_dash="dash",
            line_color=ORANGE_COLOR,
            line_width=1.5,

            annotation_text=f"Référence {first_year}",
            annotation_position="top left",

            row=3,
            col=1,
        )

    fig.update_xaxes(
        title_text="Année",
        gridcolor=GRID_COLOR,
        row=3,
        col=1,
    )

    fig.update_yaxes(
        title_text="Émissions de CO₂ (Mt)",
        gridcolor=GRID_COLOR,
        rangemode="tozero",
        row=3,
        col=1,
    )

# ============================================================
# GRAPHIQUE 3 : EMISSIONS PAR HABITANT
# ============================================================

def add_per_capita_chart(
    fig: go.Figure,
    data: dict,
) -> None:
    """Ajoute le classement des émissions de CO2 par habitant."""

    ranking = data["top_capita"]["classement"]
    year = data["top_capita"]["annee"]

    countries = [item["pays"] for item in ranking]
    values = [item["valeur"] for item in ranking]

    fig.add_trace(
        go.Bar(
            x=values,
            y=countries,
            orientation="h",
            name="Émissions par habitant",

            marker={
                "color": values,
                "colorscale": "Blues",
                "showscale": False,
            },

            text=values,
            texttemplate="%{x:.2f}",
            textposition="outside",
            cliponaxis=False,

            hovertemplate=(
                "<b>%{y}</b><br>"
                "Émissions : %{x:.3f} t/hab."
                "<extra></extra>"
            ),
        ),
        row=2,
        col=4,
    )

    fig.update_yaxes(
        categoryorder="array",
        categoryarray=countries[::-1],
        automargin=True,
        row=2,
        col=4,
    )

    fig.update_xaxes(
        title_text=f"CO₂ par habitant en {year} (t/hab.)",
        range=[0, max(values) * 1.25],
        gridcolor=GRID_COLOR,
        row=2,
        col=4,
    )

# ============================================================
# MISE EN PAGE ET IDENTITE VISUELLE
# ============================================================

def apply_dashboard_layout(
    fig: go.Figure,
    data: dict,
) -> None:
    """Applique l'identité visuelle de CarbonViz-AI."""

    country = data["history"]["pays"]
    year = data["top_total"]["annee"]

    start_year = data["history"]["annee_debut_demandee"]
    end_year = data["history"]["annee_fin_demandee"]

    ranking_size = max(
        len(data["top_total"]["classement"]),
        len(data["top_capita"]["classement"]),
    )

    # Hauteur dynamique selon le nombre de pays
    dashboard_height = max(
        1050,
        750 + ranking_size * 30,
    )

    fig.update_layout(
        template="plotly_dark",

        title={
            "text": (
                "<b>CarbonViz-AI</b>"
                "<br>"
                "<sup>"
                f"Classements CO₂ — {year} | "
                f"{country} — {start_year}–{end_year}"
                "</sup>"
            ),
            "x": 0.5,
            "xanchor": "center",
            "font": {
                "size": 28,
                "color": TEXT_COLOR,
            },
        },

        paper_bgcolor=BACKGROUND_COLOR,
        plot_bgcolor=PANEL_COLOR,

        font={
            "family": "Arial",
            "size": 13,
            "color": TEXT_COLOR,
        },

        height=dashboard_height,
        autosize=True,

        showlegend=False,
        hovermode="closest",
        bargap=0.25,

        # Séparateur décimal et séparateur de milliers
        separators=", ",

        margin={
            "l": 100,
            "r": 65,
            "t": 125,
            "b": 110,
        },

        hoverlabel={
            "bgcolor": PANEL_COLOR,
            "bordercolor": GRID_COLOR,
            "font_color": TEXT_COLOR,
        },
    )

    # Harmonisation des axes
    fig.update_xaxes(
        gridcolor=GRID_COLOR,
        zeroline=False,
        automargin=True,
        tickfont={"size": 11},
    )

    fig.update_yaxes(
        gridcolor=GRID_COLOR,
        zeroline=False,
        automargin=True,
        tickfont={"size": 11},
    )

    # Source et périmètre analytique
    fig.add_annotation(
        x=0,
        y=-0.10,
        xref="paper",
        yref="paper",

        text=(
            f"Source : {SOURCE}"
            "<br>"
            "Pays et territoires — "
            "émissions hors changements d'utilisation des terres."
        ),

        showarrow=False,
        xanchor="left",
        align="left",

        font={
            "size": 11,
            "color": MUTED_COLOR,
        },
    )

# ============================================================
# CONSTRUCTION DU DASHBOARD COMPLET
# ============================================================

def build_dashboard(
    country: str = "France",
    year: int = 2023,
    start_year: int = 1990,
    end_year: int = 2025,
    top_n: int = 10,
) -> go.Figure:
    """Construit et retourne le dashboard interactif complet."""

    data = fetch_dashboard_data(
        country=country,
        year=year,
        start_year=start_year,
        end_year=end_year,
        top_n=top_n,
    )

    fig = create_dashboard_figure()

    add_dashboard_kpis(fig, data)
    add_total_emissions_chart(fig, data)
    add_country_history_chart(fig, data)
    add_per_capita_chart(fig, data)

    apply_dashboard_layout(fig, data)

    return fig

# ============================================================
# EXPORT HTML DU DASHBOARD
# ============================================================

def export_dashboard(fig: go.Figure) -> str:
    """Enregistre le dashboard au format HTML autonome."""

    DASHBOARD_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fig.write_html(
        str(DASHBOARD_PATH),
        include_plotlyjs=True,
        full_html=True,
        auto_open=False,
        config={
            "responsive": True,
            "displaylogo": False,
            "scrollZoom": False,
        },
    )

    return str(DASHBOARD_PATH)

# ============================================================
# OUTIL LANGCHAIN POUR L'AGENT IA
# ============================================================

@tool
def make_dashboard(
    country: str = "France",
    year: int = 2023,
    start_year: int = 1990,
    end_year: int = 2025,
    top_n: int = 10,
) -> str:
    """
    Génère un dashboard interactif sur les émissions de CO2.

    Utiliser cet outil lorsque l'utilisateur demande un dashboard,
    une visualisation graphique ou un rapport visuel sur les
    émissions de CO2.

    Args:
        country: Nom anglais du pays ou code ISO à trois lettres.
        year: Année des classements, entre 1750 et 2025.
        start_year: Première année de la période historique.
        end_year: Dernière année de la période historique.
        top_n: Nombre de pays dans les classements, entre 1 et 20.

    Returns:
        Une chaîne contenant le chemin du fichier HTML généré
        et un résumé du dashboard, ou un message d'erreur.
    """

    try:
        fig = build_dashboard(
            country=country,
            year=year,
            start_year=start_year,
            end_year=end_year,
            top_n=top_n,
        )

        path = export_dashboard(fig)

        return (
            "Dashboard généré avec succès.\n"
            f"Fichier HTML : {path}\n"
            f"Pays étudié : {country}\n"
            f"Année des classements : {year}\n"
            f"Période historique demandée : {start_year}-{end_year}\n"
            f"Nombre maximal de pays par classement : {top_n}\n"
            "Visualisations :\n"
            "- Trois indicateurs clés (KPI).\n"
            "- Classement des émissions totales de CO2.\n"
            "- Classement des émissions de CO2 par habitant.\n"
            "- Évolution historique des émissions du pays.\n"
            "Source : Our World in Data — Global Carbon Budget (2026).\n"
            "Périmètre : émissions hors changements "
            "d'utilisation des terres."
        )

    except ValueError as e:
        return f"Erreur de génération du dashboard : {e}"

    except Exception as e:
        return f"Erreur technique lors de la génération du dashboard : {e}"