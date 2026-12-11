
"""
CarbonViz-AI — Serveur MCP

Interrogation des données d'émissions de CO2
avec FastMCP et DuckDB.
"""

import json
from pathlib import Path

import duckdb
from mcp.server.fastmcp import FastMCP


# ==================================================
# 1. Configuration du serveur
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "owid_co2.csv"

mcp = FastMCP("CarbonViz-AI")


# ==================================================
# 2. Connexion et préparation des données
# ==================================================

def get_connection():
    """Crée une connexion DuckDB en mémoire."""

    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Fichier de données introuvable : {DATA_PATH}"
        )

    con = duckdb.connect(database=":memory:")

    try:
        # Chargement du CSV avec un paramètre lié
        con.execute(
            """
            CREATE TABLE raw_emissions AS
            SELECT *
            FROM read_csv_auto(?, header=true)
            """,
            [str(DATA_PATH)]
        )

        # Reproduction du périmètre validé dans le notebook
        con.execute(
            """
            CREATE TABLE emissions AS
            SELECT DISTINCT
                TRIM(country) AS country,
                year,
                UPPER(TRIM(iso_code)) AS iso_code,
                population,
                gdp,
                co2,
                co2_per_capita,
                coal_co2,
                oil_co2,
                gas_co2,
                co2_growth_prct,
                share_global_co2
            FROM raw_emissions
            WHERE
                regexp_full_match(
                    UPPER(TRIM(iso_code)),
                    '[A-Z]{3}'
                )
                OR UPPER(TRIM(iso_code)) = 'OWID_KOS'
                OR TRIM(country) = 'Kosovo'
            """
        )

        return con

    except Exception:
        con.close()
        raise


# ==================================================
# 3. Premier outil MCP : informations du dataset
# ==================================================

@mcp.tool()
def get_dataset_info() -> str:
    """
    Retourne les informations générales du dataset CO2 :
    nombre d'observations, nombre de pays et territoires,
    période disponible, indicateurs, unités et sources.

    À utiliser pour connaître le périmètre des données
    avant de réaliser une analyse.
    """

    try:
        with get_connection() as con:

            resultat = con.execute(
                """
                SELECT
                    COUNT(*) AS observations,
                    COUNT(DISTINCT country) AS entites,
                    MIN(year) AS premiere_annee,
                    MAX(year) AS derniere_annee
                FROM emissions
                """
            ).fetchone()

            informations = {
                "dataset": "OWID CO2 and Greenhouse Gas Emissions",
                "observations": resultat[0],
                "nombre_variables": 12,
                "pays_et_territoires": resultat[1],
                "premiere_annee": resultat[2],
                "derniere_annee": resultat[3],
                "indicateurs": {
                    "co2": "Millions de tonnes (Mt)",
                    "co2_per_capita": "Tonnes par habitant",
                    "population": "Habitants",
                    "gdp": "Dollars internationaux de 2011",
                    "coal_co2": "Millions de tonnes (Mt)",
                    "oil_co2": "Millions de tonnes (Mt)",
                    "gas_co2": "Millions de tonnes (Mt)",
                    "co2_growth_prct": "%",
                    "share_global_co2": "%"
                },
                "source": "Our World in Data",
                "source_emissions": "Global Carbon Budget (2026)",
                "url": "https://github.com/owid/co2-data",
                "limites": [
                    "Emissions hors changements d'utilisation des terres",
                    "Valeurs manquantes possibles",
                    "PIB disponible jusqu'en 2022",
                    "Agregats geographiques exclus"
                ]
            }

            return json.dumps(
                informations,
                ensure_ascii=False,
                indent=2
            )

    except Exception as e:
        return f"Erreur get_dataset_info : {e}"


# ==================================================
# 4. Deuxième outil MCP : classement des émissions
# ==================================================

