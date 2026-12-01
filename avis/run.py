"""Lance tout le pipeline et écrit results/metrics.json et results/rapport.md.

uv run python -m avis.run [--n-llm 300] [--modele qwen3-4b-8k]
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from avis.collecte import avis_allocine, titres_wikipedia
from avis.intensite import intensite_par_oeuvre, score_depuis_etoiles, score_depuis_proba
from avis.polarite import NaiveBayes, etoiles_vers_polarite, evaluer, noter_llm
from avis.texte import separer_qualificatif, tokens
from avis.themes import compter, log_odds
from avis.titres import est_ambigu, mentionne

CATEGORIE = "https://fr.wikipedia.org/wiki/Cat%C3%A9gorie:Pi%C3%A8ce_de_th%C3%A9%C3%A2tre_fran%C3%A7aise"
OUT = Path("results")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-train", type=int, default=4000)
    ap.add_argument("--n-test", type=int, default=2000)
    ap.add_argument("--n-llm", type=int, default=300)
    ap.add_argument("--modele", default="llama3.2:3b")
    ap.add_argument("--graine", type=int, default=2026)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    t0 = time.monotonic()
    m: dict[str, object] = {"parametres": vars(a)}

    # 1. Collecte
    titres, journal = titres_wikipedia(CATEGORIE, pages_max=15)
    train = avis_allocine("train", a.n_train, a.graine)
    test = avis_allocine("test", a.n_test, a.graine)
    m["collecte"] = {"titres": len(titres), "avis_train": len(train), "avis_test": len(test),
                     "pages_non_suivies_robots": len(journal)}
    (Path("data") / "titres.json").write_text(json.dumps(titres, ensure_ascii=False, indent=1), encoding="utf-8")
    print("collecte", m["collecte"], f"{time.monotonic() - t0:.0f}s")

    # 2. Polarité, référence lexicale
    nb = NaiveBayes().entrainer([x["texte"] for x in train], [x["label"] for x in train])
    def nb_label(p: float) -> str:
        return "positif" if p >= 0.5 else "négatif"
    m["naive_bayes"] = evaluer([x["label"] for x in test], [nb_label(nb.proba_positif(x["texte"])) for x in test])
    print("naive bayes", m["naive_bayes"])

    # 3. Polarité, modèle de langue (sous-échantillon, inférence locale lente). --n-llm 0 pour sauter.
    sous = test[: a.n_llm]
    notes: list[int] = []
    echecs, t1 = 0, time.monotonic()
    for i, x in enumerate(sous):
        etoiles, _ = noter_llm(x["texte"], a.modele)
        if etoiles is None:
            echecs += 1
            etoiles = 3
        notes.append(etoiles)
        if (i + 1) % 50 == 0:
            print(f"  llm {i + 1}/{len(sous)} {time.monotonic() - t1:.0f}s")
    if sous:
        vrais = [x["label"] for x in sous]
        m["llm"] = evaluer(vrais, [etoiles_vers_polarite(e) for e in notes])
        m["llm"]["reponses_illisibles"] = echecs
        m["llm"]["distribution_etoiles"] = dict(sorted(Counter(notes).items()))
        m["llm"]["secondes_par_avis"] = round((time.monotonic() - t1) / len(sous), 2)
        m["naive_bayes_meme_echantillon"] = evaluer(vrais, [nb_label(nb.proba_positif(x["texte"])) for x in sous])
        print("llm", m["llm"])

    # 4. Thèmes propres aux avis positifs et négatifs
    pos = compter([x["texte"] for x in test if x["label"] == "positif"])
    neg = compter([x["texte"] for x in test if x["label"] == "négatif"])
    prior = compter([x["texte"] for x in train])
    scores = log_odds(pos, neg, prior)
    m["themes"] = {"positif": [[w, round(z, 1)] for w, z in scores[:15]],
                   "négatif": [[w, round(z, 1)] for w, z in scores[::-1][:15]]}

    # 5. Titres ambigus : heuristique comparée au qualificatif ajouté par Wikipédia
    freq = Counter(t for x in train for t in tokens(x["texte"]))
    lignes = []
    for t in titres:
        nom, qualif = separer_qualificatif(t["titre_wikipedia"])
        if tokens(nom):
            lignes.append((nom, qualif is not None, est_ambigu(nom, freq)))
    vp = sum(q and h for _, q, h in lignes)
    m["titres"] = {
        "titres_analyses": len(lignes),
        "qualifies_par_wikipedia": sum(q for _, q, _ in lignes),
        "ambigus_selon_heuristique": sum(h for _, _, h in lignes),
        "accord_les_deux": vp,
        "exemples_ambigus": [n for n, _, h in lignes if h][:20],
    }

    # 6. Mentions de pièces dans les avis, puis intensité de réception par œuvre.
    # Score de polarité : note du modèle de langue si l'étape 3 a tourné, sinon probabilité Naive Bayes.
    ambigu = {n: h for n, _, h in lignes}
    if sous:
        corpus = [(x["texte"], score_depuis_etoiles(e)) for x, e in zip(sous, notes, strict=True)]
        source = "modèle de langue"
    else:
        corpus = [(x["texte"], score_depuis_proba(nb.proba_positif(x["texte"]))) for x in test]
        source = "Naive Bayes"
    mentions = [(n, sc) for texte, sc in corpus for n in ambigu if len(n) > 3 and mentionne(texte, n, ambigu[n])]
    m["intensite"] = {"source_du_score": source, "avis_parcourus": len(corpus), "mentions": len(mentions),
                      "par_oeuvre": intensite_par_oeuvre(mentions)}

    m["duree_s"] = round(time.monotonic() - t0)
    (OUT / "metrics.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: m[k] for k in ("titres", "intensite", "duree_s")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
