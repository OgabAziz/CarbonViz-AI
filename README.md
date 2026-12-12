# CarbonViz-AI

**Assistant conversationnel d’analyse et de visualisation des émissions de CO₂ dans le monde, fondé sur des données ouvertes et un modèle de langage exécuté localement.**

Auteur : Abdelaziz OGAB — Master 2 Intelligence artificielle  
Projet : Outils avancés pour la programmation et l'automatisation en IA — décembre 2026.

## 1. Contexte et objectif

CarbonViz-AI permet à un étudiant, un analyste environnemental ou un chargé d'études d'interroger en langage naturel les données historiques d'émissions de CO₂, sans écrire de requêtes SQL.

L'application combine un serveur MCP (FastMCP), un agent ReAct (LangGraph), un LLM local (Ollama), DuckDB pour les calculs, Plotly pour les visualisations et Streamlit pour l'interface. Les réponses chiffrées sont formatées à partir des résultats des outils, afin de limiter les hallucinations numériques.

## 2. Jeu de données

| Propriété | Description |
|---|---|
| Nom | Our World in Data — CO₂ and Greenhouse Gas Emissions |
| Source | [OWID — dépôt co2-data](https://github.com/owid/co2-data) |
| Source des émissions | Global Carbon Budget (2026), selon le dictionnaire de données fourni |
| Date de récupération | 11 décembre 2026 |
| Licence | CC BY 4.0 pour les contenus propres à OWID, sous réserve des licences des sources tierces |
| Format | CSV, stocké localement dans `data/owid_co2.csv` |
| Données brutes | 56 269 observations, 79 variables, 259 entités |
| Périmètre analytique | 48 481 observations, 12 variables, 224 pays et territoires |
| Période | 1750–2025, selon la disponibilité des indicateurs |

Le [dictionnaire des données](data/codebook.csv) précise les définitions, les unités, les périodes et les sources originales de chaque variable. Les informations sur la provenance figurent également dans [data/SOURCE.md](data/SOURCE.md).

### Variables principales

| Variable | Description | Unité |
|---|---|---|
| `country` | Pays ou territoire | — |
| `year` | Année | — |
| `iso_code` | Code géographique | — |
| `population` | Population | Habitants |
| `gdp` | Produit intérieur brut (jusqu'en 2022) | Dollars internationaux de 2011 |
| `co2` | Émissions annuelles de CO₂ | Millions de tonnes (Mt) |
| `co2_per_capita` | Émissions annuelles par habitant | Tonnes par habitant |
| `coal_co2` | Émissions liées au charbon | Mt |
| `oil_co2` | Émissions liées au pétrole | Mt |
| `gas_co2` | Émissions liées au gaz | Mt |
| `co2_growth_prct` | Variation annuelle des émissions | % |
| `share_global_co2` | Part des émissions mondiales | % |

Les émissions considérées excluent les changements d'utilisation des terres. Le jeu ne contient pas de données personnelles nominatives.

### Préparation et nettoyage

L'analyse exploratoire est documentée dans [le notebook](notebooks/01_exploration.ipynb).

- Sélection de 12 variables pertinentes parmi les 79 variables initiales.
- Normalisation des chaînes de caractères et vérification des types numériques.
- Vérification des doublons exacts et de l'unicité de la clé pays-année : aucun doublon détecté.
- Exclusion des agrégats géographiques et économiques pour éviter les doubles comptages, avec inclusion explicite du Kosovo malgré l'absence de code ISO.
- Conservation des valeurs manquantes : aucune imputation arbitraire ni remplacement par zéro.
- Tri chronologique des observations et contrôles de cohérence.

Au total, 7 788 observations et 35 entités ont été exclues du périmètre analytique. Les données brutes restent disponibles dans le CSV d'origine.

## 3. Questions métier

Le projet répond notamment aux trois questions suivantes :

1. Quels sont les dix plus grands émetteurs de CO₂ en 2023 ?
2. Comment les émissions annuelles de CO₂ de la France ont-elles évolué entre 1990 et 2025 ?
3. Quels pays et territoires présentent les émissions de CO₂ par habitant les plus élevées en 2023 ?

Ces analyses permettent de distinguer les émissions totales de l'intensité des émissions rapportée à la population. L'application permet également de comparer plusieurs pays, d'examiner un indicateur historique et de générer un dashboard personnalisé.

## 4. Architecture

![Architecture fonctionnelle de CarbonViz-AI](assets/architecture.png)

### Composants

| Composant | Rôle |
|---|---|
| `app.py` | Interface Streamlit : chat, historique, outils utilisés et dashboard interactif |
| `agent.py` | Agent LangGraph ReAct, system prompt, accès au LLM local et mémoire conversationnelle |
| `mcp_carbonviz_server.py` | Serveur FastMCP et requêtes analytiques DuckDB |
| `viz.py` | Outil local LangChain `make_dashboard`, création et export des figures Plotly |
| `response_formatter.py` | Formatage déterministe des résultats des outils |
| `test_mcp_connection.py` | Test de découverte et d'appel des outils via MCP |
| `notebooks/01_exploration.ipynb` | Exploration, nettoyage, visualisations et tests |

L'agent utilise `create_react_agent`, `MemorySaver` et `MultiServerMCPClient`. Le serveur MCP est lancé avec l'interpréteur Python actif (`sys.executable`) et communique avec le client via le transport `stdio`. Les outils MCP renvoient des chaînes JSON. DuckDB effectue les calculs analytiques avec des paramètres SQL liés et une liste blanche d'indicateurs autorisés.

### Outils MCP

| Outil | Fonctionnalité |
|---|---|
| `get_dataset_info` | Informations générales sur le jeu de données |
| `get_top_emitters` | Classement selon les émissions totales ou par habitant |
| `get_country_history` | Historique annuel d'un indicateur |
| `compare_countries` | Comparaison de plusieurs pays pour une année |
| `get_country_statistics` | Statistiques descriptives et évolution temporelle |

L'outil `make_dashboard` est un sixième outil, local à l'agent. Il appelle directement les fonctions analytiques Python, sans passer par le transport MCP. Il produit trois KPI et trois graphiques interactifs, puis génère un fichier HTML autonome dans `assets/dashboard.html`.

Le LLM sélectionne les outils et leurs paramètres. Les résultats sont ensuite mis en forme par `response_formatter.py`, plutôt que de reprendre les chiffres librement rédigés par le modèle. L'interface affiche la réponse et les appels effectués. La mémoire permet de conserver le contexte des questions successives dans une même conversation.

### Arborescence principale

```text
CarbonViz-AI/
├── README.md
├── requirements.txt
├── requirements-lock.txt
├── data/
│   ├── owid_co2.csv
│   ├── codebook.csv
│   └── SOURCE.md
├── notebooks/
│   └── 01_exploration.ipynb
├── mcp_carbonviz_server.py
├── test_mcp_connection.py
├── agent.py
├── response_formatter.py
├── viz.py
├── app.py
├── generate_architecture.py
└── assets/
    ├── architecture.png
    └── dashboard.html
```

## 5. Installation

### Prérequis

- Python 3.11 (développement et tests réalisés avec Python 3.11.9).
- Git.
- [Ollama](https://ollama.com/), installé sur la machine.

Cloner le dépôt :

```powershell
git clone https://github.com/OgabAziz/CarbonViz-AI.git
cd CarbonViz-AI
```

Créer un environnement virtuel et l'activer (PowerShell sous Windows) :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Sous Linux ou macOS, l'activation se fait avec `source .venv/bin/activate`.

Le fichier `requirements-lock.txt` conserve les versions de l'environnement de développement.

Télécharger le modèle local :

```powershell
ollama pull qwen3:8b
```

Le modèle Qwen3:8b a été retenu pour ses capacités de compréhension des requêtes en français et de sélection d'outils lors des tests. Llama3.2:3b a également été testé : sa latence était inférieure, mais des erreurs numériques et des paramètres mal formés ont été observés. Le formatage déterministe complète ce choix pour fiabiliser la restitution des résultats.

Ollama doit être en cours d'exécution sur `http://localhost:11434/v1`. S'il n'est pas déjà démarré, lancer dans un autre terminal :

```powershell
ollama serve
```

Aucune clé d'API externe ni API payante n'est nécessaire. Une fois les dépendances et le modèle installés, les analyses utilisent les données locales.

## 6. Lancement

Depuis la racine du dépôt, avec l'environnement virtuel activé :

```powershell
python -m streamlit run app.py
```

Ouvrir l'adresse indiquée par Streamlit, généralement `http://localhost:8501`.

L'interface propose un chat conversationnel et un dashboard interactif. Elle permet de consulter les résultats et les outils utilisés, de générer un dashboard par une demande en langage naturel ou de sélectionner manuellement ses paramètres.

### Tests et notebook

Tester le serveur MCP et ses échanges avec le client :

```powershell
python test_mcp_connection.py
```

Tester l'agent dans le terminal :

```powershell
python agent.py
```

Pour reproduire l'exploration, ouvrir `notebooks/01_exploration.ipynb` avec le noyau Python de l'environnement virtuel, puis exécuter les cellules dans l'ordre. Ollama doit être actif pour les tests de l'agent.

## 7. Exemples de questions testées et résultats

Les valeurs ci-dessous proviennent de la version du jeu de données utilisée dans le projet.

### Question simple

**« Quels sont les trois plus grands émetteurs de CO₂ en 2023 ? »**

| Rang | Pays | Émissions (Mt) |
|---:|---|---:|
| 1 | Chine | 12 303,093 |
| 2 | États-Unis | 4 924,078 |
| 3 | Inde | 3 049,351 |

Outil : `get_top_emitters`.

### Question multi-outils

**« Analyse l'évolution des émissions de CO₂ de la France entre 1990 et 2025, puis compare ses émissions avec celles de l'Allemagne et de la Chine en 2023. »**

Les émissions françaises diminuent de **35,478 %** entre 1990 et 2025, passant de 395,749 à 255,347 Mt. La série comprend 36 observations disponibles.

| Rang parmi les pays comparés | Pays | Émissions en 2023 (Mt) |
|---:|---|---:|
| 1 | Chine | 12 303,093 |
| 2 | Allemagne | 591,373 |
| 3 | France | 269,879 |

Outils : `get_country_statistics` et `compare_countries`. Il s'agit d'un classement parmi les trois pays comparés, et non d'un classement mondial.

### Question de suivi

**« Et par habitant ? »** (après la comparaison précédente)

L'agent réutilise les trois pays et l'année 2023 grâce à la mémoire conversationnelle.

| Pays | Émissions (tonnes par habitant) |
|---|---:|
| Chine | 8,648 |
| Allemagne | 6,995 |
| France | 4,062 |

Outil : `compare_countries`.

Dans le classement général des émissions par habitant en 2023, le Qatar arrive en tête (32,841 t/hab.), suivi du Bahreïn (24,947 t/hab.) et du Brunei (23,941 t/hab.).

### Génération d'un dashboard

**« Génère un dashboard sur l'Allemagne entre 2000 et 2025, avec le top 5 mondial des émissions en 2020. »**

L'outil `make_dashboard` est appelé avec les paramètres correspondants. Le résultat comprend trois KPI, deux classements (émissions totales et par habitant) et un graphique historique. Il est enregistré dans [assets/dashboard.html](assets/dashboard.html).

### Gestion des données indisponibles

**« Quel était le PIB de la France en 2025 ? »**

L'agent indique que la valeur n'est pas disponible plutôt que d'en inventer une. Le PIB du jeu de données s'arrête en 2022.

### Bilan des tests

| Catégorie | Résultat |
|---|---:|
| Appels directs des outils MCP | 5/5 |
| Cohérence des résultats Pandas / DuckDB | 14/14 |
| Tests de robustesse MCP | 5/5 |
| **Total des tests MCP** | **24/24** |
| Scénarios d'agent dans le notebook (simple, complexe, suivi) | 3/3 |

Un test d'intégration distinct a validé la découverte des cinq outils MCP et l'exécution de trois d'entre eux via `stdio`. Les tests de l'agent et des outils sont documentés dans le notebook.

## 8. Limites connues

- **Couverture des données :** les valeurs manquantes sont nombreuses dans les périodes anciennes. La disponibilité varie selon les pays, les années et les indicateurs ; les classements ne portent que sur les observations disponibles.
- **Périmètre :** les émissions excluent les changements d'utilisation des terres et les agrégats géographiques sont exclus du périmètre analytique. Les émissions par habitant sont une moyenne par entité, pas une mesure individuelle.
- **Absence de prévision et de causalité :** le projet décrit des observations historiques jusqu'en 2025. Il ne prédit pas les émissions futures et ne permet pas d'identifier les causes d'une évolution à lui seul.
- **Modèle local :** le temps de réponse dépend du matériel, du contexte conversationnel et du nombre d'appels. Les trois scénarios du notebook ont pris en moyenne environ 108 secondes sur la machine de développement.
- **Fiabilité :** les premiers essais ont révélé des valeurs inventées et une confusion entre rang local et mondial. Le formatage déterministe limite ces erreurs de restitution en exploitant les résultats réels des outils, mais ne garantit pas que le LLM choisisse toujours les bons outils ou paramètres.
- **Mémoire :** la mémoire conversationnelle est conservée en cours d'exécution ; elle n'est pas une base persistante.
- **Actualisation :** le projet exploite un instantané local des données. Les données historiques peuvent être révisées par les producteurs.

## Crédits

Données : [Our World in Data — CO₂ and Greenhouse Gas Emissions](https://github.com/owid/co2-data), Global Carbon Budget et autres producteurs référencés dans le dictionnaire des données.

Technologies : Python, Pandas, DuckDB, FastMCP, MCP, LangChain, LangGraph, Ollama, Plotly et Streamlit.
