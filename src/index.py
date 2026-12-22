"""Étape 2 : découper le texte, calculer les embeddings, stocker dans PGVector."""
import os

from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import BaseNode, Document
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.vector_stores.postgres import PGVectorStore

from config import CONFIG
from extract import PDF, extraire_pages

TAILLE_MORCEAU = CONFIG["decoupage"]["taille_morceau"]
CHEVAUCHEMENT = CONFIG["decoupage"]["chevauchement"]

embed_model = OllamaEmbedding(
    model_name=CONFIG["embeddings"]["modele"], base_url=os.environ["OLLAMA_URL"]
)

vector_store = PGVectorStore.from_params(
    host=os.environ["DB_HOST"],
    port="5432",
    database="maintidoc",
    user="maintidoc",
    password=os.environ["POSTGRES_PASSWORD"],
    table_name=CONFIG["embeddings"]["table"],
    embed_dim=CONFIG["embeddings"]["dimension"],
)


def decouper(pages: list[Document]) -> list[BaseNode]:
    """Découpe chaque page en morceaux, qui héritent des métadonnées de la page."""
    splitter = SentenceSplitter(chunk_size=TAILLE_MORCEAU, chunk_overlap=CHEVAUCHEMENT)
    return splitter.get_nodes_from_documents(pages)


def indexer(morceaux: list[BaseNode]) -> None:
    """Calcule les embeddings et remplace le contenu de la table."""
    vector_store.clear()  # évite les doublons quand on relance le script
    storage = StorageContext.from_defaults(vector_store=vector_store)
    VectorStoreIndex(
        morceaux, storage_context=storage, embed_model=embed_model, show_progress=True
    )


if __name__ == "__main__":
    pages = extraire_pages(PDF)
    morceaux = decouper(pages)
    print(f"{len(pages)} pages -> {len(morceaux)} morceaux")
    indexer(morceaux)
    print("Indexation terminée")