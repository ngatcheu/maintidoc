"""Étape 2 : découper le texte, calculer les embeddings, stocker dans PGVector.

La table porte l'empreinte d'index : changer le PDF, le découpage ou le modèle
d'embeddings crée une nouvelle table, l'ancienne reste disponible.

Usage : python src/index.py           indexe seulement si la table est vide
        python src/index.py --force   recalcule tout
"""
import os
import sys

import psycopg2
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import BaseNode, Document
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.vector_stores.postgres import PGVectorStore

from config import CONFIG, PDF, TABLE
from extract import extraire_pages

TAILLE_MORCEAU = CONFIG["decoupage"]["taille_morceau"]
CHEVAUCHEMENT = CONFIG["decoupage"]["chevauchement"]

BASE = {
    "host": os.environ["DB_HOST"],
    "port": "5432",
    "database": "maintidoc",
    "user": "maintidoc",
    "password": os.environ["POSTGRES_PASSWORD"],
}

embed_model = OllamaEmbedding(
    model_name=CONFIG["embeddings"]["modele"], base_url=os.environ["OLLAMA_URL"]
)

vector_store = PGVectorStore.from_params(
    **BASE,
    table_name=TABLE,  # LlamaIndex crée la table data_<TABLE>
    embed_dim=CONFIG["embeddings"]["dimension"],
)


def morceaux_indexes() -> int:
    """Nombre de morceaux dans la table de l'index courant, 0 si elle n'existe pas."""
    connexion = psycopg2.connect(**BASE)
    try:
        with connexion.cursor() as curseur:
            curseur.execute("SELECT to_regclass(%s)", (f"public.data_{TABLE}",))
            if curseur.fetchone()[0] is None:
                return 0
            curseur.execute(f'SELECT count(*) FROM "data_{TABLE}"')
            return curseur.fetchone()[0]
    finally:
        connexion.close()


def verifier_index() -> None:
    """Arrête le programme si l'index de la configuration courante est vide."""
    if morceaux_indexes() == 0:
        sys.exit(f"L'index data_{TABLE} est vide : lance d'abord src/index.py")


def decouper(pages: list[Document]) -> list[BaseNode]:
    """Découpe chaque page en morceaux, qui héritent des métadonnées de la page."""
    splitter = SentenceSplitter(chunk_size=TAILLE_MORCEAU, chunk_overlap=CHEVAUCHEMENT)
    return splitter.get_nodes_from_documents(pages)


def indexer(morceaux: list[BaseNode]) -> None:
    """Calcule les embeddings et remplace le contenu de la table."""
    vector_store.clear()  # évite les doublons avec --force
    storage = StorageContext.from_defaults(vector_store=vector_store)
    VectorStoreIndex(
        morceaux, storage_context=storage, embed_model=embed_model, show_progress=True
    )


if __name__ == "__main__":
    deja = morceaux_indexes()
    if deja and "--force" not in sys.argv:
        print(f"Index data_{TABLE} déjà construit ({deja} morceaux) : rien à faire.")
        print("Ajoute --force pour tout recalculer.")
        sys.exit(0)

    pages = extraire_pages(PDF)
    morceaux = decouper(pages)
    print(f"{len(pages)} pages -> {len(morceaux)} morceaux, table data_{TABLE}")
    indexer(morceaux)
    print("Indexation terminée")
