"""Thèmes qui distinguent deux groupes d'avis : log-odds ratio avec a priori de Dirichlet informatif.

Méthode de Monroe, Colaresi et Quinn (2008), « Fightin' Words ». Elle compare la fréquence d'un mot dans
deux corpus en corrigeant le bruit des mots rares, ce qu'un simple ratio de fréquences ne fait pas.
"""

from __future__ import annotations

import math
from collections import Counter

from avis.texte import tokens


def compter(textes: list[str], bigrammes: bool = True) -> Counter[str]:
    c: Counter[str] = Counter()
    for t in textes:
        toks = tokens(t)
        c.update(toks)
        if bigrammes:
            c.update(f"{a} {b}" for a, b in zip(toks, toks[1:], strict=False))
    return c


def log_odds(groupe_a: Counter[str], groupe_b: Counter[str], prior: Counter[str], min_freq: int = 5,
             a0: float = 1000.0) -> list[tuple[str, float]]:
    """Score z par terme : positif = typique du groupe A, négatif = typique du groupe B."""
    na, nb, np_ = sum(groupe_a.values()), sum(groupe_b.values()), sum(prior.values())
    scores = []
    for w in set(groupe_a) | set(groupe_b):
        if groupe_a[w] + groupe_b[w] < min_freq:
            continue
        aw = a0 * prior[w] / np_ if prior[w] else 0.01
        la = math.log((groupe_a[w] + aw) / (na + a0 - groupe_a[w] - aw))
        lb = math.log((groupe_b[w] + aw) / (nb + a0 - groupe_b[w] - aw))
        var = 1 / (groupe_a[w] + aw) + 1 / (groupe_b[w] + aw)
        scores.append((w, (la - lb) / math.sqrt(var)))
    return sorted(scores, key=lambda x: x[1], reverse=True)