@mcp.tool()
def get_top_emitters(
    year: int = 2023,
    metric: str = "co2",
    limit: int = 10
) -> str:
    """
    Classe les pays et territoires selon leurs émissions
    de CO2 pour une année donnée.

    Args:
        year: Année étudiée, entre 1750 et 2025.
        metric: Indicateur de classement.
            - co2 : émissions totales en millions de tonnes.
            - co2_per_capita : tonnes de CO2 par habitant.
        limit: Nombre de résultats, entre 1 et 50.

    Les valeurs manquantes et les agrégats géographiques
    sont exclus du classement.

    Les émissions excluent les changements
    d'utilisation des terres.
    """

    try:
        # Liste blanche des indicateurs autorisés
        metrics = {
            "co2": "Millions de tonnes (Mt)",
            "co2_per_capita": "Tonnes par habitant"
        }

        # Validation des paramètres
        if metric not in metrics:
            return json.dumps({
                "error": "Indicateur non autorisé",
                "indicateurs_autorises": list(metrics.keys())
            }, ensure_ascii=False)

        if not 1750 <= year <= 2025:
            return json.dumps({
                "error": "L'année doit être comprise entre 1750 et 2025"
            }, ensure_ascii=False)

        if not 1 <= limit <= 50:
            return json.dumps({
                "error": "La limite doit être comprise entre 1 et 50"
            }, ensure_ascii=False)

        with get_connection() as con:

            # Le nom de colonne est sécurisé par la liste blanche.
            # L'année et la limite utilisent des paramètres liés.
            query = f"""
                SELECT
                    country,
                    {metric} AS valeur,
                    share_global_co2
                FROM emissions
                WHERE year = ?
                    AND {metric} IS NOT NULL
                ORDER BY {metric} DESC, country ASC
                LIMIT ?
            """

            rows = con.execute(
                query,
                [year, limit]
            ).fetchall()

            if not rows:
                return json.dumps({
                    "error": "Aucune donnée disponible",
                    "annee": year,
                    "indicateur": metric
                }, ensure_ascii=False)

            classement = []

            for rang, row in enumerate(rows, start=1):

                classement.append({
                    "rang": rang,
                    "pays": row[0],
                    "valeur": round(row[1], 3),
                    "part_mondiale_co2_total_pct": (
                        round(row[2], 3)
                        if row[2] is not None
                        else None
                    )
                })

            resultat = {
                "annee": year,
                "indicateur": metric,
                "unite": metrics[metric],
                "nombre_resultats": len(classement),
                "classement": classement,
                "source": "OWID - Global Carbon Budget (2026)",
                "perimetre": "Pays et territoires, hors agrégats"
            }

            return json.dumps(
                resultat,
                ensure_ascii=False,
                indent=2
            )

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "outil": "get_top_emitters"
        }, ensure_ascii=False)


# ==================================================
# 5. Troisième outil MCP : historique d'un pays
# ==================================================

