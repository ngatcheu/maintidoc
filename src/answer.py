"""Étape 4 : répondre à une question à partir des morceaux trouvés.

Usage : python src/answer.py "Le voyant de mémoire clignote en orange, que faire ?"
"""
import os
import sys
from collections.abc import Iterator

from llama_index.core.schema import NodeWithScore
from llama_index.llms.ollama import Ollama

from config import CONFIG, PROMPT
from search import chercher

GENERATION = CONFIG["generation"]

llm = Ollama(
    model=GENERATION["modele"],
    base_url=os.environ["OLLAMA_URL"],
    temperature=GENERATION["temperature"],
    context_window=GENERATION["contexte_max"],
    additional_kwargs={"num_predict": GENERATION["reponse_max"]},
    request_timeout=GENERATION["timeout_s"],
)


def construire_contexte(resultats: list[NodeWithScore]) -> str:
    """Assemble les morceaux en indiquant la page de chacun."""
    return "\n\n".join(
        f"[page {r.node.metadata['page']}]\n{r.node.get_content()}" for r in resultats
    )


def repondre(question: str) -> tuple[Iterator[str], list[int]]:
    """Renvoie la réponse du LLM, au fil de l'écriture, et les pages fournies."""
    resultats = chercher(question)
    if not resultats:
        sys.exit("Aucun résultat : la table est vide, lance d'abord src/index.py")
    prompt = PROMPT.format(contexte=construire_contexte(resultats), question=question)
    pages = sorted({r.node.metadata["page"] for r in resultats})
    return (partie.delta or "" for partie in llm.stream_complete(prompt)), pages


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Usage : python src/answer.py "ta question"')
    reponse, pages = repondre(" ".join(sys.argv[1:]))
    for texte in reponse:
        print(texte, end="", flush=True)
    print(f"\n\nPages consultées : {pages}")
