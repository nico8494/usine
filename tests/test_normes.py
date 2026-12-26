import check_specs
import pytest
from specs_lib import charger

ARCHI = """
modules:
  tva: {nom: TVA, prefixe: TVA, statut: actif, sensible: calcul, code: [src/tva/]}
  socle: {nom: Socle, prefixe: SOCLE, statut: actif, sensible: false, code: [src/a.py]}
contrats: {}
"""


def norme(nid, statut="validée", source="PCG, art. 921-3", hors=None):
    lignes = [f"## {nid} — Titre", "", f"- **Statut** : {statut}"]
    if source:
        lignes.append(f"- **Source** : {source}")
    if hors:
        lignes.append(f"- **Hors périmètre** : {hors}")
    return "\n".join(lignes) + "\n\nRègle.\n\n"


def exigence(req, normes=None):
    ligne = f"- **Normes** : {normes}\n" if normes else ""
    return (
        f"## {req} — Titre\n\n- **Statut** : validée\n{ligne}\n### Règle\n\nx\n\n"
        "### Critères d'acceptation\n\n- 1 + 1 = 2\n"
    )


def erreurs(normes: str, tva: str, socle: str = ""):
    specs = charger(
        {
            "specs/architecture.yaml": ARCHI,
            "specs/referentiel/NORMES.md": normes,
            "specs/tva/REQ-TVA.md": tva,
            "specs/socle/REQ-SOCLE.md": socle,
        }
    )
    return check_specs.verifier_normes(specs)


@pytest.mark.req("REQ-USINE-008")
def test_norme_citee_par_une_exigence_fiscale_acceptee():
    assert erreurs(norme("NORM-001"), exigence("REQ-TVA-001", "NORM-001")) == []


@pytest.mark.req("REQ-USINE-008")
def test_norme_sans_source_ou_statut_invalide_bloquee():
    resultat = erreurs(
        norme("NORM-001", source=None) + norme("NORM-002", statut="brouillon"),
        exigence("REQ-TVA-001", "NORM-001, NORM-002"),
    )
    assert any("NORM-001 : source manquante" in e for e in resultat)
    assert any("NORM-002 : statut" in e for e in resultat)


@pytest.mark.req("REQ-USINE-008")
def test_norme_citee_inexistante_ou_retiree_bloquee():
    resultat = erreurs(
        norme("NORM-001") + norme("NORM-002", statut="retirée"),
        exigence("REQ-TVA-001", "NORM-001, NORM-002, NORM-009"),
    )
    assert any("norme NORM-009 inexistante" in e for e in resultat)
    assert any("norme NORM-002 au statut « retirée »" in e for e in resultat)


@pytest.mark.req("REQ-USINE-008")
def test_exigence_fiscale_sans_normes_bloquee_mais_pas_le_socle():
    resultat = erreurs(
        norme("NORM-001", hors="V2"), exigence("REQ-TVA-001"), exigence("REQ-SOCLE-001")
    )
    assert resultat == ["REQ-TVA-001 : zone sensible « calcul » sans ligne « Normes »"]


@pytest.mark.req("REQ-USINE-008")
def test_norme_non_couverte_bloquee_sauf_hors_perimetre():
    bloque = erreurs(norme("NORM-001") + norme("NORM-002"), exigence("REQ-TVA-001", "NORM-001"))
    assert bloque == ["NORM-002 : appliquée par aucune exigence validée et sans « Hors périmètre »"]
    accepte = erreurs(
        norme("NORM-001") + norme("NORM-002", hors="V2 : clôture annuelle"),
        exigence("REQ-TVA-001", "NORM-001"),
    )
    assert accepte == []
