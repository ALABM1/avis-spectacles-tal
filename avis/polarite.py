"""Polarité : un modèle de référence lexical (Naive Bayes) et un modèle de langue local (zéro exemple).

Le modèle de langue note chaque avis de 1 à 5 étoiles. La note devient une polarité (1-2 négatif,
3 neutre, 4-5 positif) et une force d'opinion (distance à 3), réutilisée pour l'intensité de réception.
"""

from __future__ import annotations

import math
import re
from collections import Counter

import requests

from avis.texte import tokens

OLLAMA = "http://localhost:11434/api/chat"
CLASSES = ("négatif", "neutre", "positif")

PROMPT = (
    "Voici un avis de spectateur. Donne la note que l'auteur attribue à l'œuvre, de 1 (très négatif) "
    "à 5 (très positif), 3 voulant dire mitigé ou neutre. Réponds uniquement par un chiffre.\n\nAvis : {avis}"
)


def etoiles_vers_polarite(etoiles: int) -> str:
    if not 1 <= etoiles <= 5:
        raise ValueError(f"note hors échelle : {etoiles}")
    return "négatif" if etoiles <= 2 else "neutre" if etoiles == 3 else "positif"


def force_opinion(etoiles: int) -> float:
    """0 pour un avis neutre (3), 1 pour un avis extrême (1 ou 5)."""
    return abs(etoiles - 3) / 2


def lire_etoiles(reponse: str) -> int | None:
    m = re.search(r"[1-5]", reponse)
    return int(m.group()) if m else None


def noter_llm(texte: str, modele: str, max_car: int = 1500) -> tuple[int | None, str]:
    rep = requests.post(OLLAMA, timeout=300, json={
        "model": modele, "stream": False, "think": False,
        "options": {"temperature": 0, "num_predict": 4},
        "messages": [{"role": "user", "content": PROMPT.format(avis=texte[:max_car])}],
    })
    rep.raise_for_status()
    brut = rep.json()["message"]["content"]
    return lire_etoiles(brut), brut


class NaiveBayes:
    """Naive Bayes multinomial à lissage de Laplace, entraîné sur des avis étiquetés."""

    def __init__(self) -> None:
        self.compte: dict[str, Counter[str]] = {}
        self.total: dict[str, int] = {}
        self.prior: dict[str, float] = {}
        self.vocab: set[str] = set()

    def entrainer(self, textes: list[str], labels: list[str]) -> NaiveBayes:
        for lab in set(labels):
            self.compte[lab] = Counter()
        for t, lab in zip(textes, labels, strict=True):
            self.compte[lab].update(tokens(t))
        self.vocab = set().union(*self.compte.values())
        self.total = {lab: sum(c.values()) for lab, c in self.compte.items()}
        n = Counter(labels)
        self.prior = {lab: math.log(n[lab] / len(labels)) for lab in n}
        return self

    def proba_positif(self, texte: str) -> float:
        v = len(self.vocab)
        score = {lab: self.prior[lab] + sum(math.log((self.compte[lab][m] + 1) / (self.total[lab] + v))
                                            for m in tokens(texte) if m in self.vocab)
                 for lab in self.compte}
        diff = score["négatif"] - score["positif"]
        return 1 / (1 + math.exp(min(diff, 700)))


def evaluer(vrais: list[str], predits: list[str]) -> dict[str, object]:
    """Exactitude et F1 macro sur les classes vraies (positif, négatif).

    Les étiquettes du corpus sont binaires : une prédiction « neutre » est comptée comme une erreur
    dans l'exactitude stricte, et le taux de « neutre » est donné à part."""
    n = len(vrais)
    exact = sum(v == p for v, p in zip(vrais, predits, strict=True)) / n
    f1s = []
    for c in ("positif", "négatif"):
        tp = sum(v == c and p == c for v, p in zip(vrais, predits, strict=True))
        fp = sum(v != c and p == c for v, p in zip(vrais, predits, strict=True))
        fn = sum(v == c and p != c for v, p in zip(vrais, predits, strict=True))
        prec = tp / (tp + fp) if tp + fp else 0.0
        rap = tp / (tp + fn) if tp + fn else 0.0
        f1s.append(2 * prec * rap / (prec + rap) if prec + rap else 0.0)
    tranches = [(v, p) for v, p in zip(vrais, predits, strict=True) if p != "neutre"]
    matrice = {v: {p: sum(1 for a, b in zip(vrais, predits, strict=True) if a == v and b == p) for p in CLASSES}
               for v in ("négatif", "positif")}
    return {
        "n": n,
        "exactitude": round(exact, 3),
        "f1_macro": round(sum(f1s) / 2, 3),
        "taux_neutre": round(sum(p == "neutre" for p in predits) / n, 3),
        "exactitude_hors_neutre": round(sum(v == p for v, p in tranches) / len(tranches), 3) if tranches else None,
        "matrice": matrice,
    }
