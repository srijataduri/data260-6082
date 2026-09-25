"""Shared retrieval pipeline for DATA 260 HW4."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from llama_index.core import Document, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CORPUS_DIRECTORY = PROJECT_ROOT / "reports" / "hw04" / "corpus"

EMBEDDING_MODEL_NAME = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
DEFAULT_TOP_K = 3


def load_corpus() -> list[Document]:
    """Load the committed Markdown corpus."""

    documents: list[Document] = []

    for source_path in sorted(CORPUS_DIRECTORY.glob("*.md")):
        text = source_path.read_text(encoding="utf-8").strip()

        if not text:
            continue

        documents.append(
            Document(
                text=text,
                metadata={
                    "source_file": source_path.name,
                },
            )
        )

    if len(documents) < 5:
        raise RuntimeError(
            "The HW4 corpus must contain at least five documents."
        )

    return documents


def build_index() -> tuple[
    VectorStoreIndex,
    list[Any],
    HuggingFaceEmbedding,
]:
    """Create 500-token chunks with a 50-token overlap."""

    documents = load_corpus()

    splitter = SentenceSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )

    nodes = splitter.get_nodes_from_documents(
        documents,
        show_progress=False,
    )

    embedding_model = HuggingFaceEmbedding(
        model_name=EMBEDDING_MODEL_NAME,
    )

    index = VectorStoreIndex(
        nodes,
        embed_model=embedding_model,
        show_progress=True,
    )

    return index, nodes, embedding_model


def retrieve(
    index: VectorStoreIndex,
    question: str,
    top_k: int = DEFAULT_TOP_K,
) -> dict[str, Any]:
    """Retrieve relevant chunks with their sources and scores."""

    if top_k not in {1, 3, 5}:
        raise ValueError("top_k must be 1, 3, or 5")

    retriever = index.as_retriever(
        similarity_top_k=top_k,
    )

    started = time.perf_counter()
    retrieved_nodes = retriever.retrieve(question)
    latency_ms = (
        time.perf_counter() - started
    ) * 1000

    retrieved_chunks: list[dict[str, Any]] = []

    for rank, item in enumerate(retrieved_nodes, start=1):
        text = item.node.get_content().strip()

        retrieved_chunks.append(
            {
                "rank": rank,
                "source_file": item.node.metadata.get(
                    "source_file",
                    "unknown",
                ),
                "score": round(float(item.score or 0.0), 6),
                "text": text,
                "character_count": len(text),
            }
        )

    return {
        "question": question,
        "top_k": top_k,
        "retrieval_latency_ms": round(latency_ms, 4),
        "retrieved": retrieved_chunks,
    }


def print_retrieval(result: dict[str, Any]) -> None:
    """Print every retrieved chunk, source, and score."""

    print(f"Question: {result['question']}")
    print(f"top_k: {result['top_k']}")
    print(
        "Retrieval latency: "
        f"{result['retrieval_latency_ms']:.4f} ms"
    )

    for chunk in result["retrieved"]:
        print()
        print(
            f"Rank {chunk['rank']} | "
            f"source={chunk['source_file']} | "
            f"score={chunk['score']:.6f} | "
            f"characters={chunk['character_count']}"
        )
        print(chunk["text"])


def main() -> None:
    """Build the index and demonstrate top-k retrieval."""

    index, nodes, embedding_model = build_index()

    print(f"Corpus documents: {len(load_corpus())}")
    print(f"Chunks created: {len(nodes)}")
    print(f"Chunk size: {CHUNK_SIZE}")
    print(f"Chunk overlap: {CHUNK_OVERLAP}")
    print(f"Embedding model: {EMBEDDING_MODEL_NAME}")
    print(
        "Embedding dimension:",
        len(
            embedding_model.get_query_embedding(
                "municipal transit incident"
            )
        ),
    )
    print()

    result = retrieve(
        index,
        (
            "When is a service delay classified as major, "
            "and when must passengers be notified?"
        ),
        top_k=DEFAULT_TOP_K,
    )

    print_retrieval(result)


if __name__ == "__main__":
    main()