"""Non-régression des building blocks : registre, ruptures de contrat, retest (REQ-USINE-018)."""

import json
import subprocess
from datetime import UTC, datetime

import pytest
from check_contrat import lignes_du_contrat, ruptures
from registre import Application, charger, consommateurs, verifier_declaration
from retester import retester

EXIGENCE = """## REQ-LIA-003 — Résultat

- **Statut** : validée
- **Contexte** : peut changer librement.

### Règle

| Élément | Valeur |
|---|---|
| Délai | « délai de <n> s dépassé » |

### Critères d'acceptation

- HTTP 503 : motif « Le service d'IA a répondu 503 ».
"""


@pytest.mark.req("REQ-USINE-018")
def test_registre_de_l_usine():
    applications = charger()
    depots = {a.depot: a.building_blocks for a in applications}
    assert depots["nico8494/nexio-compta"] == ()
    assert depots["nico8494/cave-a-vin"] == ("lecture_ia", "redressement_photo")
    assert [a.depot for a in consommateurs(applications)] == ["nico8494/cave-a-vin"]


@pytest.mark.req("REQ-USINE-018")
def test_declaration_d_un_building_block_inscrite_au_registre():
    registre = [Application("Cave à vin", "nico8494/cave-a-vin", ("lecture_ia",))]
    assert verifier_declaration("nico8494/cave-a-vin", ("lecture_ia",), registre) == []
    assert verifier_declaration("nico8494/nexio-compta", (), registre) == []
    (erreur,) = verifier_declaration("nico8494/autre", ("lecture_ia",), registre)
    assert "nico8494/autre absente de applications.yaml" in erreur
    (erreur,) = verifier_declaration("nico8494/cave-a-vin", ("acces",), registre)
    assert erreur.startswith("registre de l'usine : acces non inscrit(s) pour nico8494/cave-a-vin")


@pytest.mark.req("REQ-USINE-018")
def test_lignes_du_contrat_sans_contexte():
    lignes = lignes_du_contrat(EXIGENCE)
    assert "| Délai | « délai de <n> s dépassé » |" in lignes
    assert "- HTTP 503 : motif « Le service d'IA a répondu 503 »." in lignes
    assert not [x for x in lignes if "Contexte" in x or "Statut" in x]


@pytest.mark.req("REQ-USINE-018")
def test_ruptures_de_contrat():
    avant = {"REQ-LIA-003": ("validée", EXIGENCE), "REQ-LIA-009": ("brouillon", "x")}
    ajout = EXIGENCE + "- Contenu vide : motif « Réponse absente ».\n"
    contexte = EXIGENCE.replace("peut changer librement", "reformulé")
    assert ruptures(avant, {"REQ-LIA-003": ("validée", ajout)}) == []
    assert ruptures(avant, {"REQ-LIA-003": ("validée", contexte)}) == []
    assert ruptures(avant, {}) == ["REQ-LIA-003 : exigence validée supprimée"]
    assert ruptures(avant, {"REQ-LIA-003": ("brouillon", EXIGENCE)}) == [
        "REQ-LIA-003 : statut « validée » devenu « brouillon »"
    ]
    modifie = EXIGENCE.replace("répondu 503", "répondu une erreur 503")
    (rupture,) = ruptures(avant, {"REQ-LIA-003": ("validée", modifie)})
    assert rupture.startswith("REQ-LIA-003 : ligne modifiée ou retirée : « - HTTP 503")


def _gh(conclusions, lancements, refus=()):
    def gh(*args):
        depot = args[args.index("-R") + 1]
        if args[:2] == ("workflow", "run"):
            if depot in refus:
                raise subprocess.CalledProcessError(1, "gh")
            lancements.append((depot, args[-1]))
            return ""
        return json.dumps(
            [
                {
                    "createdAt": "2030-01-01T00:00:00Z",
                    "status": "completed",
                    "conclusion": conclusions[depot],
                }
            ]
        )

    return gh


@pytest.mark.req("REQ-USINE-018")
def test_retest_des_applications_utilisatrices():
    registre = [
        Application("Nexio Compta", "nico8494/nexio-compta", ()),
        Application("Cave à vin", "nico8494/cave-a-vin", ("lecture_ia",)),
    ]
    debut = lambda: datetime(2029, 12, 31, tzinfo=UTC)  # noqa: E731
    lancements = []
    vert = _gh({"nico8494/cave-a-vin": "success"}, lancements)
    assert retester(registre, "abc123", vert, lambda _: None, debut) == []
    assert lancements == [("nico8494/cave-a-vin", "building_blocks_ref=abc123")]
    rouge = _gh({"nico8494/cave-a-vin": "failure"}, [])
    assert retester(registre, "abc123", rouge, lambda _: None, debut) == ["Cave à vin : CI failure"]
    refuse = _gh({}, [], refus={"nico8494/cave-a-vin"})
    (echec,) = retester(registre, "abc123", refuse, lambda _: None, debut)
    assert echec.startswith("Cave à vin : lancement impossible")
    assert retester(registre[:1], "abc123", refuse, lambda _: None, debut) == []
