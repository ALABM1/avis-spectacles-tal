"""Intensité de réception d'une œuvre : volume de messages combiné à la force des opinions.

Chaque avis a un score de polarité s dans [-1, 1] (-1 très négatif, 0 neutre, 1 très positif).
force = |s|, et intensité = log(1 + volume) x force moyenne. Le logarithme évite qu'une œuvre très
commentée mais tiède écrase une œuvre moins commentée qui suscite des avis tranchés. La polarité
moyenne est donnée à part : intensité et polarité sont deux mesures différentes.
"""

from __future__ import annotations

import math
from collections import defaultdict


def score_depuis_etoiles(etoiles: int) -> float:
    return (etoiles - 3) / 2


def score_depuis_proba(p_positif: float) -> float:
    return 2 * p_positif - 1


def intensite_par_oeuvre(avis: list[tuple[str, float]]) -> dict[str, dict[str, float]]:
    """avis = [(œuvre, score dans [-1, 1])] -> {œuvre: {volume, force_moyenne, polarite_moyenne, intensite}}."""
    groupes: dict[str, list[float]] = defaultdict(list)
    for oeuvre, s in avis:
        groupes[oeuvre].append(s)
    res = {}
    for oeuvre, scores in groupes.items():
        force = sum(abs(s) for s in scores) / len(scores)
        res[oeuvre] = {
            "volume": len(scores),
            "force_moyenne": round(force, 3),
            "polarite_moyenne": round(sum(scores) / len(scores), 3),
            "intensite": round(math.log1p(len(scores)) * force, 3),
        }
    return dict(sorted(res.items(), key=lambda kv: kv[1]["intensite"], reverse=True))
