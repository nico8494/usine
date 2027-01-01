"""Spec Delivery d'une application (niveau « usine de l'application »).

L'usine est commune à toutes les applications ; tout ce qui varie d'une application à l'autre
est déclaré dans `specs/delivery.yaml` du dépôt de l'application : chemins du code,
préfixe et chemins de l'interface, zones sensibles, profil d'expert, pile, déploiement.

Racine de l'application : variable USINE_APP, sinon le dossier courant (le dépôt de
l'application, que les workflows réutilisables extraient à la racine de l'espace de travail).
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FICHIER_DELIVERY = "specs/delivery.yaml"
# Ancien nom (v1 avant le 27/12/2026), lu tant que l'application ne l'a pas renommé.
FICHIER_ANCIEN = "specs/profil-usine.yaml"
LABEL_REVISION = "delivery:revision"
# Le harness et la spec Delivery eux-mêmes sont toujours sensibles, quelle que soit l'application.
ZONES_FIXES: dict[str, list[str]] = {
    "harness": [".github/", "CLAUDE.md", ".claude/", "scripts/", "pyproject.toml"],
    "delivery": [FICHIER_DELIVERY, FICHIER_ANCIEN],
}
# REQ-USINE-019 : cibles de livraison ; section « livraison » absente = serveur.
CIBLES = ("serveur", "artefact")
BRANCHES_INTERDITES = ("main", "master", "HEAD")
_HISTO = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*:\s*(.+)$")


def racine_app() -> Path:
    return Path(os.environ.get("USINE_APP") or os.getcwd()).resolve()


@dataclass
class Zone:
    nom: str
    chemins: list[str]
    normes: bool = False

    @property
    def label(self) -> str:
        return f"sensible:{self.nom}"


@dataclass(frozen=True)
class Livraison:
    """REQ-USINE-019 : où l'application est livrée (serveur, ou page en artefact Claude)."""

    cible: str = "serveur"
    page: str = ""
    branche_donnees: str = ""
    format_donnees: int = 1
    capacites: dict = field(default_factory=dict)
    calculs: tuple[str, ...] = ()

    @property
    def artefact(self) -> bool:
        return self.cible == "artefact"


@dataclass
class Profil:
    application: str
    depot: str
    code: str
    prefixe_interface: str
    chemins_interface: tuple[str, ...]
    zones: dict[str, Zone] = field(default_factory=dict)
    expert: dict = field(default_factory=dict)
    # REQ-USINE-017 : building blocks de nico8494/building-blocks utilisés par l'application.
    building_blocks: tuple[str, ...] = ()
    version_building_blocks: str = ""
    # REQ-USINE-018 : dépôt dont d'autres dépendent (building blocks) : ruptures contrôlées.
    contrat_public: bool = False
    # REQ-USINE-019 : serveur par défaut.
    livraison: Livraison = field(default_factory=Livraison)
    historique: list[str] = field(default_factory=list)
    proprietaire: str = ""

    @property
    def zones_normees(self) -> set[str]:
        return {z.nom for z in self.zones.values() if z.normes}

    def toutes_les_zones(self) -> dict[str, list[str]]:
        """Label → chemins, zones de l'application et zones fixes de l'usine."""
        carte = {z.label: list(z.chemins) for z in self.zones.values()}
        for nom, chemins in ZONES_FIXES.items():
            carte[f"sensible:{nom}"] = list(chemins)
        return carte


