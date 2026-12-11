# Source du jeu de données

## Informations générales

- **Nom :** CO₂ and Greenhouse Gas Emissions
- **Fournisseur :** Our World in Data (OWID)
- **Site officiel :** https://ourworldindata.org/co2-and-other-greenhouse-gas-emissions
- **Dépôt officiel :** https://github.com/owid/co2-data
- **Date de téléchargement :** 11/12/2026
- **Format :** CSV
- **Fichier local :** `owid_co2.csv`
- **Dictionnaire des données :** `codebook.csv`

## Licence

Les données produites par Our World in Data sont disponibles sous licence Creative Commons BY. Les conditions de licence des sources tierces doivent également être respectées.

## Description

Ce jeu de données rassemble des indicateurs historiques sur les émissions de CO₂, les émissions de gaz à effet de serre, la population, le PIB et la consommation énergétique.

Les observations sont organisées par entité géographique et par année.

## Dimensions

- **Nombre de lignes :** 56 269
- **Nombre de colonnes :** 79
- **Période couverte :** 1750–2025
- **Nombre d'entités géographiques :** 259
- **Granularité :** une observation par entité géographique et par année (unicité à vérifier lors du nettoyage).

Le jeu de données contient des pays, des territoires et des agrégats géographiques. La disponibilité des indicateurs varie selon les entités et les années.

## Principales colonnes

| Colonne | Description |
|---|---|
| country | Pays ou région |
| year | Année |
| iso_code | Code ISO du pays |
| population | Population |
| co2 | Émissions annuelles de CO₂ |
| co2_per_capita | Émissions de CO₂ par habitant |
| gdp | Produit intérieur brut |
| coal_co2 | Émissions liées au charbon |
| oil_co2 | Émissions liées au pétrole |
| gas_co2 | Émissions liées au gaz |

## Limites préliminaires

- Présence potentielle de valeurs manquantes.
- Disponibilité variable des indicateurs selon les pays et les années.
- Présence d'agrégats géographiques pouvant entraîner des doubles comptages.
- Données historiques susceptibles d'être révisées.

Ces limites seront étudiées dans le notebook d'exploration.