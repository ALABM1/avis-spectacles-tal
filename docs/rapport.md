# Rapport détaillé

[← Retour au README](../README.md)

Petit pipeline de TAL sur des avis en français, construit pour comprendre les étapes d'une étude de réception d'œuvres : collecter proprement, mesurer la polarité, faire ressortir les thèmes, repérer une œuvre dans un texte malgré les titres ambigus, et calculer une intensité de réception.

Projet personnel (novembre 2026). Tous les chiffres ci-dessous viennent de `../results/metrics.json`, produit par la commande de la section « Relancer ».

## Données et légalité

| Source | Ce qui est collecté | Comment | Licence et règles |
|---|---|---|---|
| Wikipédia FR, catégorie « Pièce de théâtre française » et ses sous-catégories | 351 titres de pièces | Scraping HTML (requests + BeautifulSoup), parcours en largeur sur 15 pages | CC BY-SA. robots.txt lu avant chaque domaine |
| Corpus Allociné (`tblard/allocine`, Hugging Face) | 4 000 avis d'entraînement et 2 000 avis de test, étiquetés positif ou négatif | API datasets-server de Hugging Face, échantillon tiré avec une graine fixe (2026) | MIT |

Choix faits pour une collecte respectueuse :
- **robots.txt appliqué dans le code.** La pagination des catégories Wikipédia passe par `/w/index.php`, interdit aux robots. Le collecteur ne la suit pas (1 page ignorée, notée dans le journal) et parcourt les sous-catégories en `/wiki/`, autorisées.
- **Une requête toutes les 2 secondes**, attente prolongée sur une réponse 429 (trop de requêtes), cache disque : une page n'est jamais téléchargée deux fois.
- **User-Agent explicite** qui dit qu'il s'agit d'un projet d'étudiant.
- **Aucune donnée personnelle conservée** : ni pseudo, ni profil, ni date de publication. Seuls le texte de l'avis et son étiquette sont gardés.
- **Le site du Festival Off n'est pas collecté.** Son robots.txt autorise la plupart des pages, mais ses mentions légales interdisent la reproduction du contenu sans autorisation. Un projet réel passerait par un accord avec l'organisateur, comme le fait le projet FESTI-VISU avec les bases d'AF&C.

## Résultats

### 1. Polarité

| Méthode | Avis évalués | Exactitude | F1 macro | Part de « neutre » | Exactitude hors neutre |
|---|---:|---:|---:|---:|---:|
| Naive Bayes (sac de mots, entraîné sur 4 000 avis) | 2 000 | 0,884 | 0,884 | 0 | 0,884 |
| Naive Bayes, mêmes 300 avis que le modèle de langue | 300 | 0,903 | 0,902 | 0 | 0,903 |
| Modèle de langue `llama3.2:3b` (Ollama, local, zéro exemple, note de 1 à 5) | 300 | 0,850 | 0,897 | 0,10 | 0,944 |

Lecture :
- Le modèle de langue note chaque avis de 1 à 5 étoiles. La note devient une polarité (1-2 négatif, 3 neutre, 4-5 positif). Les étiquettes Allociné n'ont pas de classe neutre : une réponse « neutre » compte comme une erreur dans l'exactitude stricte.
- Sur les 270 avis qu'il ne classe pas neutres, le modèle de langue se trompe moins que Naive Bayes (0,944 contre 0,903). Il met 30 avis en neutre, dont 25 étiquetés négatifs : les avis négatifs mais nuancés sont ceux qu'il hésite à trancher.
- Distribution des notes : 1 étoile (2), 2 (135), 3 (30), 4 (86), 5 (47). Le modèle n'utilise presque jamais la note 1, ce qui écrase la force des opinions négatives.
- Coût : 2,99 secondes par avis sur un GPU de portable de 4 Go, contre un temps négligeable pour Naive Bayes.
- `qwen3:4b` a été essayé d'abord, mais il écrit son raisonnement au lieu de répondre par un chiffre, même avec `think: false`. Il est donc écarté.

### 2. Thèmes propres aux avis positifs et négatifs

Méthode : log-odds ratio avec a priori de Dirichlet informatif (Monroe, Colaresi et Quinn, 2008), calculé sur les 2 000 avis de test, avec les 4 000 avis d'entraînement comme a priori. Le score z corrige le bruit des mots rares.

