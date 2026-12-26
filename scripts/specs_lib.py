"""Lecture des specs : architecture.yaml et exigences REQ-*.md (bibliothèque partagée)."""

from __future__ import annotations

import hashlib
import re
import sys as _sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

_sys.path.insert(0, str(Path(__file__).resolve().parent))
from delivery import charger as _charger_profil  # noqa: E402
from delivery import racine_app  # noqa: E402

# Racine de l'application traitée par l'usine (USINE_APP, sinon le dossier courant).
ROOT = racine_app()
REQ_ID = r"REQ-[A-Z0-9]+-\d{3}"
NORM_ID = r"NORM-\d{3}"
FICHIER_NORMES = "specs/referentiel/NORMES.md"
FICHIER_INVARIANTS = "specs/referentiel/INVARIANTS.md"
INV_ID = r"INV-\d{3}"
# Niveaux des specs (REQ-USINE-009) : rang croissant ; un élément ne cite pas un rang supérieur.
NIVEAUX = {"fondation": 0, "metier": 1, "interface": 2}
NIVEAU_DEFAUT = "metier"
# Zones dont chaque exigence validée doit citer au moins une norme (REQ-USINE-008) : déclarées
# dans la spec Delivery de l'application (« normes: true »).
try:
    ZONES_NORMEES = _charger_profil(ROOT).zones_normees
except FileNotFoundError:
    ZONES_NORMEES: set[str] = set()
STATUTS = {"brouillon", "validée", "retirée"}

_SECTION = re.compile(rf"^##\s+({REQ_ID})\b.*$", re.MULTILINE)
_STATUT = re.compile(r"^\s*-\s*\*\*Statut\*\*\s*:\s*(\S+)", re.MULTILINE)
_CRITERES = re.compile(r"^###\s+Critères d'acceptation\s*$", re.MULTILINE)
_NORM_SECTION = re.compile(rf"^##\s+({NORM_ID})\b.*$", re.MULTILINE)
_SOURCE = re.compile(r"^\s*-\s*\*\*Source\*\*\s*:\s*(.+)$", re.MULTILINE)
_HORS = re.compile(r"^\s*-\s*\*\*Hors périmètre\*\*\s*:\s*(.+)$", re.MULTILINE)
_NORMES = re.compile(r"^\s*-\s*\*\*Normes\*\*\s*:\s*(.+)$", re.MULTILINE)
_NIVEAU = re.compile(r"^\s*-\s*\*\*Niveau\*\*\s*:\s*(\S+)", re.MULTILINE)
_DONNEES = re.compile(r"^\|\s*Données\s*\|(.+)\|\s*$", re.MULTILINE)
_INV_SECTION = re.compile(rf"^##\s+({INV_ID})\b.*$", re.MULTILINE)
_HISTORIQUE = re.compile(r"^\s*-\s*\*\*Historique\*\*\s*:\s*$", re.MULTILINE)
_ENTREE = re.compile(r"^\s{2,}-\s+(\d{4}-\d{2}-\d{2})\s*:\s*(.+)$")
TEST_MARK = re.compile(rf"""@pytest\.mark\.req\(\s*["']({REQ_ID})["']\s*\)""")


@dataclass
class Exigence:
    id: str
    module: str
    fichier: str
    statut: str | None
    texte: str
    a_criteres: bool

    @property
    def normes(self) -> list[str]:
        """Normes du référentiel citées par la ligne « **Normes** » (REQ-USINE-008)."""
        ligne = _NORMES.search(self.texte)
        return re.findall(NORM_ID, ligne.group(1)) if ligne else []

    @property
    def niveau_declare(self) -> str | None:
        """REQ-USINE-009 : niveau déclaré par la ligne « **Niveau** », sinon None."""
        ligne = _NIVEAU.search(self.texte)
        return ligne.group(1) if ligne else None

    @property
    def references(self) -> list[str]:
        """Exigences citées dans le texte (hors elle-même)."""
        return sorted(set(re.findall(REQ_ID, self.texte)) - {self.id})

    @property
    def donnees(self) -> list[str]:
        """REQ-USINE-009 : exigences citées par la ligne « Données » (interface)."""
        ligne = _DONNEES.search(self.texte)
        return re.findall(REQ_ID, ligne.group(1)) if ligne else []

    @property
    def prefixe(self) -> str:
        return self.id.split("-")[1]

    @property
    def empreinte(self) -> str:
        normalise = "\n".join(line.rstrip() for line in self.texte.strip().splitlines())
        return hashlib.sha256(normalise.encode()).hexdigest()


@dataclass
class Norme:
    id: str
    statut: str | None
    source: str | None
    hors_perimetre: str | None
    texte: str = ""


