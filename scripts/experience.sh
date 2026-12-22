#!/bin/sh
# Lance une expérience complète et la compare à la référence (eval/reference.toml).
#
# Usage : scripts/experience.sh            code commité obligatoire : résultat officiel
#         scripts/experience.sh --essai    accepte du code non commité : eval/runs/<empreinte>-essai/
#
# Code de sortie : celui de src/comparer.py (0 sans régression, 1 en cas de régression).
set -eu
cd "$(dirname "$0")/.."

ESSAI=0
[ "${1:-}" = "--essai" ] && ESSAI=1

# 1. Le code est-il commité ? Les résultats (eval/runs) ne comptent pas : ils changent à chaque run.
MODIFS=$(git status --porcelain --untracked-files=no -- . ':!eval/runs')
GIT_COMMIT=$(git rev-parse --short HEAD)
if [ -n "$MODIFS" ]; then
  if [ "$ESSAI" = 0 ]; then
    echo "Code non commité : le résultat ne serait pas reproductible."
    echo "$MODIFS"
    echo "Commite d'abord, ou relance avec --essai."
    exit 1
  fi
  GIT_COMMIT="$GIT_COMMIT-dirty"
fi
export GIT_COMMIT
echo "== Commit $GIT_COMMIT"

# 2. Les services : pgvector (lancé ici) et Ollama (installé dans WSL)
docker compose up -d --wait db >/dev/null 2>&1
if ! curl -sf http://localhost:11434/api/version >/dev/null; then
  echo "Ollama ne répond pas sur le port 11434 : sudo systemctl start ollama"
  exit 1
fi

lancer() { docker compose run --rm --no-deps app python "$@"; }

# 3. Le pipeline : chaque étape s'arrête en cas d'erreur (set -e)
echo "== Index";               lancer src/index.py
echo "== Recherche";           lancer src/search.py
echo "== Seuil hors sujet";    lancer src/seuil.py
echo "== Prompts pour Colab";  lancer src/export_prompts.py

# 4. La comparaison décide du code de sortie
echo "== Comparaison avec la référence"
lancer src/comparer.py
