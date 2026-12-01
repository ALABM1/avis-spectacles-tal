"""Génère les figures SVG du README à partir de results/metrics.json (stdlib uniquement).

    uv run python scripts/figures.py
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "docs" / "figures"

FOND = "#ffffff"
BORD = "#e4e7ec"
TEXTE = "#1d2939"
DOUX = "#667085"
GRILLE = "#f2f4f7"
NB = "#7a8699"
LLM = "#6941c6"
POS = "#12b76a"
NEG = "#f04438"
NEUTRE = "#fdb022"
POLICE = "font-family=\"Inter, 'Segoe UI', Helvetica, Arial, sans-serif\""


def carte(largeur: int, hauteur: int, titre: str, sous_titre: str, corps: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{largeur}" height="{hauteur}" viewBox="0 0 {largeur} {hauteur}" {POLICE}>
<rect x="0.5" y="0.5" width="{largeur - 1}" height="{hauteur - 1}" rx="14" fill="{FOND}" stroke="{BORD}"/>
<text x="28" y="40" font-size="19" font-weight="700" fill="{TEXTE}">{escape(titre)}</text>
<text x="28" y="63" font-size="13" fill="{DOUX}">{escape(sous_titre)}</text>
{corps}
</svg>
"""


def fr(x: float, n: int = 3) -> str:
    return f"{x:.{n}f}".replace(".", ",")


