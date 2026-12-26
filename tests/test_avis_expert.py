import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import avis_expert  # noqa: E402

URL = "https://bofip.impots.gouv.fr/bofip/1-PGP"


@pytest.mark.req("REQ-USINE-012")
def test_avis_mis_en_forme_par_categorie():
    avis = {
        "synthese": "Une règle contredit le BOFiP.",
        "contraire_norme": [
            {
                "exigence": "REQ-TVA-001",
                "constat": "Exigibilité fausse",
                "source": URL,
                "correction": "À l'encaissement",
            }
        ],
        "cas_non_couvert": [],
        "question": [
            {
                "exigence": "REQ-TVA-002",
                "constat": "Option pour les débits ?",
                "source": "",
                "correction": "",
            },
            {"exigence": "REQ-TVA-003", "constat": "Prorata ?", "source": "", "correction": ""},
        ],
    }
    corps = avis_expert.mettre_en_forme(avis)
    assert (
        corps.splitlines()[0]
        == "## Expert métier : 1 contraire à la norme, 0 cas non couvert, 2 questions"
    )
    assert URL in corps
    assert "(non sourcé)" in corps
    assert "Avis consultatif" in corps


@pytest.mark.req("REQ-USINE-012")
@pytest.mark.parametrize("brut", [None, "", "pas du json", "[1, 2]"])
def test_avis_absent_ou_illisible(brut):
    corps = avis_expert.mettre_en_forme(avis_expert.lire_avis(brut))
    assert corps.startswith("## Expert métier : avis absent")


REFERENTIEL = """# Normes

## NORM-016 — Droit à déduction

- **Statut** : validée
- **Source** : CGI, art. 271.

Texte.

## NORM-099 — Norme en projet

- **Statut** : brouillon
- **Source** : à confirmer.
"""


def constat(source):
    return {"exigence": "REQ-TVA-902", "constat": "x", "source": source, "correction": ""}


@pytest.mark.req("REQ-USINE-012")
def test_sources_recevables_et_reclassement():
    normes = avis_expert.normes_validees(REFERENTIEL)
    assert normes == {"NORM-016"}
    avis = {
        "synthese": "",
        "contraire_norme": [
            constat("NORM-016"),
            constat(URL),
            constat("NORM-099"),
            constat("https://exemple.com/x"),
            constat(""),
        ],
        "cas_non_couvert": [],
        "question": [],
    }
    resultat = avis_expert.reclasser(avis, normes)
    assert [c["source"] for c in resultat["contraire_norme"]] == ["NORM-016", URL]
    assert len(resultat["question"]) == 3
