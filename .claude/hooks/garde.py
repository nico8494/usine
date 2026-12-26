#!/usr/bin/env python3
"""Garde des actions de l'agent (REQ-USINE-005). Hook PreToolUse de Claude Code.

Lit l'appel d'outil en JSON sur l'entrée standard. Code de sortie 2 = action bloquée,
le motif est renvoyé à l'agent sur la sortie d'erreur.

Rôles (variable d'environnement USINE_ROLE) :
- « usine » : agents de GitHub Actions, règles strictes ; le harness leur est toujours interdit ;
- absent : session de console avec Nicolas présent ; le harness ne s'y écrit que sur une
  branche « delivery/… » (application) ou « harness/… » (usine), jamais sur main, après le
  « oui » explicite de Nicolas pour cette PR ;
- « expert » : expert métier (REQ-USINE-012), lecture seule ; il ne lit sur le web que les
  sources officielles ; son avis est publié par le workflow, pas par lui.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath

BRANCHES_CONSOLE = ("delivery/", "harness/")
HARNESS = (
    "CLAUDE.md",
    ".claude/",
    ".github/",
    "scripts/",
    ".usine/",
    "specs/delivery.yaml",
    "specs/profil-usine.yaml",
)
OUTILS_ECRITURE = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
OUTILS_LECTURE = {"Read"}
COMMANDES_EXPERT = (
    ("gh", "pr", "view"),
    ("gh", "pr", "diff"),
    ("git", "diff"),
    ("git", "log"),
    ("git", "show"),
)


def relatif(chemin: str, projet: str) -> str:
    chemin = chemin.replace("\\", "/")
    projet = projet.replace("\\", "/").rstrip("/")
    if projet and chemin.startswith(projet + "/"):
        chemin = chemin[len(projet) + 1 :]
    while chemin.startswith("./"):
        chemin = chemin[2:]
    return chemin


def est_env(chemin: str) -> bool:
    nom = PurePosixPath(chemin).name
    return nom == ".env" or (nom.startswith(".env.") and nom != ".env.example")


def dans_harness(chemin: str) -> bool:
    return any(chemin == h or chemin.startswith(h) for h in HARNESS)


def harness_autorise(role: str, branche: str | None) -> bool:
    """REQ-USINE-005 : seule la console écrit le harness, sur une branche « delivery/… » dans une
    application (PR SPEC-Delivery) ou « harness/… » dans l'usine (PR Harness)."""
    return role != "usine" and bool(branche) and branche.startswith(BRANCHES_CONSOLE)


def sources_expert(projet: str = "") -> tuple[str, ...]:
    """REQ-USINE-012 : seules sources web de l'expert métier, celles de sa spec Delivery."""
    from urllib.parse import urlparse

    for dossier in (
        Path(projet or ".") / ".usine" / "scripts",
        Path(__file__).parents[2] / "scripts",
    ):
        if dossier.is_dir():
            sys.path.insert(0, str(dossier))
    try:
        from delivery import charger

        sources = charger(Path(projet) if projet else None).expert.get("sources") or []
    except Exception:  # noqa: BLE001 — profil absent ou illisible : aucune source permise
        return ()
    return tuple(sorted({urlparse(s).netloc.lower().removeprefix("www.") for s in sources}))


def source_officielle(url: str, sources: tuple[str, ...] = ()) -> bool:
    """REQ-USINE-012 : l'URL est en HTTPS sur un site des sources du profil d'expert."""
    correspondance = re.match(r"https://([^/:?#]+)", url or "")
    if not correspondance:
        return False
    hote = correspondance.group(1).lower()
    return any(hote == s or hote.endswith("." + s) for s in sources)


def verifier_expert(outil: str, entree: dict, sources: tuple[str, ...] = ()) -> str | None:
    """REQ-USINE-012 : l'expert métier lit le dépôt et la PR et consulte les sources officielles."""
    if outil in OUTILS_ECRITURE:
        return "Rôle expert : lecture seule, aucune écriture de fichier."
    if outil == "WebFetch" and not source_officielle(entree.get("url", ""), sources):
        return "Rôle expert : seules les sources de sa spec Delivery sont permises."
    if outil == "WebSearch":
        return "Rôle expert : pas de recherche web libre ; aller sur une source officielle."
    if outil == "Bash":
        commande = entree.get("command", "")
        if re.search(r"[>`$]|\btee\b", commande):
            return "Rôle expert : aucune redirection ni substitution de commande."
        for mots in segments(commande):
            if not any(tuple(mots[: len(c)]) == c for c in COMMANDES_EXPERT) and mots[:2] != [
                "python",
                ".usine/scripts/check_specs.py",
            ]:
                return f"Rôle expert : commande non permise ({' '.join(mots[:3])})."
    return None


def verifier_fichier(outil: str, chemin: str, role: str, branche: str | None = None) -> str | None:
    if est_env(chemin):
        return "Accès interdit aux fichiers .env (secrets)."
    if outil in OUTILS_ECRITURE:
        if dans_harness(chemin) and not harness_autorise(role, branche):
            return (
                f"Écriture interdite sur le harness ({chemin}). Seule la console l'écrit, sur "
                "une branche « delivery/… » (ou « harness/… » dans l'usine), après le « oui » "
                "explicite de Nicolas."
            )
        if role == "usine" and chemin.startswith("specs/"):
            return "Rôle usine : les specs appartiennent à Nicolas, écriture interdite."
    return None