@mcp.tool()
def get_country_history(
    country: str,
    start_year: int = 1990,
    end_year: int = 2025,
    metric: str = "co2"
) -> str:
    """
    Retourne l'évolution annuelle d'un indicateur pour
    un pays ou territoire sur une période donnée.

    Args:
        country: Nom du pays en anglais ou code ISO.
            Exemples : France, China, United States, FRA.
        start_year: Première année de la période.
        end_year: Dernière année de la période.
        metric: Indicateur à analyser parmi :
            co2, co2_per_capita, population, gdp,
            coal_co2, oil_co2, gas_co2,
            co2_growth_prct, share_global_co2.

    Les années doivent être comprises entre 1750 et 2025.
    Les valeurs manquantes sont conservées sous forme null.
    Les émissions de CO2 excluent les changements
    d'utilisation des terres.
    """

    try:
        # Liste blanche des indicateurs autorisés
        metrics = {
            "co2": "Millions de tonnes (Mt)",
            "co2_per_capita": "Tonnes par habitant",
            "population": "Habitants",
            "gdp": "Dollars internationaux de 2011",
            "coal_co2": "Millions de tonnes (Mt)",
            "oil_co2": "Millions de tonnes (Mt)",
            "gas_co2": "Millions de tonnes (Mt)",
            "co2_growth_prct": "%",
            "share_global_co2": "%"
        }

        # Validation du pays
        country = country.strip()

        if not country:
            return json.dumps({
                "error": "Le nom du pays est obligatoire"
            }, ensure_ascii=False)

        # Validation de l'indicateur
        if metric not in metrics:
            return json.dumps({
                "error": "Indicateur non autorisé",
                "indicateurs_autorises": list(metrics.keys())
            }, ensure_ascii=False)

        # Validation de la période
        if not 1750 <= start_year <= end_year <= 2025:
            return json.dumps({
                "error": "Période invalide",
                "periode_autorisee": "1750-2025"
            }, ensure_ascii=False)

        with get_connection() as con:

            # Identification du pays par son nom ou code ISO
            pays = con.execute(
                """
                SELECT DISTINCT country
                FROM emissions
                WHERE LOWER(country) = LOWER(?)
                    OR UPPER(iso_code) = UPPER(?)
                ORDER BY country
                """,
                [country, country]
            ).fetchall()

            if not pays:
                return json.dumps({
                    "error": "Pays ou territoire introuvable",
                    "recherche": country
                }, ensure_ascii=False)

            if len(pays) > 1:
                return json.dumps({
                    "error": "Recherche ambiguë",
                    "pays_possibles": [p[0] for p in pays]
                }, ensure_ascii=False)

            nom_pays = pays[0][0]

            # Requête historique sécurisée
            query = f"""
                SELECT
                    year,
                    {metric} AS valeur
                FROM emissions
                WHERE country = ?
                    AND year BETWEEN ? AND ?
                ORDER BY year ASC
            """

            rows = con.execute(
                query,
                [nom_pays, start_year, end_year]
            ).fetchall()

            if not rows:
                return json.dumps({
                    "error": "Aucune observation pour cette période",
                    "pays": nom_pays,
                    "indicateur": metric
                }, ensure_ascii=False)

            # Construction de la série temporelle
            historique = [
                {
                    "annee": int(row[0]),
                    "valeur": (
                        round(row[1], 3)
                        if row[1] is not None
                        else None
                    )
                }
                for row in rows
            ]

            # Contrôle de la disponibilité des données
            nb_disponibles = sum(
                item["valeur"] is not None
                for item in historique
            )

            resultat = {
                "pays": nom_pays,
                "indicateur": metric,
                "unite": metrics[metric],
                "annee_debut_demandee": start_year,
                "annee_fin_demandee": end_year,
                "nombre_observations": len(historique),
                "valeurs_disponibles": nb_disponibles,
                "valeurs_manquantes": (
                    len(historique) - nb_disponibles
                ),
                "annees_sans_observation": (
                    end_year - start_year + 1 - len(historique)
                ),
                "historique": historique,
                "source": "Our World in Data",
                "perimetre": "Pays et territoires, hors agrégats"
            }

            return json.dumps(
                resultat,
                ensure_ascii=False,
                indent=2
            )

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "outil": "get_country_history"
        }, ensure_ascii=False)


# ==================================================
# 6. Quatrième outil MCP : comparaison de pays
# ==================================================

