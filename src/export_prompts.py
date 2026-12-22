"""Étape 5 : préparer les prompts des questions de test, pour les exécuter sur un GPU.

La recherche se fait ici. Le notebook colab/evaluer_llm.ipynb ne fait que la génération,
avec les modèles et les réglages enregistrés dans le fichier produit.
"""
import json

from answer import construire_contexte
from config import PROMPT, RACINE, dossier_run, identite
from index import verifier_index
from search import QUESTIONS, chercher

if __name__ == "__main__":
    verifier_index()
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    for q in questions:
        resultats = chercher(q["question"])
        q["pages_fournies"] = [r.node.metadata["page"] for r in resultats]
        q["prompt"] = PROMPT.format(
            contexte=construire_contexte(resultats), question=q["question"]
        )
    sortie = dossier_run() / "prompts.json"
    export = {"run": identite(), "questions": questions}
    sortie.write_text(json.dumps(export, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(questions)} prompts écrits dans {sortie.relative_to(RACINE)}")