def lire(texte: str) -> Profil:
    """Lit un profil ; lève ValueError avec la liste des erreurs s'il est invalide."""
    donnees = yaml.safe_load(texte) or {}
    erreurs = verifier(donnees)
    if erreurs:
        raise ValueError("; ".join(erreurs))
    interface = donnees.get("interface") or {}
    blocs = donnees.get("building_blocks") or {}
    return Profil(
        application=donnees["application"],
        depot=donnees["depot"],
        code=donnees["code"],
        # Sans écrans (dépôt des building blocks) : aucune exigence ni chemin d'interface.
        prefixe_interface=str(interface.get("prefixe") or ""),
        chemins_interface=tuple(interface.get("chemins") or ()),
        zones={
            nom: Zone(nom, list(z.get("chemins") or []), bool(z.get("normes", False)))
            for nom, z in (donnees.get("zones_sensibles") or {}).items()
        },
        expert=donnees.get("expert") or {"actif": False},
        historique=[str(h) for h in donnees.get("historique") or []],
        building_blocks=tuple(blocs.get("utilises") or ()),
        version_building_blocks=str(blocs.get("version") or ""),
        contrat_public=bool(donnees.get("contrat_public", False)),
        livraison=_lire_livraison(donnees.get("livraison")),
        # Valide les specs et approuve les PR sensibles ; par défaut, le titulaire du dépôt.
        proprietaire=str(donnees.get("proprietaire") or donnees["depot"].split("/")[0]),
    )


def _lire_livraison(section: dict | None) -> Livraison:
    """REQ-USINE-019 : section déjà vérifiée ; absente, l'application est livrée sur serveur."""
    if not section or section["cible"] != "artefact":
        return Livraison()
    return Livraison(
        cible="artefact",
        page=section["page"],
        branche_donnees=section["branche_donnees"],
        format_donnees=section.get("format_donnees", 1),
        capacites=dict(section["capacites"]),
        calculs=tuple(section.get("calculs") or ()),
    )


def _sous(chemin: str, dossiers: tuple[str, ...]) -> bool:
    return any(chemin.startswith(d.rstrip("/") + "/") for d in dossiers)


