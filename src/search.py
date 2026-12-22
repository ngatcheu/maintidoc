"""Étape 3 : chercher les morceaux proches d'une question et mesurer la qualité.

Une question :      python src/search.py "Le voyant de mémoire clignote en orange"
Évaluation totale : python src/search.py
"""
import json
import sys

from llama_index.core import VectorStoreIndex
from llama_index.core.schema import NodeWithScore

from config import CONFIG, RACINE, dossier_run, identite
from index import embed_model, vector_store, verifier_index

QUESTIONS = RACINE / CONFIG["evaluation"]["questions"]
K = CONFIG["recherche"]["k"]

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
    """Calcule le rappel à K : la part des pages attendues qui sont retrouvées.

    Le détail est enregistré dans eval/runs/<empreinte>/recherche.json.
    """
    rappels = []
    details = []
    for q in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        resultats = chercher(q["question"])
        if not resultats:
            sys.exit("Aucun résultat : la table est vide, lance d'abord src/index.py")
        trouvees = [r.node.metadata["page"] for r in resultats]
        attendues = set(q["pages"])
        ligne = f"Q{q['id']:<2} attendu {q['pages']} trouvé {trouvees} meilleur score {resultats[0].score:.3f}"

        rappel = None
        if attendues:
            rappel = len(attendues & set(trouvees)) / len(attendues)
            rappels.append(rappel)
            print(f"{ligne} rappel {rappel:.0%}")
        else:
            print(f"{ligne} (hors sujet, non compté)")
        details.append({
            "id": q["id"],
            "pages_attendues": q["pages"],
            "pages_trouvees": trouvees,
            "meilleur_score": round(resultats[0].score, 3),
            "rappel": rappel,
        })

    rappel_moyen = sum(rappels) / len(rappels)
    print(f"\nRappel moyen à {K} : {rappel_moyen:.0%}")

    sortie = dossier_run() / "recherche.json"
    rapport = {"run": identite(), "rappel_moyen": round(rappel_moyen, 3), "questions": details}
    sortie.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Rapport écrit dans {sortie.relative_to(RACINE)}")


if __name__ == "__main__":
    verifier_index()
    if len(sys.argv) > 1:
        afficher(chercher(" ".join(sys.argv[1:])))
    else:
        evaluer()
