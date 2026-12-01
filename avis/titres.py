"""Titres ambigus et repérage d'une œuvre dans un texte.

Problème : un titre comme « Les Bonnes » ou « Le Voyage » est aussi une suite de mots courants. Un
filtre par simple correspondance garderait des messages qui ne parlent pas de l'œuvre.

Heuristique : un titre est jugé ambigu si tous ses mots pleins sont fréquents dans un corpus de
référence (ici les avis). Pour un titre ambigu, on n'accepte une mention que si le titre est écrit
avec ses majuscules ou entre guillemets, ou s'il est proche d'un mot du domaine (pièce, mise en scène...).
"""

from __future__ import annotations

import re
from collections import Counter

from avis.texte import normaliser, tokens

# Mots propres au théâtre. Une première version incluait aussi « jeu », « acteurs », « scène » ou « public » :
# ces mots sont aussi courants dans les avis de films, et presque toutes les mentions acceptées étaient fausses.
MOTS_DOMAINE = {"pièce", "théâtre", "planches", "comédien", "comédienne", "comédiens", "comédiennes",
                "représentation", "dramaturge", "festival", "avignon", "off"}


def est_ambigu(titre: str, freq: Counter[str], seuil: int = 20) -> bool:
    """Ambigu si le titre tient en un seul mot (souvent un nom commun ou un personnage connu, ex. « César »),
    ou si tous ses mots pleins sont fréquents dans le corpus de référence (au moins `seuil` occurrences)."""
    mots = tokens(titre)
    return bool(mots) and (len(titre.split()) == 1 or all(freq[m] >= seuil for m in mots))


def mentionne(texte: str, titre: str, ambigu: bool, fenetre: int = 8) -> bool:
    """La phrase parle-t-elle de l'œuvre ? Règle stricte pour les titres ambigus."""
    if normaliser(titre) not in normaliser(texte):
        return False
    if not ambigu:
        return True
    if re.search(r"[«\"“]\s*" + re.escape(titre) + r"\s*[»\"”]", texte):
        return True  # entre guillemets
    if re.search(r"[\w,;:] " + re.escape(titre) + r"\b", texte):
        return True  # avec ses majuscules au milieu d'une phrase (une majuscule de début de phrase ne compte pas)
    mots = normaliser(texte).split()
    debut = normaliser(texte).find(normaliser(titre))
    pos = len(normaliser(texte)[:debut].split())
    voisins = mots[max(0, pos - fenetre): pos + len(titre.split()) + fenetre]
    return any(m.strip(".,;:!?") in MOTS_DOMAINE for m in voisins)
