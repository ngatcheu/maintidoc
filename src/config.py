"""Configuration unique d'une expérience, lue dans config.toml.

Deux empreintes :
- l'empreinte d'index identifie le contenu de la base vectorielle : même PDF, même
  découpage et même modèle d'embeddings = même index, donc pas besoin de réindexer ;
- l'empreinte d'expérience identifie un résultat : même PDF, même configuration et
  même prompt = même expérience.
Chaque résultat enregistre aussi le commit, pour savoir quel code l'a produit.
"""
import hashlib
import json
import logging
import os
import subprocess
import tomllib
from datetime import datetime, timezone
from pathlib import Path

# Une ligne par appel HTTP à Ollama noie les résultats : seuls les problèmes restent affichés
logging.getLogger("httpx").setLevel(logging.WARNING)

RACINE = Path(__file__).resolve().parent.parent
CONFIG = tomllib.loads((RACINE / "config.toml").read_text(encoding="utf-8"))
PROMPT = (RACINE / CONFIG["generation"]["prompt"]).read_text(encoding="utf-8")
PDF = RACINE / CONFIG["donnees"]["pdf"]


def _hash_court(*parties: object) -> str:
    """Hash de 8 caractères ; les dictionnaires sont triés pour un résultat stable."""
    contenu = "".join(
        p if isinstance(p, str) else json.dumps(p, sort_keys=True, ensure_ascii=False)
        for p in parties
    )
    return hashlib.sha256(contenu.encode("utf-8")).hexdigest()[:8]


# Le PDF est ignoré par git : son hash est la seule trace de la version utilisée
PDF_SHA256 = hashlib.sha256(PDF.read_bytes()).hexdigest()

# Le chemin du PDF n'entre pas dans l'empreinte d'index : seul son contenu compte
EMPREINTE_INDEX = _hash_court(PDF_SHA256, CONFIG["decoupage"], CONFIG["embeddings"])
TABLE = f"{CONFIG['embeddings']['table']}_{EMPREINTE_INDEX}"

EMPREINTE = _hash_court(PDF_SHA256, CONFIG, PROMPT)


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
        "empreinte_index": EMPREINTE_INDEX,
        "table": TABLE,
        "pdf_sha256": PDF_SHA256,
        "commit": commit_git(),
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "config": CONFIG,
    }


def est_essai() -> bool:
    """Vrai si le code n'était pas commité : le résultat ne sera pas reproductible."""
    commit = commit_git()
    return commit == "inconnu" or commit.endswith("-dirty")


def dossier_run() -> Path:
    """Dossier des résultats de l'expérience courante : eval/runs/<empreinte>/.

    Un résultat obtenu avec du code non commité va dans eval/runs/<empreinte>-essai/ :
    il ne peut pas écraser un résultat officiel, et git l'ignore.
    """
    dossier = RACINE / "eval" / "runs" / (EMPREINTE + ("-essai" if est_essai() else ""))
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


if __name__ == "__main__":
    print(json.dumps(identite(), ensure_ascii=False, indent=2))
