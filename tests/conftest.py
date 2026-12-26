"""Les scripts de l'usine s'exécutent ici contre l'application d'essai `tests/exemple`."""

import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
os.environ["USINE_APP"] = str(RACINE / "tests" / "exemple")
for dossier in ("scripts", ".claude/hooks"):
    sys.path.insert(0, str(RACINE / dossier))
