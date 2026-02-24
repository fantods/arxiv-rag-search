import os
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel
import chromadb
from chromadb.utils import embedding_functions
import httpx

app = FastAPI()

PROJECT_ROOT = Path(__file__).parent.parent
CHROMA_PATH = os.getenv("CHROMA_PATH", str(PROJECT_ROOT / "chroma_db"))
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

embedding_func = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = chroma_client.get_or_create_collection(
    name="arxiv_papers",
    embedding_function=embedding_func,
)


class SearchQuery(BaseModel):
    query: str
    limit: int = 5


class SearchResult(BaseModel):
    id: str
    title: str
    abstract: str
    authors: str
    categories: str
    distance: float
    url: str


class RAGResponse(BaseModel):
    query: str
    answer: str
    sources: list[SearchResult]


@app.get("/")
def read_root():
    return {"status": "ok", "chroma_path": CHROMA_PATH, "count": collection.count()}


@app.get("/debug/sample")
def get_sample():
    results = collection.peek(limit=3)
    return {
        "count": collection.count(),
        "sample_ids": results.get("ids", []),
        "sample_documents": results.get("documents", []),
    }


@app.post("/search")
def search(search_query: SearchQuery) -> RAGResponse:
    results = collection.query(
        query_texts=[search_query.query],
        n_results=search_query.limit,
    )

    if not results["ids"] or not results["ids"][0]:
        return RAGResponse(
            query=search_query.query,
            answer="No relevant papers found in the database.",
            sources=[],
        )

    sources = []
    for i, doc_id in enumerate(results["ids"][0]):
        document = results["documents"][0][i]
        metadata = results["metadatas"][0][i]

        if "\n\nAbstract: " in document:
            parts = document.split("\n\nAbstract: ", 1)
            title = parts[0].replace("Title: ", "")
            abstract = parts[1] if len(parts) > 1 else ""
        else:
            title = doc_id
            abstract = document

        sources.append(
            SearchResult(
                id=doc_id,
                title=title,
                abstract=abstract,
                authors=metadata.get("authors", ""),
                categories=metadata.get("categories", ""),
                distance=results["distances"][0][i]
                if results.get("distances")
                else 0.0,
                url=f"https://arxiv.org/abs/{doc_id}",
            )
        )

    context = "\n\n".join(
        [f"Paper ID: {s.id}\nTitle: {s.title}\nAbstract: {s.abstract}" for s in sources]
    )

    prompt = f"""You are a helpful research assistant. Answer the user's question based on the following academic papers.

Papers:
{context}

Question: {search_query.query}

Provide a concise answer based on the papers above. Cite relevant papers by their ID when appropriate."""

    answer = call_ollama(prompt)

    return RAGResponse(
        query=search_query.query,
        answer=answer,
        sources=sources,
    )


def call_ollama(prompt: str) -> str:
    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                f"{OLLAMA_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                },
            )
            response.raise_for_status()
            return response.json().get("response", "No response generated")
    except Exception as e:
        return f"Error calling Ollama: {str(e)}"
