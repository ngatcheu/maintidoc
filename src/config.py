"""Configuration unique d'une expérience, lue dans config.toml.

L'empreinte identifie une expérience : même configuration et même prompt = même empreinte.
Chaque résultat enregistre aussi le commit, pour savoir quel code l'a produit.
"""
import hashlib
import json
import os
import subprocess
import tomllib
from datetime import datetime, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CONFIG = tomllib.loads((RACINE / "config.toml").read_text(encoding="utf-8"))
PROMPT = (RACINE / CONFIG["generation"]["prompt"]).read_text(encoding="utf-8")


def _calculer_empreinte() -> str:
    """Hash court de la configuration et du texte du prompt."""
    contenu = json.dumps(CONFIG, sort_keys=True, ensure_ascii=False) + PROMPT
    return hashlib.sha256(contenu.encode("utf-8")).hexdigest()[:8]


EMPREINTE = _calculer_empreinte()


def commit_git() -> str:
    """Commit du code, suffixé de -dirty si des fichiers suivis sont modifiés.

    Dans le conteneur, git est absent : la valeur vient alors de la variable GIT_COMMIT.
    """
    try:
        return subprocess.run(
            ["git", "describe", "--always", "--dirty"],
            cwd=RACINE, capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return os.environ.get("GIT_COMMIT", "inconnu")


def identite() -> dict:
    """Ce qu'il faut enregistrer avec un résultat pour savoir d'où il vient."""
    return {
        "empreinte": EMPREINTE,
        "commit": commit_git(),
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config": CONFIG,
    }


def dossier_run() -> Path:
    """Dossier des résultats de l'expérience courante : eval/runs/<empreinte>/."""
    dossier = RACINE / "eval" / "runs" / EMPREINTE
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


if __name__ == "__main__":
    print(json.dumps(identite(), ensure_ascii=False, indent=2))