- Avis positifs : excellent (7,6), magnifique (6,2), oeuvre (5,2), chef oeuvre (4,9), parfait (4,5), émouvant (4,1), merveille (3,9).
- Avis négatifs : rien (−9,1), mauvais (−8,4), mal (−7,6), intérêt (−6,6), ridicule (−5,8), ennuyeux (−5,5), scénario (−5,5), nul (−5,3).

Le mot « scénario » est typique des avis négatifs : les spectateurs nomment le scénario surtout pour le critiquer.

### 3. Titres ambigus

Un titre comme « Le Scénario », « Domino » ou « César » est aussi un mot courant, un personnage ou un autre film. Filtrer les messages par simple correspondance de texte garde surtout des faux positifs.

Heuristique : un titre est ambigu s'il tient en un mot, ou si tous ses mots pleins sont fréquents dans les avis d'entraînement. Un titre ambigu n'est accepté que s'il apparaît entre guillemets, avec ses majuscules au milieu d'une phrase, ou près d'un mot propre au théâtre (pièce, théâtre, comédien, représentation…).

- Contrôle sans vérité terrain : Wikipédia ajoute un qualificatif (« (pièce de théâtre) ») quand un titre a un homonyme. Sur 349 titres, Wikipédia en qualifie 110 et l'heuristique en juge 114 ambigus, dont 71 en commun. C'est un indice d'accord, pas une évaluation : les deux critères ne mesurent pas la même chose.
- Sur les 2 000 avis de test, la correspondance de texte simple trouve **351** mentions de titres. La règle en garde **27** (liste complète dans `../results/mentions-2000-avis.txt`).
- Itération : une première version acceptait aussi les titres proches de mots comme « jeu », « acteurs » ou « scène ». Ces mots sont aussi ceux des avis de films, et elle gardait 98 mentions (`../results/metrics-v1-regle-large.json`). La version actuelle n'utilise que des mots propres au théâtre et ignore les majuscules de début de phrase.
- Limite visible dans la liste : la plupart des 27 mentions restantes désignent un film homonyme (« Domino »), un personnage (« César ») ou une personne (« Ariane » Ascaride), pas la pièce. Une règle sur la forme du texte ne suffit pas : il faut relier la mention à une fiche d'œuvre (auteur, compagnie, dates), ce qui est un problème de liage d'entités.

### 4. Intensité de réception

Chaque avis a un score s dans [−1, 1] (note du modèle de langue ramenée à cette échelle). Pour une œuvre : force = moyenne de |s|, intensité = log(1 + volume) × force, et la polarité moyenne est donnée à part.

Sur les 300 avis notés par le modèle de langue, la règle trouve 5 mentions (Brutus, César, Arsène Lupin, Domino, La Culotte), une par œuvre. Le calcul fonctionne (`../results/metrics.json`), mais le corpus est fait d'avis de films : ces chiffres ne mesurent pas la réception de pièces. Avec un vrai corpus de messages sur des spectacles, la même fonction donnerait une intensité par spectacle.

## Relancer

```bash
uv sync
uv run pytest                                   # 8 tests sur les fonctions pures
ollama pull llama3.2:3b                         # seulement pour l'étape du modèle de langue
uv run python -m avis.run --n-llm 300           # environ 15 minutes (901 s mesurées), presque tout pour le modèle de langue
uv run python -m avis.run --n-llm 0             # sans modèle de langue, environ 20 secondes avec le cache
```

La première exécution télécharge les pages (une requête toutes les 2 secondes). Les suivantes lisent le cache `data/cache/`.

## Organisation

```
avis/collecte.py    robots.txt, délai, cache, scraping Wikipédia, API Hugging Face
avis/texte.py       normalisation, découpage en mots, mots vides
avis/polarite.py    Naive Bayes, notation par modèle de langue, évaluation
avis/themes.py      log-odds ratio avec a priori de Dirichlet
avis/titres.py      titres ambigus et repérage des mentions
avis/intensite.py   intensité et polarité moyenne par œuvre
avis/run.py         enchaîne tout, écrit results/metrics.json
```

## Limites

- Le corpus étiqueté porte sur des films, pas sur des spectacles vivants. Il sert à valider les méthodes de polarité, pas à mesurer la réception de pièces.
- Une seule exécution, sur 300 avis pour le modèle de langue : les écarts entre méthodes sont indicatifs.
- La désambiguïsation est évaluée sans vérité terrain annotée.
- L'échantillon Allociné est tiré par blocs de 100 avis consécutifs (pages de l'API), puis mélangé.
