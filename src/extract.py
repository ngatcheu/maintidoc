"""Étape 1 : lire le PDF page par page et contrôler la qualité du texte."""
from pathlib import Path

from llama_index.core.schema import Document
from llama_index.readers.file import PyMuPDFReader

PDF = Path("data/pdf/dell-poweredge-depannage-fr.pdf")
SEUIL_PAGE_VIDE = 100  # en dessous, la page contient surtout des images, ou rien


def extraire_pages(pdf: Path) -> list[Document]:
    """Renvoie un Document par page, avec des métadonnées utiles pour citer la source."""
    pages = PyMuPDFReader().load_data(file_path=pdf)
    for numero, page in enumerate(pages, start=1):
        page.metadata = {"fichier": pdf.name, "page": numero}
    return pages


def pages_presque_vides(pages: list[Document]) -> list[int]:
    """Renvoie les numéros des pages qui contiennent très peu de texte."""
    return [p.metadata["page"] for p in pages if len(p.text.strip()) < SEUIL_PAGE_VIDE]


if __name__ == "__main__":
    pages = extraire_pages(PDF)
    print(f"Pages extraites : {len(pages)}")
    print(f"Pages presque vides : {pages_presque_vides(pages)}")

    page_18 = pages[17]  # une liste Python commence à 0
    print(f"\nMétadonnées : {page_18.metadata}\n")
    print(page_18.text)