def historique(texte: str) -> list[tuple[str, str]]:
    """REQ-USINE-010 : entrées (date, texte) de la ligne « **Historique** » d'un élément."""
    debut = _HISTORIQUE.search(texte)
    if not debut:
        return []
    entrees = []
    for ligne in texte[debut.end() :].splitlines()[1:]:
        trouve = _ENTREE.match(ligne)
        if not trouve:
            break
        entrees.append((trouve.group(1), trouve.group(2).strip()))
    return entrees


def sections(texte: str, motif: re.Pattern) -> dict[str, str]:
    """Découpe un fichier en sections « ## ID — titre » : {ID: texte de la section}."""
    trouves = list(motif.finditer(texte))
    resultat = {}
    for i, match in enumerate(trouves):
        fin = trouves[i + 1].start() if i + 1 < len(trouves) else len(texte)
        resultat[match.group(1)] = texte[match.start() : fin]
    return resultat


def invariants(texte: str) -> dict[str, str]:
    return sections(texte, _INV_SECTION)


@dataclass
class Specs:
    modules: dict[str, dict] = field(default_factory=dict)
    contrats: dict[str, dict] = field(default_factory=dict)
    exigences: list[Exigence] = field(default_factory=list)
    normes: list[Norme] = field(default_factory=list)

    invariants: dict[str, str] = field(default_factory=dict)

    def par_id(self) -> dict[str, Exigence]:
        return {e.id: e for e in self.exigences}

    def niveau_module(self, module_id: str) -> str:
        """REQ-USINE-009 : niveau du module (métier par défaut)."""
        return str((self.modules.get(module_id) or {}).get("niveau") or NIVEAU_DEFAUT)

    def niveau(self, exigence: Exigence) -> str:
        """REQ-USINE-009 : niveau déclaré par l'exigence, sinon celui de son module."""
        return exigence.niveau_declare or self.niveau_module(exigence.module)


def parse_exigences(texte: str, module: str, fichier: str) -> list[Exigence]:
    sections = list(_SECTION.finditer(texte))
    exigences = []
    for i, match in enumerate(sections):
        fin = sections[i + 1].start() if i + 1 < len(sections) else len(texte)
        bloc = texte[match.start() : fin]
        statut = _STATUT.search(bloc)
        criteres = _CRITERES.search(bloc)
        a_criteres = bool(criteres) and bool(bloc[criteres.end() :].strip())
        exigences.append(
            Exigence(
                id=match.group(1),
                module=module,
                fichier=fichier,
                statut=statut.group(1) if statut else None,
                texte=bloc,
                a_criteres=a_criteres,
            )
        )
    return exigences


def parse_normes(texte: str) -> list[Norme]:
    sections = list(_NORM_SECTION.finditer(texte))
    normes = []
    for i, match in enumerate(sections):
        fin = sections[i + 1].start() if i + 1 < len(sections) else len(texte)
        bloc = texte[match.start() : fin]
        statut, source, hors = _STATUT.search(bloc), _SOURCE.search(bloc), _HORS.search(bloc)
        normes.append(
            Norme(
                id=match.group(1),
                statut=statut.group(1) if statut else None,
                source=source.group(1).strip() if source else None,
                hors_perimetre=hors.group(1).strip() if hors else None,
                texte=bloc,
            )
        )
    return normes


def charger(fichiers: dict[str, str]) -> Specs:
    """Construit les specs à partir d'un dictionnaire {chemin relatif: contenu}."""
    archi = yaml.safe_load(fichiers.get("specs/architecture.yaml", "")) or {}
    specs = Specs(modules=archi.get("modules") or {}, contrats=archi.get("contrats") or {})
    for chemin, contenu in sorted(fichiers.items()):
        parties = chemin.split("/")
        if len(parties) == 3 and parties[0] == "specs" and re.match(r"REQ-.*\.md$", parties[2]):
            specs.exigences.extend(parse_exigences(contenu, parties[1], chemin))
    specs.normes = parse_normes(fichiers.get(FICHIER_NORMES, ""))
    specs.invariants = invariants(fichiers.get(FICHIER_INVARIANTS, ""))
    return specs


def fichiers_du_dossier(racine: Path = ROOT) -> dict[str, str]:
    dossier = racine / "specs"
    return {
        str(p.relative_to(racine)): p.read_text(encoding="utf-8")
        for p in dossier.rglob("*")
        if p.is_file() and p.suffix in {".md", ".yaml"}
    }


def charger_dossier(racine: Path = ROOT) -> Specs:
    return charger(fichiers_du_dossier(racine))


def marques_des_tests(racine: Path = ROOT) -> dict[str, list[str]]:
    trouve: dict[str, list[str]] = {}
    for chemin in sorted((racine / "tests").rglob("test_*.py")):
        for req in TEST_MARK.findall(chemin.read_text(encoding="utf-8")):
            trouve.setdefault(req, []).append(str(chemin.relative_to(racine)))
    return trouve
