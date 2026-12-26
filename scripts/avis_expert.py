"""REQ-USINE-012 : met en forme l'avis structuré de l'expert métier et le publie sur la PR.

Lit l'avis JSON dans la variable AVIS ; publie un commentaire (gh pr comment) ; ne fait jamais
échouer le workflow à cause du contenu de l'avis (avis consultatif). Un avis absent ou illisible
est signalé dans le commentaire.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delivery import charger as _charger_profil  # noqa: E402
from delivery import racine_app  # noqa: E402

RACINE = racine_app()
NORMES = RACINE / "specs" / "referentiel" / "NORMES.md"


def _sites_du_profil() -> tuple[str, ...]:
    """REQ-USINE-012 : sites des sources déclarées dans le profil d'expert de l'application."""
    from urllib.parse import urlparse

    try:
        sources = _charger_profil(RACINE).expert.get("sources") or []
    except (FileNotFoundError, ValueError):
        return ()
    return tuple(sorted({urlparse(s).netloc.lower().removeprefix("www.") for s in sources}))


SITES_OFFICIELS = _sites_du_profil()

CATEGORIES = (
    ("contraire_norme", "Contraire à la norme"),
    ("cas_non_couvert", "Cas non couvert"),
    ("question", "Questions"),
)


def normes_validees(texte: str) -> set[str]:
    """REQ-USINE-012 : identifiants des normes au statut « validée » du référentiel."""
    validees = set()
    for bloc in re.split(r"(?m)^## ", texte)[1:]:
        identifiant = bloc.split(" ", 1)[0].strip()
        if re.fullmatch(r"NORM-\d{3}", identifiant) and re.search(
            r"\*\*Statut\*\* : validée", bloc
        ):
            validees.add(identifiant)
    return validees


def source_recevable(source: str, normes: set[str]) -> bool:
    """REQ-USINE-012 : URL HTTPS d'un site officiel, ou norme validée du référentiel."""
    source = (source or "").strip()
    if source in normes:
        return True
    hote = re.match(r"https://([^/:?#\s]+)", source)
    if not hote:
        return False
    nom = hote.group(1).lower()
    return any(nom == s or nom.endswith("." + s) for s in SITES_OFFICIELS)


def reclasser(avis: dict, normes: set[str]) -> dict:
    """REQ-USINE-012 : un « contraire à la norme » sans source recevable devient une question."""
    gardes, reclasses = [], []
    for constat in avis.get("contraire_norme") or []:
        (gardes if source_recevable(str(constat.get("source", "")), normes) else reclasses).append(
            constat
        )
    return {
        **avis,
        "contraire_norme": gardes,
        "question": reclasses + list(avis.get("question") or []),
    }


def mettre_en_forme(avis: dict | None) -> str:
    """REQ-USINE-012 : commentaire Markdown de l'avis, constats classés par catégorie."""
    if not isinstance(avis, dict):
        return "## Expert métier : avis absent\n\nL'agent n'a pas rendu d'avis exploitable."
    nombres = {c: len(avis.get(c) or []) for c, _ in CATEGORIES}
    lignes = [
        "## Expert métier : "
        + ", ".join(f"{nombres[c]} {titre.lower()}" for c, titre in CATEGORIES),
        "",
        str(avis.get("synthese", "")).strip(),
    ]
    for cle, titre in CATEGORIES:
        constats = avis.get(cle) or []
        if not constats:
            continue
        lignes += ["", f"### {titre}"]
        for c in constats:
            source = str(c.get("source", "")).strip()
            lignes.append(
                f"- **{c.get('exigence', '?')}** : {c.get('constat', '').strip()}"
                + (f" (source : {source})" if source else " (non sourcé)")
            )
            correction = str(c.get("correction", "")).strip()
            if correction:
                lignes.append(f"  - Proposition : {correction}")
    lignes += ["", "_Avis consultatif (REQ-USINE-012) : Nicolas tranche._"]
    return "\n".join(lignes)


def lire_avis(brut: str | None) -> dict | None:
    try:
        avis = json.loads(brut or "")
    except json.JSONDecodeError:
        return None
    return avis if isinstance(avis, dict) else None


def main() -> int:
    pr = sys.argv[1]
    avis = lire_avis(os.environ.get("AVIS"))
    if avis is not None:
        avis = reclasser(avis, normes_validees(NORMES.read_text(encoding="utf-8")))
    corps = mettre_en_forme(avis)
    print(corps)
    subprocess.run(["gh", "pr", "comment", pr, "--body", corps], check=True)  # noqa: S603,S607
    return 0


if __name__ == "__main__":
    sys.exit(main())