def banniere() -> str:
    etapes = ["Scraping", "Polarité", "Thèmes", "Titres ambigus", "Intensité"]
    l, h = 900, 230
    x, puces = 60, []
    for i, e in enumerate(etapes):
        w = 26 + 8.2 * len(e)
        puces.append(
            f'<rect x="{x}" y="150" width="{w:.0f}" height="34" rx="17" fill="#ffffff" fill-opacity="0.14" stroke="#ffffff" stroke-opacity="0.35"/>'
            f'<text x="{x + w / 2:.0f}" y="172" font-size="14" font-weight="600" fill="#ffffff" text-anchor="middle">{escape(e)}</text>'
        )
        if i < len(etapes) - 1:
            puces.append(f'<text x="{x + w + 11:.0f}" y="172" font-size="15" fill="#ffffff" fill-opacity="0.7" text-anchor="middle">→</text>')
        x += w + 22
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{l}" height="{h}" viewBox="0 0 {l} {h}" {POLICE}>
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3b1d8f"/><stop offset="1" stop-color="#7f56d9"/></linearGradient></defs>
<rect width="{l}" height="{h}" rx="18" fill="url(#g)"/>
<circle cx="820" cy="40" r="110" fill="#ffffff" fill-opacity="0.06"/>
<circle cx="760" cy="210" r="70" fill="#ffffff" fill-opacity="0.05"/>
<text x="60" y="78" font-size="38" font-weight="800" fill="#ffffff">avis-spectacles-tal</text>
<text x="60" y="114" font-size="17" fill="#ffffff" fill-opacity="0.85">Mesurer la réception d'œuvres dans des textes d'opinion en français</text>
{''.join(puces)}
</svg>
"""


def polarite(m: dict) -> str:
    lignes = [
        ("Naive Bayes, 2 000 avis", m["naive_bayes"], NB),
        ("Naive Bayes, mêmes 300 avis", m["naive_bayes_meme_echantillon"], NB),
        ("llama3.2:3b local, zéro exemple, 300 avis", m["llm"], LLM),
    ]
    metriques = [("F1 macro", "f1_macro"), ("Exactitude hors neutre", "exactitude_hors_neutre")]
    l, h = 900, 330
    x0, x1 = 330, 840
    lo, hi = 0.80, 1.00
    sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)  # noqa: E731
    c = []
    for t in (0.80, 0.85, 0.90, 0.95, 1.00):
        c.append(f'<line x1="{sx(t):.0f}" y1="92" x2="{sx(t):.0f}" y2="290" stroke="{GRILLE}" stroke-width="2"/>')
        c.append(f'<text x="{sx(t):.0f}" y="310" font-size="12" fill="{DOUX}" text-anchor="middle">{fr(t, 2)}</text>')
    y = 100
    for nom_m, cle in metriques:
        c.append(f'<text x="28" y="{y + 4}" font-size="12" font-weight="700" fill="{DOUX}" letter-spacing="0.6">{escape(nom_m.upper())}</text>')
        y += 14
        for nom, d, couleur in lignes:
            v = d[cle]
            c.append(f'<text x="{x0 - 12}" y="{y + 14}" font-size="13" fill="{TEXTE}" text-anchor="end">{escape(nom)}</text>')
            c.append(f'<rect x="{x0}" y="{y + 2}" width="{sx(v) - x0:.0f}" height="18" rx="4" fill="{couleur}"/>')
            c.append(f'<text x="{sx(v) + 8:.0f}" y="{y + 16}" font-size="13" font-weight="700" fill="{TEXTE}">{fr(v)}</text>')
            y += 26
        y += 12
    return carte(l, h, "Polarité : un petit modèle local ne bat pas Naive Bayes",
                 "Axe tronqué à 0,80. Le modèle tranche mieux quand il tranche, mais classe 10 % des avis en neutre.",
                 "\n".join(c))


def etoiles(m: dict) -> str:
    dist = {int(k): v for k, v in m["llm"]["distribution_etoiles"].items()}
    mat = m["llm"]["matrice"]
    neutres_neg = mat["négatif"]["neutre"]
    neutres_pos = mat["positif"]["neutre"]
    l, h = 900, 330
    base, haut = 270, 170
    vmax = max(dist.values())
    couleurs = {1: NEG, 2: NEG, 3: NEUTRE, 4: POS, 5: POS}
    c = []
    for i, k in enumerate(range(1, 6)):
        x = 60 + i * 92
        hh = dist[k] / vmax * haut
        c.append(f'<rect x="{x}" y="{base - hh:.0f}" width="64" height="{hh:.0f}" rx="6" fill="{couleurs[k]}"/>')
        c.append(f'<text x="{x + 32}" y="{base - hh - 8:.0f}" font-size="14" font-weight="700" fill="{TEXTE}" text-anchor="middle">{dist[k]}</text>')
        c.append(f'<text x="{x + 32}" y="{base + 22}" font-size="13" fill="{DOUX}" text-anchor="middle">{"★" * k}</text>')
    # encart : où vont les neutres
    ex, ey = 560, 110
    tot = neutres_neg + neutres_pos
    w = 290
    wn = w * neutres_neg / tot
    c.append(f'<text x="{ex}" y="{ey}" font-size="14" font-weight="700" fill="{TEXTE}">Les {tot} avis notés 3 ★ (neutre)</text>')
    c.append(f'<rect x="{ex}" y="{ey + 16}" width="{wn:.0f}" height="26" rx="5" fill="{NEG}"/>')
    c.append(f'<rect x="{ex + wn:.0f}" y="{ey + 16}" width="{w - wn:.0f}" height="26" rx="5" fill="{POS}"/>')
    c.append(f'<text x="{ex + 10}" y="{ey + 34}" font-size="13" font-weight="700" fill="#fff">{neutres_neg} négatifs</text>')
    c.append(f'<text x="{ex + w - 8}" y="{ey + 34}" font-size="13" font-weight="700" fill="#fff" text-anchor="end">{neutres_pos}</text>')
    for j, ligne in enumerate([
        "Les avis négatifs mais nuancés sont ceux",
        "que le modèle hésite à trancher.",
        "La note 1 ★ n'est presque jamais utilisée :",
        "la force des opinions négatives est écrasée.",
    ]):
        c.append(f'<text x="{ex}" y="{ey + 72 + j * 20 + (10 if j >= 2 else 0)}" font-size="13" fill="{DOUX}">{escape(ligne)}</text>')
    return carte(l, h, "Notes données par llama3.2:3b (300 avis)",
                 "Chaque avis est noté de 1 à 5 étoiles, puis converti en polarité.", "\n".join(c))


def themes(m: dict) -> str:
    pos = m["themes"]["positif"][:10]
    neg = m["themes"]["négatif"][:10]
    l, h = 900, 400
    cx, echelle = 450, 36
    c = [f'<line x1="{cx}" y1="88" x2="{cx}" y2="372" stroke="{BORD}" stroke-width="2"/>',
         f'<text x="{cx - 14}" y="96" font-size="12" font-weight="700" fill="{NEG}" text-anchor="end" letter-spacing="0.6">AVIS NÉGATIFS</text>',
         f'<text x="{cx + 14}" y="96" font-size="12" font-weight="700" fill="{POS}" letter-spacing="0.6">AVIS POSITIFS</text>']
    for i, ((mn, zn), (mp, zp)) in enumerate(zip(neg, pos)):
        y = 112 + i * 26
        wn, wp = abs(zn) * echelle, zp * echelle
        c.append(f'<rect x="{cx - wn - 4:.0f}" y="{y}" width="{wn:.0f}" height="18" rx="4" fill="{NEG}" fill-opacity="0.85"/>')
        c.append(f'<text x="{cx - wn - 12:.0f}" y="{y + 14}" font-size="13" fill="{TEXTE}" text-anchor="end">{escape(mn)} <tspan fill="{DOUX}">{fr(zn, 1)}</tspan></text>')
        c.append(f'<rect x="{cx + 4}" y="{y}" width="{wp:.0f}" height="18" rx="4" fill="{POS}" fill-opacity="0.85"/>')
        c.append(f'<text x="{cx + wp + 12:.0f}" y="{y + 14}" font-size="13" fill="{TEXTE}">{escape(mp)} <tspan fill="{DOUX}">{fr(zp, 1)}</tspan></text>')
    return carte(l, h, "Les mots qui distinguent avis positifs et négatifs",
                 "Log-odds ratio avec a priori de Dirichlet (Monroe et al., 2008), score z, 2 000 avis.", "\n".join(c))


def titres(m: dict) -> str:
    etapes = [
        (351, "Correspondance de texte simple", "chaque titre trouvé tel quel dans 2 000 avis", "#98a2b3"),
        (98, "Règle v1 : contexte large", "accepte jeu, acteurs, scène… (aussi des mots de films)", "#9e77ed"),
        (27, "Règle v2 : contexte théâtral", "guillemets, majuscules, pièce, comédien, représentation", LLM),
    ]
    l, h = 900, 336
    c = []
    for i, (n, titre, detail, couleur) in enumerate(etapes):
        y = 92 + i * 62
        w = max(60, n / 351 * 400)
        c.append(f'<rect x="28" y="{y}" width="{w:.0f}" height="44" rx="8" fill="{couleur}"/>')
        c.append(f'<text x="44" y="{y + 29}" font-size="20" font-weight="800" fill="#fff">{n}</text>')
        tx = 28 + w + 18
        c.append(f'<text x="{tx:.0f}" y="{y + 19}" font-size="14" font-weight="700" fill="{TEXTE}">{escape(titre)}</text>')
        c.append(f'<text x="{tx:.0f}" y="{y + 37}" font-size="12.5" fill="{DOUX}">{escape(detail)}</text>')
    t = m["titres"]
    c.append(f'<text x="28" y="292" font-size="12.5" fill="{DOUX}">Contrôle sans vérité terrain : Wikipédia qualifie {t["qualifies_par_wikipedia"]} titres d\'homonymes, l\'heuristique en juge {t["ambigus_selon_heuristique"]} ambigus, {t["accord_les_deux"]} en commun.</text>')
    c.append(f'<text x="28" y="312" font-size="12.5" fill="{DOUX}">Limite : les 27 restants désignent surtout des homonymes (film, personnage). L\'étape suivante est le liage d\'entités.</text>')
    return carte(l, h, "Titres ambigus : de 351 mentions à 27",
                 "Domino, César, Le Scénario : ces titres sont aussi des films, des personnages ou des mots courants.", "\n".join(c))


def main() -> None:
    m = json.loads((RACINE / "results" / "metrics.json").read_text(encoding="utf-8"))
    SORTIE.mkdir(parents=True, exist_ok=True)
    for nom, svg in {
        "banniere.svg": banniere(),
        "polarite.svg": polarite(m),
        "etoiles.svg": etoiles(m),
        "themes.svg": themes(m),
        "titres.svg": titres(m),
    }.items():
        (SORTIE / nom).write_text(svg, encoding="utf-8")
        print("écrit", SORTIE / nom)


if __name__ == "__main__":
    main()