@mcp.tool()
def compare_countries(
    countries: list[str],
    year: int = 2023,
    metric: str = "co2"
) -> str:
    """
    Compare plusieurs pays ou territoires pour un
    indicateur et une année donnés.

    Args:
        countries: Liste de 2 à 10 noms de pays en
            anglais ou codes ISO.
            Exemple : ["France", "Germany", "China"].
        year: Année comprise entre 1750 et 2025.
        metric: Indicateur parmi co2, co2_per_capita,
            population, gdp, coal_co2, oil_co2,
            gas_co2, co2_growth_prct, share_global_co2.

    Les résultats disponibles sont classés par ordre
    décroissant. Les données manquantes et les pays
    introuvables sont explicitement signalés.
    """

    try:
        # Liste blanche des indicateurs
        metrics = {
            "co2": "Millions de tonnes (Mt)",
            "co2_per_capita": "Tonnes par habitant",
            "population": "Habitants",
            "gdp": "Dollars internationaux de 2011",
            "coal_co2": "Millions de tonnes (Mt)",
            "oil_co2": "Millions de tonnes (Mt)",
            "gas_co2": "Millions de tonnes (Mt)",
            "co2_growth_prct": "%",
            "share_global_co2": "%"
        }

        # Validation des paramètres
        if metric not in metrics:
            return json.dumps({
                "error": "Indicateur non autorisé",
                "indicateurs_autorises": list(metrics.keys())
            }, ensure_ascii=False)

        if not 1750 <= year <= 2025:
            return json.dumps({
                "error": "Année invalide",
                "periode_autorisee": "1750-2025"
            }, ensure_ascii=False)

        if not 2 <= len(countries) <= 10:
            return json.dumps({
                "error": "Indiquer entre 2 et 10 pays"
            }, ensure_ascii=False)

        # Initialisation des résultats
        comparaison = []
        indisponibles = []
        pays_traites = set()

        with get_connection() as con:

            for country in countries:

                country = country.strip()

                # Identification du pays
                pays = con.execute(
                    """
                    SELECT DISTINCT country
                    FROM emissions
                    WHERE LOWER(country) = LOWER(?)
                        OR UPPER(iso_code) = UPPER(?)
                    ORDER BY country
                    """,
                    [country, country]
                ).fetchall()

                if not pays:
                    indisponibles.append({
                        "pays": country,
                        "raison": "Pays ou territoire introuvable"
                    })
                    continue

                if len(pays) > 1:
                    indisponibles.append({
                        "pays": country,
                        "raison": "Recherche ambiguë",
                        "pays_possibles": [p[0] for p in pays]
                    })
                    continue

                nom_pays = pays[0][0]

                # Éviter les doublons : France et FRA
                if nom_pays in pays_traites:
                    continue

                pays_traites.add(nom_pays)

                # Requête SQL paramétrée
                query = f"""
                    SELECT {metric}
                    FROM emissions
                    WHERE country = ?
                        AND year = ?
                """

                row = con.execute(
                    query,
                    [nom_pays, year]
                ).fetchone()

                # Gestion des observations absentes
                if row is None:
                    indisponibles.append({
                        "pays": nom_pays,
                        "raison": "Observation absente"
                    })
                    continue

                # Gestion des valeurs manquantes
                if row[0] is None:
                    indisponibles.append({
                        "pays": nom_pays,
                        "raison": "Valeur manquante"
                    })
                    continue

                comparaison.append({
                    "pays": nom_pays,
                    "valeur": row[0]
                })

        # Classement avant arrondi
        comparaison.sort(
            key=lambda item: (-item["valeur"], item["pays"])
        )

        for rang, item in enumerate(comparaison, start=1):
            item["rang"] = rang
            item["valeur"] = round(item["valeur"], 3)

        # Construction du résultat final
        resultat = {
            "annee": year,
            "indicateur": metric,
            "unite": metrics[metric],
            "nombre_pays_demandes": len(countries),
            "nombre_resultats": len(comparaison),
            "comparaison": comparaison,
            "donnees_indisponibles": indisponibles,
            "nombre_pays_distincts_identifies": len(pays_traites),
            "comparaison_complete": (
                len(comparaison) >= 2
                and not indisponibles
                and len(comparaison) == len(pays_traites)
            ),
            "source": "Our World in Data",
            "perimetre": "Pays et territoires, hors agrégats"
        }

        if len(comparaison) < 2:
            resultat["avertissement"] = (
                "Moins de deux pays disposent de données. "
                "La comparaison ne peut pas être complète."
            )

        return json.dumps(
            resultat,
            ensure_ascii=False,
            indent=2
        )

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "outil": "compare_countries"
        }, ensure_ascii=False)


# ==================================================
# 7. Cinquième outil MCP : statistiques d'un pays
# ==================================================

