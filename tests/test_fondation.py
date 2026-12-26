import check_fondation
import pytest
from specs_lib import charger

ARCHI = """
modules:
  moteur: {nom: Moteur, prefixe: MOT, statut: actif, niveau: metier, code: [src/m/]}
contrats: {}
"""
HISTO = "- **Historique** :\n  - 2026-12-01 : création (source : décision de cadrage)\n"
LIGNE = "  - 2026-12-11 : précision (source : décision de Nicolas)\n"


def invariant(texte="Partie double.", ajout=""):
    return f"## INV-001 — Partie double\n\n- **Statut** : validée\n{HISTO}{ajout}\n{texte}\n"


def moteur(plan="62 comptes", niveau="fondation", autre="x"):
    ligne = f"- **Niveau** : {niveau}\n" if niveau else ""
    return (
        f"## REQ-MOT-001 — Plan\n\n- **Statut** : validée\n{ligne}{HISTO}\n### Règle\n\n{plan}\n\n"
        "### Critères d'acceptation\n\n- 1 + 1 = 2\n\n"
        f"## REQ-MOT-002 — Balance\n\n- **Statut** : validée\n\n### Règle\n\n{autre}\n\n"
        "### Critères d'acceptation\n\n- 1 + 1 = 2\n"
    )


NORMES = "## NORM-001 — Partie double\n\n- **Statut** : validée\n- **Source** : PCG\n\nRègle.\n"


def specs(inv=None, mot=None):
    return charger(
        {
            "specs/architecture.yaml": ARCHI,
            "specs/referentiel/NORMES.md": NORMES,
            "specs/referentiel/INVARIANTS.md": inv if inv is not None else invariant(),
            "specs/moteur/REQ-MOT.md": mot if mot is not None else moteur(),
        }
    )


LABEL = {"fondation:revision"}


@pytest.mark.req("REQ-USINE-010")
def test_aucune_modification_de_la_fondation():
    assert check_fondation.verifier(specs(), specs(mot=moteur(autre="y")), set()) == []
    espaces = invariant().replace("Partie double.", "Partie double.   ")
    assert check_fondation.verifier(specs(), specs(inv=espaces), set()) == []


@pytest.mark.req("REQ-USINE-010")
def test_modification_sans_label():
    apres = specs(inv=invariant("Partie double stricte.", LIGNE))
    assert check_fondation.verifier(specs(), apres, set()) == [
        "Fondation modifiée (INV-001) sans le label « fondation:revision »"
    ]


@pytest.mark.req("REQ-USINE-010")
def test_modification_sans_historique():
    apres = specs(mot=moteur(plan="63 comptes"))
    assert check_fondation.verifier(specs(), apres, LABEL) == [
        "REQ-MOT-001 : modifié sans nouvelle ligne d'historique datée"
    ]


@pytest.mark.req("REQ-USINE-010")
def test_historique_sans_source():
    apres = specs(inv=invariant("Partie double stricte.", "  - 2026-12-11 : précision\n"))
    assert check_fondation.verifier(specs(), apres, LABEL) == [
        "INV-001 : la nouvelle ligne d'historique ne cite pas sa source"
    ]


@pytest.mark.req("REQ-USINE-010")
def test_revision_conforme():
    apres = specs(inv=invariant("Partie double stricte.", LIGNE))
    assert check_fondation.verifier(specs(), apres, LABEL) == []


@pytest.mark.req("REQ-USINE-010")
def test_passage_au_niveau_fondation_et_retrait():
    avant = specs(mot=moteur(niveau=None))
    assert check_fondation.verifier(avant, specs(), set()) == [
        "Fondation modifiée (REQ-MOT-001) sans le label « fondation:revision »",
        "REQ-MOT-001 : modifié sans nouvelle ligne d'historique datée",
    ]
    assert check_fondation.verifier(specs(), avant, LABEL) == []