def segments(commande: str) -> list[list[str]]:
    morceaux = re.split(r"&&|\|\||;|\||\n", commande)
    resultat = []
    for morceau in morceaux:
        try:
            mots = shlex.split(morceau)
        except ValueError:
            mots = morceau.split()
        if mots:
            resultat.append(mots)
    return resultat


ECRITURE_SHELL = re.compile(
    r"(>>?|\btee\b|\bsed\s+(-[a-zA-Z]*i|--in-place)|\b(mv|cp|rm|truncate|chmod|ln|install)\b"
    r"|\bgit\s+(mv|rm|checkout|restore)\b|\b(python3?|perl|ruby|node)\b)"
)
HARNESS_SHELL = re.compile(
    r"(^|[\s'\"=/])(CLAUDE\.md|\.claude/|\.github/|scripts/|\.usine/|specs/delivery\.yaml|specs/profil-usine\.yaml)"
)
# Exécution d'un script du harness : arguments sans redirection ni chaînage ; « 2>&1 » et
# filtres en lecture seule (head, tail, grep) acceptés (REQ-USINE-005).
_ARGS = r"(\s+[^>|&;`$()]*)?"
EXECUTION_SCRIPT = re.compile(
    r"\s*python3?\s+(-I\s+)?(\.usine/)?scripts/[\w./-]+\.py" + _ARGS + r"(\s*2>&1)?"
    r"(\s*\|\s*(head|tail|grep)" + _ARGS + r")*\s*"
)


def ecrit_le_harness(commande: str) -> bool:
    """Heuristique : la commande cite un chemin du harness et contient une opération d'écriture.

    Exécuter un script du harness (« python scripts/check_specs.py ») reste autorisé, y
    compris avec « 2>&1 » et un filtre en lecture seule (« | tail -n 20 », « | grep … »).
    """
    for morceau in re.split(r"&&|\|\||;|\n", commande):
        if not HARNESS_SHELL.search(morceau) or not ECRITURE_SHELL.search(morceau):
            continue
        execution_seule = EXECUTION_SCRIPT.fullmatch(morceau)
        if not execution_seule:
            return True
    return False


def verifier_bash(commande: str, role: str, branche: str | None = None) -> str | None:
    if ecrit_le_harness(commande) and not harness_autorise(role, branche):
        return (
            "Modification du harness par le shell interdite hors d'une branche « delivery/… » "
            "ou « harness/… » de la console."
        )
    if (
        re.search(r"(^|[\s/'\"=<>])\.env(\.[A-Za-z0-9_-]+)?(\s|$|['\"])", commande)
        and ".env.example" not in commande
    ):
        return "Accès interdit aux fichiers .env (secrets)."
    for mots in segments(commande):
        if mots[:2] == ["git", "push"]:
            reste = mots[2:]
            if any(
                m in {"--force", "-f", "--force-with-lease"} or m.startswith("--force")
                for m in reste
            ):
                return "git push forcé interdit."
            if any(m == "main" or m.endswith(":main") or m == "HEAD:main" for m in reste):
                return "Push direct sur main interdit : passer par une PR."
        if role == "usine" and mots[:1] == ["gh"]:
            if mots[1:3] == ["pr", "review"]:
                return "Rôle usine : un agent n'approuve jamais une PR."
            if mots[1:3] == ["pr", "merge"] and ("--admin" in mots or "--auto" not in mots):
                return "Rôle usine : seul « gh pr merge --auto --squash » est autorisé."
            if mots[1:2] == ["api"] and re.search(
                r"/(merge|reviews|rulesets|labels)\b", " ".join(mots)
            ):
                return "Rôle usine : appel d'API de merge, revue, règles ou labels interdit."
            if "--remove-label" in mots:
                return "Rôle usine : retrait de label interdit."
    return None


def decider(
    evenement: dict,
    role: str,
    projet: str,
    branche: str | None = None,
    sources: tuple[str, ...] | None = None,
) -> str | None:
    outil = evenement.get("tool_name", "")
    entree = evenement.get("tool_input") or {}
    if role == "expert":
        motif = verifier_expert(
            outil, entree, sources_expert(projet) if sources is None else sources
        )
        if motif:
            return motif
    if outil == "Bash":
        return verifier_bash(entree.get("command", ""), role, branche)
    if outil in OUTILS_ECRITURE | OUTILS_LECTURE:
        chemin = entree.get("file_path") or entree.get("notebook_path") or ""
        return verifier_fichier(outil, relatif(chemin, projet), role, branche)
    return None


def branche_courante(projet: str) -> str | None:
    try:
        sortie = subprocess.run(  # noqa: S603
            ["git", "-C", projet or ".", "rev-parse", "--abbrev-ref", "HEAD"],  # noqa: S607
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return sortie.stdout.strip() or None


def main() -> int:
    try:
        evenement = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("Garde : entrée illisible, action bloquée par prudence.", file=sys.stderr)
        return 2
    role = os.environ.get("USINE_ROLE", "")
    projet = os.environ.get("CLAUDE_PROJECT_DIR") or evenement.get("cwd", "")
    motif = decider(evenement, role, projet, branche_courante(projet))
    if motif:
        print(f"Bloqué par la garde de l'usine : {motif}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