def verifier_livraison(donnees: dict) -> list[str]:
    """REQ-USINE-019 : cible connue ; pour un artefact, page, branche de données et capacités."""
    if "livraison" not in donnees:
        return []
    section = donnees["livraison"]
    cible = section.get("cible") if isinstance(section, dict) else None
    if cible not in CIBLES:
        return [f"delivery : livraison.cible « {cible} » inconnue (attendu serveur ou artefact)"]
    if cible == "serveur":
        return []
    erreurs = []
    code = (str(donnees.get("code") or ""),)
    ecrans = tuple((donnees.get("interface") or {}).get("chemins") or ())
    page = section.get("page")
    if not isinstance(page, str) or not page.endswith("/") or ".." in page:
        erreurs.append("delivery : livraison.page manquant (dossier de la page, fini par « / »)")
    elif not _sous(page, code) or not _sous(page, ecrans):
        erreurs.append(
            f"delivery : livraison.page « {page} » hors du code ou des chemins d'interface"
        )
    branche = section.get("branche_donnees")
    if not isinstance(branche, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", branche):
        erreurs.append("delivery : livraison.branche_donnees manquante ou invalide")
    elif branche in BRANCHES_INTERDITES:
        erreurs.append(f"delivery : livraison.branche_donnees ne peut pas être « {branche} »")
    capacites = section.get("capacites")
    if (
        not isinstance(capacites, dict)
        or not capacites
        or not all(re.fullmatch(r"[a-z]+", str(nom)) for nom in capacites)
        or not all(isinstance(reglages, dict) for reglages in capacites.values())
    ):
        erreurs.append("delivery : livraison.capacites manquantes ou invalides (nom: {réglages})")
    version = section.get("format_donnees", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        erreurs.append("delivery : livraison.format_donnees invalide (attendu 1, 2…)")
    calculs = section.get("calculs") or []
    if not isinstance(calculs, list) or not all(
        isinstance(c, str) and c.endswith((".js", ".mjs")) and ".." not in c for c in calculs
    ):
        erreurs.append("delivery : livraison.calculs invalide (liste de fichiers .js)")
        return erreurs
    for calcul in calculs:
        if _sous(calcul, ecrans):
            erreurs.append(
                f"delivery : calcul « {calcul} » dans les chemins d'interface (il est métier)"
            )
        elif not _sous(calcul, code):
            erreurs.append(f"delivery : calcul « {calcul} » hors du code")
    if len({Path(c).name for c in calculs}) != len(calculs):
        erreurs.append("delivery : deux fichiers de livraison.calculs portent le même nom")
    return erreurs


def verifier(donnees: dict) -> list[str]:
    """Garde-fous du profil : champs obligatoires, aucune zone vide, historique daté."""
    erreurs = []
    for cle in ("application", "depot", "code", "zones_sensibles", "historique"):
        if not donnees.get(cle):
            erreurs.append(f"delivery : « {cle} » manquant")
    interface = donnees.get("interface") or {}
    if interface and not re.fullmatch(r"REQ-[A-Z0-9]+", str(interface.get("prefixe", ""))):
        erreurs.append("delivery : préfixe d'interface invalide (attendu REQ-XXX)")
    if interface and not interface.get("chemins"):
        erreurs.append("delivery : aucun chemin d'interface")
    blocs = donnees.get("building_blocks")
    if blocs is not None:
        if not isinstance(blocs, dict) or not re.fullmatch(r"v\d+", str(blocs.get("version", ""))):
            erreurs.append("delivery : building_blocks sans version (attendu v1, v2…)")
        utilises = (blocs or {}).get("utilises") if isinstance(blocs, dict) else None
        if not utilises or not all(re.fullmatch(r"[a-z][a-z0-9_]*", str(u)) for u in utilises):
            erreurs.append("delivery : building_blocks.utilises vide ou nom invalide")
    for nom, zone in (donnees.get("zones_sensibles") or {}).items():
        if nom in ZONES_FIXES:
            erreurs.append(f"delivery : la zone « {nom} » est réservée à l'usine")
        if not (zone or {}).get("chemins"):
            erreurs.append(f"delivery : zone « {nom} » sans chemin")
        chemins_ihm = tuple(interface.get("chemins") or ())
        for chemin in (zone or {}).get("chemins") or []:
            if chemins_ihm and any(
                chemin.startswith(c) or c.startswith(chemin) for c in chemins_ihm
            ):
                erreurs.append(
                    f"delivery : « {chemin} » est à la fois sensible et d'interface (Sonnet)"
                )
    expert = donnees.get("expert") or {}
    if expert.get("actif") and not (expert.get("role") and expert.get("sources")):
        erreurs.append("delivery : expert actif sans rôle ni sources")
    for entree in donnees.get("historique") or []:
        if not _HISTO.match(str(entree)):
            erreurs.append(f"delivery : entrée d'historique non datée « {entree} »")
    return erreurs + verifier_livraison(donnees)


def charger(racine: Path | None = None) -> Profil:
    chemin = (racine or racine_app()) / FICHIER_DELIVERY
    if not chemin.is_file():
        chemin = chemin.parent / Path(FICHIER_ANCIEN).name
    if not chemin.is_file():
        raise FileNotFoundError(f"{FICHIER_DELIVERY} introuvable dans {chemin.parent.parent}")
    return lire(chemin.read_text(encoding="utf-8"))


def amorcage(sha: str, racine: Path | None = None) -> bool:
    """REQ-USINE-016 : vrai si la révision `sha` n'a pas encore de spec Delivery.

    C'est la base de la PR d'amorçage d'une application : la première PR SPEC-Delivery, qui
    pose d'un coup la spec Delivery, les premiers modules et le paquet vide.
    """
    import subprocess

    for fichier in (FICHIER_DELIVERY, FICHIER_ANCIEN):
        trouve = subprocess.run(
            ["git", "cat-file", "-e", f"{sha}:{fichier}"],
            cwd=racine or racine_app(),
            capture_output=True,
        )
        if trouve.returncode == 0:
            return False
    return True


DEPOT_BUILDING_BLOCKS = "nico8494/building-blocks"


def version_building_blocks(racine: Path | None = None) -> str:
    """REQ-USINE-017 : version des building blocks déclarée par l'application, ou chaîne vide."""
    try:
        return charger(racine).version_building_blocks if charger(racine).building_blocks else ""
    except (FileNotFoundError, ValueError, KeyError):
        return ""


if __name__ == "__main__":
    # Usage : delivery.py version-building-blocks (pour la CI, qui extrait le catalogue).
    if sys.argv[1:] == ["version-building-blocks"]:
        print(version_building_blocks())
