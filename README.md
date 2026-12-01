<p align="center">
  <img src="docs/figures/banniere.svg" alt="avis-spectacles-tal : scraping, polarité, thèmes, titres ambigus, intensité" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/uv-package%20manager-DE5FE9" alt="uv">
  <img src="https://img.shields.io/badge/Ollama-llama3.2%3A3b%20local-000000?logo=ollama&logoColor=white" alt="Ollama">
  <img src="https://img.shields.io/badge/tests-8%20passed-12B76A" alt="8 tests">
  <img src="https://img.shields.io/badge/robots.txt-respecté-6941C6" alt="robots.txt respecté">
</p>

<p align="center"><b>Un pipeline de TAL de bout en bout sur des avis en français.</b><br>
Il collecte proprement, mesure la polarité, extrait les thèmes, repère les œuvres malgré les titres ambigus et calcule une intensité de réception.</p>

---

## En bref

| | Résultat |
|---|---|
| 🕸️ **Collecte** | 351 titres de pièces scrapés sur Wikipédia (robots.txt appliqué dans le code), 6 000 avis Allociné via API |
| 🎯 **Polarité** | Naive Bayes F1 **0,902** contre llama3.2:3b local **0,897** sur les mêmes 300 avis |
| 🔍 **Constat** | Le modèle de langue se trompe moins quand il tranche (**0,944**), mais met 10 % des avis en neutre, dont 25 sur 30 négatifs |
| 🏷️ **Titres ambigus** | 351 mentions trouvées par correspondance simple, **27** après la règle, et la plupart restent des homonymes |

## Architecture

```mermaid
flowchart LR
    subgraph Collecte
        W[Wikipédia FR<br/>scraping HTML] --> R{robots.txt<br/>délai 2 s · cache}
        H[Hugging Face<br/>API Allociné] --> C
        R --> C[(Corpus<br/>titres + avis)]
    end
    subgraph Analyse
        C --> P1[Naive Bayes]
        C --> P2[llama3.2:3b<br/>zéro exemple]
        C --> T[Log-odds<br/>Dirichlet]
        C --> D[Titres ambigus<br/>règles de contexte]
    end
    P1 & P2 --> E[Évaluation<br/>F1 · matrice]
    P2 & D --> I[Intensité de réception<br/>log volume × force]
    E & T & I --> M[(results/<br/>metrics.json)]
```

## Résultats

<p align="center"><img src="docs/figures/polarite.svg" alt="Comparaison de la polarité : Naive Bayes et llama3.2:3b" width="100%"></p>

Le petit modèle local ne fait pas mieux qu'un Naive Bayes entraîné sur 4 000 avis, et il coûte 3 secondes par avis contre un temps négligeable.

<p align="center"><img src="docs/figures/etoiles.svg" alt="Distribution des notes données par le modèle" width="100%"></p>

Le modèle n'utilise presque jamais la note 1, donc la force des opinions négatives est sous-estimée. C'est un problème direct pour une mesure d'intensité.

<p align="center"><img src="docs/figures/themes.svg" alt="Mots caractéristiques des avis positifs et négatifs" width="100%"></p>

Le mot "scénario" est typique des avis négatifs : les spectateurs le citent surtout pour le critiquer.

<p align="center"><img src="docs/figures/titres.svg" alt="Filtrage des titres ambigus" width="100%"></p>

Une règle sur la forme du texte ne suffit pas. Pour relier une mention à une œuvre, il faut du liage d'entités (auteur, compagnie, dates).

## Démarrage rapide

```bash
uv sync
uv run pytest                          # 8 tests
ollama pull llama3.2:3b                # pour l'étape du modèle de langue
uv run python -m avis.run --n-llm 300  # environ 15 min, presque tout pour le modèle
uv run python -m avis.run --n-llm 0    # sans modèle de langue, environ 20 s
uv run python scripts/figures.py       # régénère les figures depuis results/metrics.json
```

## Structure

```
avis/
├── collecte.py    robots.txt, délai, cache, scraping Wikipédia, API Hugging Face
├── texte.py       normalisation, découpage en mots, mots vides
├── polarite.py    Naive Bayes, notation par modèle de langue, évaluation
├── themes.py      log-odds ratio avec a priori de Dirichlet
├── titres.py      titres ambigus et repérage des mentions
├── intensite.py   intensité et polarité moyenne par œuvre
└── run.py         enchaîne tout, écrit results/metrics.json
scripts/figures.py figures SVG du README (bibliothèque standard uniquement)
```

## Collecte responsable

- robots.txt lu avant chaque domaine et appliqué dans le code, une requête toutes les 2 secondes, cache disque, User-Agent explicite.
- Aucune donnée personnelle conservée : seuls le texte de l'avis et son étiquette sont gardés.
- Le site du Festival Off n'est **pas** collecté. Ses mentions légales interdisent la reproduction du contenu sans autorisation.

## Limites

- Les avis étiquetés portent sur des films, pas sur des spectacles vivants : ils valident les méthodes, pas la réception de pièces.
- Une seule exécution, 300 avis pour le modèle de langue : les écarts entre méthodes sont indicatifs.
- La désambiguïsation des titres est évaluée sans vérité terrain annotée.

📄 **Méthodes, chiffres et choix détaillés : [docs/rapport.md](docs/rapport.md)**