@mcp.tool()
def get_country_statistics(
    country: str,
    start_year: int = 1990,
    end_year: int = 2025,
    metric: str = "co2"
) -> str:
    """
    Calcule les statistiques descriptives d'un indicateur
    pour un pays ou territoire sur une période donnée.

    Args:
        country: Nom du pays en anglais ou code ISO.
        start_year: Première année de la période.
        end_year: Dernière année de la période.
        metric: Indicateur parmi co2, co2_per_capita,
            population, gdp, coal_co2, oil_co2,
            gas_co2, co2_growth_prct, share_global_co2.

    Retourne la moyenne, la médiane, l'écart-type,
    les valeurs extrêmes et leurs années, ainsi que
    les variations absolue et relative.

    Les valeurs manquantes sont exclues des calculs.
    Les variations sont calculées entre la première
    et la dernière valeur réellement disponibles.
    """

    try:
        # Liste blanche des indicateurs autorisés
        metrics = {
            "co2": "Millions de tonnes (Mt)",
            "co2_per_capita": "Tonnes par habitant",
            "population": "Habitants",
            "gdp": "Dollars internationaux de 2011",
            "coal_co2": "Millions de tonnes (Mt)",
            "oil_co2": "Millions de tonnes (Mt)",
            "gas_co2": "Millions de tonnes (Mt)",
            "co2_growth_prct": "%",
            "share_global_co2": "%"
        }

        # Validation des paramètres
        country = country.strip()

        if not country:
            return json.dumps({
                "error": "Le nom du pays est obligatoire"
            }, ensure_ascii=False)

        if metric not in metrics:
            return json.dumps({
                "error": "Indicateur non autorisé",
                "indicateurs_autorises": list(metrics.keys())
            }, ensure_ascii=False)

        if not 1750 <= start_year <= end_year <= 2025:
            return json.dumps({
                "error": "Période invalide",
                "periode_autorisee": "1750-2025"
            }, ensure_ascii=False)

        with get_connection() as con:

            # Identification du pays
            pays = con.execute(
                """
                SELECT DISTINCT country
                FROM emissions
                WHERE LOWER(country) = LOWER(?)
                    OR UPPER(iso_code) = UPPER(?)
                ORDER BY country
                """,
                [country, country]
            ).fetchall()

            if not pays:
                return json.dumps({
                    "error": "Pays ou territoire introuvable",
                    "recherche": country
                }, ensure_ascii=False)

            if len(pays) > 1:
                return json.dumps({
                    "error": "Recherche ambiguë",
                    "pays_possibles": [p[0] for p in pays]
                }, ensure_ascii=False)

            nom_pays = pays[0][0]

            # Calcul des statistiques avec DuckDB
            query = f"""
                WITH serie AS (
                    SELECT
                        year,
                        {metric} AS valeur
                    FROM emissions
                    WHERE country = ?
                        AND year BETWEEN ? AND ?
                ),

                statistiques AS (
                    SELECT
                        COUNT(*) AS observations,
                        COUNT(valeur) AS disponibles,
                        AVG(valeur) AS moyenne,
                        MEDIAN(valeur) AS mediane,
                        STDDEV_POP(valeur) AS ecart_type,
                        MIN(valeur) AS minimum,
                        MAX(valeur) AS maximum,

                        FIRST(
                            year ORDER BY year ASC
                        ) FILTER (
                            WHERE valeur IS NOT NULL
                        ) AS premiere_annee,

                        LAST(
                            year ORDER BY year ASC
                        ) FILTER (
                            WHERE valeur IS NOT NULL
                        ) AS derniere_annee,

                        FIRST(
                            valeur ORDER BY year ASC
                        ) FILTER (
                            WHERE valeur IS NOT NULL
                        ) AS premiere_valeur,

                        LAST(
                            valeur ORDER BY year ASC
                        ) FILTER (
                            WHERE valeur IS NOT NULL
                        ) AS derniere_valeur,

                        FIRST(
                            year ORDER BY valeur ASC, year ASC
                        ) FILTER (
                            WHERE valeur IS NOT NULL
                        ) AS annee_minimum,

                        FIRST(
                            year ORDER BY valeur DESC, year ASC
                        ) FILTER (
                            WHERE valeur IS NOT NULL
                        ) AS annee_maximum

                    FROM serie
                )

                SELECT
                    *,
                    CASE
                        WHEN disponibles >= 2
                        THEN derniere_valeur - premiere_valeur
                        ELSE NULL
                    END AS variation_absolue,

                    CASE
                        WHEN disponibles >= 2
                            AND premiere_valeur > 0
                        THEN (
                            derniere_valeur - premiere_valeur
                        ) * 100.0 / premiere_valeur
                        ELSE NULL
                    END AS variation_relative_pct

                FROM statistiques
            """

            cursor = con.execute(
                query,
                [nom_pays, start_year, end_year]
            )

            colonnes = [
                description[0]
                for description in cursor.description
            ]

            stats = dict(
                zip(colonnes, cursor.fetchone())
            )

        # Fonction locale pour les arrondis
        def arrondir(valeur):
            return (
                round(valeur, 3)
                if valeur is not None
                else None
            )

        # Aucune donnée exploitable
        if stats["disponibles"] == 0:
            return json.dumps({
                "error": "Aucune valeur disponible",
                "pays": nom_pays,
                "indicateur": metric,
                "nombre_observations": stats["observations"],
                "valeurs_disponibles": 0
            }, ensure_ascii=False)

        # Couverture de la période
        nombre_annees = end_year - start_year + 1

        couverture = (
            stats["disponibles"] / nombre_annees * 100
        )

        # Construction du résultat
        resultat = {
            "pays": nom_pays,
            "indicateur": metric,
            "unite": metrics[metric],

            "periode_demandee": {
                "debut": start_year,
                "fin": end_year
            },

            "qualite_donnees": {
                "nombre_observations": stats["observations"],
                "valeurs_disponibles": stats["disponibles"],
                "valeurs_manquantes": (
                    stats["observations"]
                    - stats["disponibles"]
                ),
                "annees_sans_observation": (
                    nombre_annees - stats["observations"]
                ),
                "couverture_pct": round(couverture, 2)
            },

            "statistiques": {
                "moyenne": arrondir(stats["moyenne"]),
                "mediane": arrondir(stats["mediane"]),
                "ecart_type_population": arrondir(
                    stats["ecart_type"]
                ),
                "minimum": {
                    "annee": stats["annee_minimum"],
                    "valeur": arrondir(stats["minimum"])
                },
                "maximum": {
                    "annee": stats["annee_maximum"],
                    "valeur": arrondir(stats["maximum"])
                }
            },

            "evolution": {
                "premiere_annee_disponible": (
                    stats["premiere_annee"]
                ),
                "premiere_valeur": arrondir(
                    stats["premiere_valeur"]
                ),
                "derniere_annee_disponible": (
                    stats["derniere_annee"]
                ),
                "derniere_valeur": arrondir(
                    stats["derniere_valeur"]
                ),
                "variation_absolue": arrondir(
                    stats["variation_absolue"]
                ),
                "variation_relative_pct": arrondir(
                    stats["variation_relative_pct"]
                )
            },

            "source": "Our World in Data",
            "perimetre": "Pays et territoires, hors agrégats"
        }

        # Signalement des limites statistiques
        avertissements = []

        if couverture < 100:
            avertissements.append(
                "La période contient des données manquantes."
            )

        if stats["disponibles"] < 2:
            avertissements.append(
                "Une seule valeur disponible : "
                "impossible de calculer une évolution."
            )

        elif stats["premiere_valeur"] <= 0:
            avertissements.append(
                "Variation relative non calculée : "
                "la valeur initiale est nulle ou négative."
            )

        if (
            stats["premiere_annee"] != start_year
            or stats["derniere_annee"] != end_year
        ):
            avertissements.append(
                "L'évolution porte sur les années réellement "
                "disponibles et non sur toute la période demandée."
            )

        if metric in [
            "co2_growth_prct",
            "share_global_co2"
        ]:
            avertissements.append(
                "La variation absolue est exprimée "
                "en points de pourcentage."
            )

        if avertissements:
            resultat["avertissements"] = avertissements

        return json.dumps(
            resultat,
            ensure_ascii=False,
            indent=2
        )

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "outil": "get_country_statistics"
        }, ensure_ascii=False)


# ==================================================
# 8. Démarrage du serveur MCP
# ==================================================

if __name__ == "__main__":
    mcp.run(transport="stdio")
