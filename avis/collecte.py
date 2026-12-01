"""Collecte : titres de pièces (scraping de Wikipédia FR) et avis étiquetés (API Hugging Face).

Règles suivies : robots.txt vérifié avant chaque domaine, User-Agent qui dit qui collecte et pourquoi,
une requête par seconde au plus, cache local (une page n'est jamais téléchargée deux fois),
et aucune donnée personnelle conservée (ni pseudo, ni profil, ni date de publication).
"""

from __future__ import annotations

import hashlib
import json
import random
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

USER_AGENT = "avis-spectacles-tal/0.1 (projet etudiant de TAL, collecte lente et mise en cache)"
CACHE = Path("data/cache")
DELAI_S = 2.0
_robots: dict[str, urllib.robotparser.RobotFileParser] = {}
_dernier_appel = 0.0


def autorise(url: str) -> bool:
    """Lit (une fois par domaine) le robots.txt et dit si l'URL peut être collectée."""
    dom = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
    if dom not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        rep = requests.get(dom + "/robots.txt", headers={"User-Agent": USER_AGENT}, timeout=20)
        rp.parse(rep.text.splitlines())
        _robots[dom] = rp
    return _robots[dom].can_fetch(USER_AGENT, url)


def telecharger(url: str) -> str:
    """GET poli : robots.txt, délai entre deux requêtes, cache disque."""
    global _dernier_appel
    CACHE.mkdir(parents=True, exist_ok=True)
    fichier = CACHE / (hashlib.sha1(url.encode()).hexdigest() + ".txt")
    if fichier.exists():
        return fichier.read_text(encoding="utf-8")
    if not autorise(url):
        raise PermissionError(f"robots.txt interdit {url}")
    for essai in range(5):
        attente = DELAI_S - (time.monotonic() - _dernier_appel)
        if attente > 0:
            time.sleep(attente)
        rep = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
        _dernier_appel = time.monotonic()
        if rep.status_code != 429:
            break
        # Trop de requêtes : on attend ce que le serveur demande (ou 10 s, 20 s, 40 s...).
        time.sleep(float(rep.headers.get("Retry-After", 10 * 2**essai)))
    rep.raise_for_status()
    fichier.write_text(rep.text, encoding="utf-8")
    return rep.text


def titres_wikipedia(categorie_url: str, pages_max: int = 15) -> tuple[list[dict[str, str]], list[str]]:
    """Scrape une catégorie Wikipédia FR et ses sous-catégories (parcours en largeur, `pages_max` pages).

    Seules les URL autorisées par robots.txt sont suivies. La pagination de Wikipédia passe par
    /w/index.php, interdit aux robots : elle est ignorée et notée dans le journal renvoyé."""
    titres: dict[str, dict[str, str]] = {}
    journal: list[str] = []
    file, vues = [categorie_url], {categorie_url}
    while file and len(vues) - len(file) < pages_max:
        url = file.pop(0)
        soup = BeautifulSoup(telecharger(url), "html.parser")
        pages = soup.find(id="mw-pages")
        if pages is not None:
            for a in pages.select("div.mw-category li a[href]"):
                titres.setdefault(a["href"], {"titre_wikipedia": a.get_text(strip=True), "url": urljoin(url, a["href"])})
            suivant = pages.find("a", string=lambda s: s and "page suivante" in s)
            if suivant and not autorise(urljoin(url, suivant["href"])):
                journal.append(f"pagination non suivie (robots.txt) : {url}")
        sous = soup.find(id="mw-subcategories")
        for a in sous.select("div.mw-category li a[href]") if sous is not None else []:
            lien = urljoin(url, a["href"])
            if lien not in vues and autorise(lien):
                vues.add(lien)
                file.append(lien)
    return list(titres.values()), journal


def avis_allocine(split: str, n: int, graine: int) -> list[dict[str, object]]:
    """Échantillon aléatoire (graine fixe) d'avis étiquetés, via l'API datasets-server de Hugging Face."""
    base = "https://datasets-server.huggingface.co/rows?dataset=tblard/allocine&config=allocine"
    total = json.loads(telecharger(f"{base}&split={split}&offset=0&length=1"))["num_rows_total"]
    pages = random.Random(graine).sample(range(total // 100), k=(n + 99) // 100)
    lignes: list[dict[str, object]] = []
    for p in sorted(pages):
        rows = json.loads(telecharger(f"{base}&split={split}&offset={p * 100}&length=100"))["rows"]
        lignes += [{"id": f"{split}-{r['row_idx']}", "texte": r["row"]["review"],
                    "label": "positif" if r["row"]["label"] == 1 else "négatif"} for r in rows]
    return random.Random(graine).sample(lignes, k=min(n, len(lignes)))
