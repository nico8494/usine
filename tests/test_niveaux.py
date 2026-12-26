import check_specs
import pytest
from specs_lib import charger

ARCHI = """
modules:
  moteur: {nom: Moteur, prefixe: MOT, statut: actif, niveau: metier, code: [src/m/]}
  interface: {nom: Écrans, prefixe: IHM, statut: actif, niveau: interface, code: [src/i/]}
contrats: {}
"""


def exigence(req, corps="x", niveau=None, donnees=None):
    lignes = [f"## {req} — Titre", "", "- **Statut** : validée"]
    if niveau:
        lignes.append(f"- **Niveau** : {niveau}")
    lignes += ["", "### Règle", "", "| Élément | Valeur |", "|---|---|", f"| Écran | {corps} |"]
    if donnees:
        lignes.append(f"| Données | {donnees} |")
    return "\n".join(lignes) + "\n\n### Critères d'acceptation\n\n- 1 + 1 = 2\n\n"


def erreurs(moteur, ihm, archi=ARCHI, normes="", invariants=""):
    specs = charger(
        {
            "specs/architecture.yaml": archi,
            "specs/moteur/REQ-MOT.md": moteur,
            "specs/interface/REQ-IHM.md": ihm,
            "specs/referentiel/NORMES.md": normes,
            "specs/referentiel/INVARIANTS.md": invariants,
        }
    )
    return check_specs.verifier_niveaux(specs)


MOTEUR = exigence("REQ-MOT-001", niveau="fondation") + exigence("REQ-MOT-002")
IHM = exigence("REQ-IHM-001", donnees="REQ-MOT-002")


@pytest.mark.req("REQ-USINE-009")
def test_cas_accepte():
    assert erreurs(MOTEUR, IHM) == []


@pytest.mark.req("REQ-USINE-009")
def test_niveau_inconnu():
    archi = ARCHI.replace("niveau: metier", "niveau: back")
    assert any("inconnu" in e for e in erreurs(MOTEUR, IHM, archi=archi))
    moteur = exigence("REQ-MOT-001", niveau="socle") + exigence("REQ-MOT-002")
    assert any("REQ-MOT-001" in e and "inconnu" in e for e in erreurs(moteur, IHM))


@pytest.mark.req("REQ-USINE-009")
def test_fondation_ne_cite_pas_le_metier():
    moteur = exigence("REQ-MOT-001", corps="voir REQ-MOT-002", niveau="fondation") + exigence(
        "REQ-MOT-002"
    )
    assert erreurs(moteur, IHM) == [
        "REQ-MOT-001 (niveau fondation) cite REQ-MOT-002 (niveau metier)"
    ]
    normes = "## NORM-001 — Partie double\n\n- **Statut** : validée\n\nVoir REQ-MOT-002.\n"
    assert erreurs(MOTEUR, IHM, normes=normes) == [
        "NORM-001 (fondation) cite REQ-MOT-002 (niveau metier)"
    ]
    invariants = "## INV-001 — Partie double\n\n- **Statut** : validée\n\nVoir REQ-IHM-001.\n"
    assert erreurs(MOTEUR, IHM, invariants=invariants) == [
        "INV-001 (fondation) cite REQ-IHM-001 (niveau interface)"
    ]


@pytest.mark.req("REQ-USINE-009")
def test_metier_ne_cite_pas_l_interface():
    moteur = exigence("REQ-MOT-001", niveau="fondation") + exigence(
        "REQ-MOT-002", corps="affiché par REQ-IHM-001"
    )
    assert erreurs(moteur, IHM) == [
        "REQ-MOT-002 (niveau metier) cite REQ-IHM-001 (niveau interface)"
    ]


@pytest.mark.req("REQ-USINE-009")
def test_interface_sans_donnees_metier():
    attendu = ["REQ-IHM-001 : interface sans ligne « Données » citant une exigence métier"]
    assert erreurs(MOTEUR, exigence("REQ-IHM-001")) == attendu
    ihm = exigence("REQ-IHM-001", donnees="REQ-IHM-002") + exigence(
        "REQ-IHM-002", donnees="REQ-MOT-002"
    )
    assert erreurs(MOTEUR, ihm) == attendu


@pytest.mark.req("REQ-USINE-009")
def test_invariant_sans_statut():
    invariants = "## INV-001 — Partie double\n\nPartie double.\n"
    assert erreurs(MOTEUR, IHM, invariants=invariants) == ["INV-001 : statut manquant ou invalide"]
