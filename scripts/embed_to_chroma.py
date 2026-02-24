import sqlite3
import argparse
import logging
from pathlib import Path
import chromadb
from chromadb.utils import embedding_functions

PROJECT_ROOT = Path(__file__).parent.parent

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "all-MiniLM-L6-v2"
CHUNK_SIZE = 1000


def get_paper_text(title: str, abstract: str) -> str:
    return f"Title: {title}\n\nAbstract: {abstract}"


def embed_papers(
    db_path: str, chroma_path: str, batch_size: int = 100, limit: int | None = None
) -> None:
    logger.info(f"Loading papers from {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    query = "SELECT id, title, abstract, authors, categories FROM papers"
    if limit:
        query += f" LIMIT {limit}"

    cursor.execute(query)

    logger.info(f"Initializing ChromaDB at {chroma_path}")
    client = chromadb.PersistentClient(path=chroma_path)

    embedding_func = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=EMBEDDING_MODEL
    )

    collection = client.get_or_create_collection(
        name="arxiv_papers",
        embedding_function=embedding_func,
    )

    batch_ids = []
    batch_documents = []
    batch_metadatas = []
    total = 0

    for row in cursor:
        paper_id, title, abstract, authors, categories = row

        if not title or not abstract:
            continue

        document = get_paper_text(title, abstract)

        batch_ids.append(paper_id)
        batch_documents.append(document)
        batch_metadatas.append(
            {
                "authors": authors or "",
                "categories": categories or "",
            }
        )

        if len(batch_ids) >= batch_size:
            collection.upsert(
                ids=batch_ids,
                documents=batch_documents,
                metadatas=batch_metadatas,
            )
            total += len(batch_ids)
            batch_ids = []
            batch_documents = []
            batch_metadatas = []

    if batch_ids:
        collection.upsert(
            ids=batch_ids,
            documents=batch_documents,
            metadatas=batch_metadatas,
        )
        total += len(batch_ids)

    conn.close()
    logger.info(f"Done. Total papers embedded: {total}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Embed arXiv papers into ChromaDB")
    parser.add_argument(
        "--db", default=str(PROJECT_ROOT / "arxiv.db"), help="Path to SQLite DB"
    )
    parser.add_argument(
        "--chroma", default=str(PROJECT_ROOT / "chroma_db"), help="Path to ChromaDB"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=100,
        help="Batch size for embedding (default: 100)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of papers to embed (default: all)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    embed_papers(args.db, args.chroma, args.batch_size, args.limit)
