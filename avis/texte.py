"""Nettoyage et découpage du texte français (fonctions pures, testées)."""

from __future__ import annotations

import re
import unicodedata

# Petite liste de mots vides français, suffisante pour des comptages de termes.
STOPWORDS = set(
    """
    a à afin ai aie aient aies ait alors après as au aucun aucune aujourd aussi autre autres aux avais avait
    avant avec avez avoir avons ayant b bah bien c ça car ce ceci cela celle celles celui cependant certes ces
    cet cette ceux chaque chez ci comme comment d dans de des deux depuis donc dont du durant e elle elles en
    encore entre es est et étaient était étant été être eu eux f fait faire fais faut fois g h hors i ici il ils
    j je jusqu l la là le les leur leurs lors lui m ma mais me même mêmes mes moi moins mon n ne ni non nos notre
    nous on ont ou où oui p par parce pas peu peut plus plutôt pour pourquoi qu quand que quel quelle quelles
    quels qui quoi r s sa sans se sera ses si sien son sont sous sur t ta te tes toi ton tous tout toute toutes
    très tu u un une unes uns v va vers voici voilà vos votre vous vu w x y z film films cinéma
    """.split()
)

_APOSTROPHE = re.compile(r"[’'`]")
_MOT = re.compile(r"[a-zàâäçéèêëîïôöûùüÿœæ]+(?:-[a-zàâäçéèêëîïôöûùüÿœæ]+)*")
_QUALIF = re.compile(r"\s*\(([^)]*)\)\s*$")


def normaliser(texte: str) -> str:
    """Minuscules, apostrophes unifiées, espaces réduits. Les accents sont gardés (sens en français)."""
    texte = unicodedata.normalize("NFC", texte)
    texte = _APOSTROPHE.sub("'", texte.lower())
    return re.sub(r"\s+", " ", texte).strip()


def tokens(texte: str, garder_mots_vides: bool = False) -> list[str]:
    """Mots d'au moins 2 lettres, élisions retirées (l'avare -> avare)."""
    mots = _MOT.findall(normaliser(texte).replace("'", " "))
    return [m for m in mots if len(m) > 1 and (garder_mots_vides or m not in STOPWORDS)]


def separer_qualificatif(titre_wikipedia: str) -> tuple[str, str | None]:
    """« Le Voyage (pièce de théâtre) » -> (« Le Voyage », « pièce de théâtre »).

    Wikipédia ajoute ce qualificatif quand un titre est ambigu avec un autre article."""
    m = _QUALIF.search(titre_wikipedia)
    if not m:
        return titre_wikipedia.strip(), None
    return titre_wikipedia[: m.start()].strip(), m.group(1).strip()
