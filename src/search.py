"""Étape 3 : chercher les morceaux proches d'une question et mesurer la qualité.

Une question :      python src/search.py "Le voyant de mémoire clignote en orange"
Évaluation totale : python src/search.py
"""
import json
import sys
from pathlib import Path

from llama_index.core import VectorStoreIndex
from llama_index.core.schema import NodeWithScore

from index import embed_model, vector_store

QUESTIONS = Path("eval/questions.json")
K = 5  # nombre de morceaux renvoyés

# Se connecte à la table existante, sans rien réindexer
index = VectorStoreIndex.from_vector_store(vector_store, embed_model=embed_model)
retriever = index.as_retriever(similarity_top_k=K)


def chercher(question: str) -> list[NodeWithScore]:
    """Renvoie les K morceaux les plus proches de la question, avec leur score."""
    return retriever.retrieve(question)


def afficher(resultats: list[NodeWithScore]) -> None:
    for r in resultats:
        extrait = " ".join(r.node.get_content().split())[:150]
        print(f"[page {r.node.metadata['page']}] score {r.score:.3f} : {extrait}...")


def evaluer() -> None:
    """Calcule le rappel à K : la part des pages attendues qui sont retrouvées."""
    rappels = []
    for q in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        resultats = chercher(q["question"])
        if not resultats:
            sys.exit("Aucun résultat : la table est vide, lance d'abord src/index.py")
        trouvees = [r.node.metadata["page"] for r in resultats]
        attendues = set(q["pages"])
        ligne = f"Q{q['id']:<2} attendu {q['pages']} trouvé {trouvees} meilleur score {resultats[0].score:.3f}"

        if attendues:
            rappel = len(attendues & set(trouvees)) / len(attendues)
            rappels.append(rappel)
            print(f"{ligne} rappel {rappel:.0%}")
        else:
            print(f"{ligne} (hors sujet, non compté)")

    print(f"\nRappel moyen à {K} : {sum(rappels) / len(rappels):.0%}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        afficher(chercher(" ".join(sys.argv[1:])))
    else:
        evaluer()
