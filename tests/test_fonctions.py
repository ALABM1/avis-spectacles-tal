from collections import Counter

import pytest

from avis.intensite import intensite_par_oeuvre, score_depuis_etoiles, score_depuis_proba
from avis.polarite import NaiveBayes, etoiles_vers_polarite, evaluer, force_opinion, lire_etoiles
from avis.texte import separer_qualificatif, tokens
from avis.titres import est_ambigu, mentionne


def test_etoiles_vers_polarite() -> None:
    assert [etoiles_vers_polarite(e) for e in range(1, 6)] == ["négatif", "négatif", "neutre", "positif", "positif"]
    with pytest.raises(ValueError):
        etoiles_vers_polarite(0)


def test_force_et_lecture() -> None:
    assert force_opinion(3) == 0 and force_opinion(1) == force_opinion(5) == 1
    assert lire_etoiles(" 4") == 4 and lire_etoiles("Note : 2/5") == 2 and lire_etoiles("aucune") is None


def test_tokens_elisions_et_mots_vides() -> None:
    assert tokens("L'Avare, c'est une pièce géniale !") == ["avare", "pièce", "géniale"]


def test_qualificatif_wikipedia() -> None:
    assert separer_qualificatif("Le Voyage (pièce de théâtre)") == ("Le Voyage", "pièce de théâtre")
    assert separer_qualificatif("Tartuffe") == ("Tartuffe", None)


def test_titre_ambigu_et_mentions() -> None:
    freq = Counter({"voyage": 50, "tartuffe": 1})
    assert est_ambigu("Le Voyage", freq) and est_ambigu("Tartuffe", freq)
    assert not est_ambigu("Le Misanthrope de Tartuffe", freq)
    assert not mentionne("Un long voyage en train, très fatigant.", "Le Voyage", ambigu=True)
    assert mentionne("J'ai vu « Le Voyage » hier soir.", "Le Voyage", ambigu=True)
    assert mentionne("la pièce le voyage était sobre", "Le Voyage", ambigu=True)
    assert not mentionne("les acteurs de le voyage sont bons", "Le Voyage", ambigu=True)
    assert mentionne("tartuffe m'a ennuyé", "Tartuffe", ambigu=False)


def test_naive_bayes_et_evaluation() -> None:
    nb = NaiveBayes().entrainer(["superbe génial", "nul ennuyeux", "génial bravo", "ennuyeux raté"],
                                ["positif", "négatif", "positif", "négatif"])
    assert nb.proba_positif("génial") > 0.5 > nb.proba_positif("raté")
    r = evaluer(["positif", "négatif", "positif"], ["positif", "neutre", "négatif"])
    assert r["exactitude"] == round(1 / 3, 3) and r["taux_neutre"] == round(1 / 3, 3)


def test_intensite() -> None:
    assert score_depuis_etoiles(5) == 1 and score_depuis_etoiles(3) == 0 and score_depuis_proba(0.25) == -0.5
    r = intensite_par_oeuvre([(o, score_depuis_etoiles(e)) for o, e in [("A", 5), ("A", 1), ("B", 3), ("B", 3), ("B", 3)]])
    assert r["A"]["force_moyenne"] == 1 and r["A"]["polarite_moyenne"] == 0
    assert r["B"]["intensite"] == 0 and list(r) == ["A", "B"]


def test_majuscule_de_debut_de_phrase_ignoree() -> None:
    assert not mentionne("Film raté. Le Scénario est indigent.", "Le Scénario", ambigu=True)
    assert mentionne("Je préfère Le Scénario à toutes ses autres pièces.", "Le Scénario", ambigu=True)
