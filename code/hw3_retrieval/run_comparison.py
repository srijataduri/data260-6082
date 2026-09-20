"""Compare three LlamaIndex retrieval strategies for DATA 260 HW3."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from llama_index.core import (
    Document,
    StorageContext,
    VectorStoreIndex,
)
from llama_index.core.node_parser import (
    SemanticSplitterNodeParser,
    SentenceWindowNodeParser,
    TokenTextSplitter,
)
from llama_index.core.vector_stores import SimpleVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from pypdf import PdfReader


ROOT_DIR = Path(__file__).resolve().parents[2]
HW3_DIR = ROOT_DIR / "reports" / "hw03"
CORPUS_DIR = HW3_DIR / "corpus"
QUESTIONS_PATH = HW3_DIR / "questions.yaml"
OUTPUT_PATH = HW3_DIR / "raw" / "retrieval_comparison.json"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 3


def load_documents() -> list[Document]:
    """Load each nonempty PDF page as a LlamaIndex document."""

    documents: list[Document] = []

    for pdf_path in sorted(CORPUS_DIR.glob("*.pdf")):
        reader = PdfReader(pdf_path)

        for page_number, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""

            if not text.strip():
                continue

            documents.append(
                Document(
                    text=text,
                    metadata={
                        "source_file": pdf_path.name,
                        "page_number": page_number,
                    },
                )
            )

    return documents


def load_questions() -> list[dict[str, Any]]:
    """Load the committed evaluation questions."""

    data = yaml.safe_load(QUESTIONS_PATH.read_text(encoding="utf-8"))
    return data["questions"]


def cosine_similarity(
    first: np.ndarray,
    second: np.ndarray,
) -> float:
    """Calculate cosine similarity between two vectors."""

    denominator = np.linalg.norm(first) * np.linalg.norm(second)

    if denominator == 0:
        return 0.0

    return float(np.dot(first, second) / denominator)


def build_strategies(
    embedding_model: HuggingFaceEmbedding,
) -> dict[str, Any]:
    """Create the three professor-required LlamaIndex parsers."""

    return {
        "token": TokenTextSplitter(
            chunk_size=256,
            chunk_overlap=32,
        ),
        "semantic": SemanticSplitterNodeParser(
            buffer_size=1,
            breakpoint_percentile_threshold=95,
            embed_model=embedding_model,
        ),
        "sentence_window": SentenceWindowNodeParser.from_defaults(
            window_size=3,
            window_metadata_key="window",
            original_text_metadata_key="original_text",
        ),
    }


def evaluate_false_positive(
    retriever: Any,
) -> dict[str, Any]:
    """Retrieve a result for a question unsupported by the corpus."""

    question = (
        "What is VTA's official procedure for investigating a bus collision "
        "caused by brake failure?"
    )

    retrieved = retriever.retrieve(question)
    first = retrieved[0]
    text = first.node.get_content()

    return {
        "question": question,
        "supported_by_corpus": False,
        "retrieved_source": first.node.metadata.get(
            "source_file",
            "unknown",
        ),
        "retrieved_page": first.node.metadata.get(
            "page_number",
            "unknown",
        ),
        "score": float(first.score or 0.0),
        "preview": " ".join(text.split())[:200],
    }


def evaluate_strategy(
    strategy_name: str,
    parser: Any,
    documents: list[Document],
    questions: list[dict[str, Any]],
    embedding_model: HuggingFaceEmbedding,
) -> dict[str, Any]:
    """Build and evaluate one LlamaIndex in-memory vector index."""

    print(f"\n{'=' * 70}")
    print(f"STRATEGY: {strategy_name}")
    print(f"{'=' * 70}")

    nodes = parser.get_nodes_from_documents(documents)
    chunk_texts = [node.get_content() for node in nodes]
    chunk_lengths = [len(text) for text in chunk_texts]

    vector_store = SimpleVectorStore()
    storage_context = StorageContext.from_defaults(
        vector_store=vector_store
    )

    print(f"Chunks created: {len(nodes)}")
    print("Building LlamaIndex VectorStoreIndex...")

    index = VectorStoreIndex(
        nodes,
        storage_context=storage_context,
        embed_model=embedding_model,
        show_progress=True,
    )

    retriever = index.as_retriever(similarity_top_k=TOP_K)

    print("Index type: VectorStoreIndex")
    print("Vector store type: SimpleVectorStore")
    print(f"Vectors stored: {len(nodes)}")

    question_results: list[dict[str, Any]] = []
    top1_cosines: list[float] = []
    all_top_k_cosines: list[float] = []
    latencies: list[float] = []
    source_recall_hits = 0
    evidence_recall_hits = 0
    embedding_dimension = 0

    for question_data in questions:
        question = question_data["question"]
        expected_source = question_data["expected_source"]
        expected_keywords = question_data["expected_keywords"]

        query_vector = np.asarray(
            embedding_model.get_query_embedding(question),
            dtype="float32",
        )
        embedding_dimension = len(query_vector)

        start_time = time.perf_counter()
        retrieved = retriever.retrieve(question)
        latency_ms = (time.perf_counter() - start_time) * 1000

        print(f"\n{question_data['id']}: {question}")
        print(f"Query vector shape: {(1, len(query_vector))}")
        print(
            "Query embedding first 8 values:",
            [round(float(value), 6) for value in query_vector[:8]],
        )

        retrieved_items: list[dict[str, Any]] = []
        document_vectors: list[np.ndarray] = []
        combined_text_parts: list[str] = []

        for rank, item in enumerate(retrieved, start=1):
            node = item.node
            text = node.get_content()

            document_vector = np.asarray(
                embedding_model.get_text_embedding(text),
                dtype="float32",
            )
            document_vectors.append(document_vector)

            cosine = cosine_similarity(
                query_vector,
                document_vector,
            )

            source_file = node.metadata.get(
                "source_file",
                "unknown",
            )
            page_number = node.metadata.get(
                "page_number",
                "unknown",
            )
            store_score = float(item.score or 0.0)
            preview = " ".join(text.split())[:160]

            print(
                f"Rank {rank} | "
                f"store_score={store_score:.6f} | "
                f"cosine_sim={cosine:.6f} | "
                f"chunk_len={len(text)} | "
                f"source={source_file} | "
                f"page={page_number}"
            )
            print(f"Preview: {preview}")

            retrieved_items.append(
                {
                    "rank": rank,
                    "source_file": source_file,
                    "page_number": page_number,
                    "store_score": store_score,
                    "cosine_similarity": cosine,
                    "chunk_length": len(text),
                    "preview": preview,
                    "text": text,
                }
            )
            combined_text_parts.append(text)
            all_top_k_cosines.append(cosine)

        stacked_vectors = np.vstack(document_vectors)

        print(
            "Stacked retrieved document vector shape:",
            stacked_vectors.shape,
        )

        retrieved_sources = {
            item["source_file"] for item in retrieved_items
        }

        source_recalled = expected_source in retrieved_sources

        if source_recalled:
            source_recall_hits += 1

        combined_text = " ".join(combined_text_parts).casefold()
        found_keywords = [
            keyword
            for keyword in expected_keywords
            if keyword.casefold() in combined_text
        ]
        all_keywords_found = (
            len(found_keywords) == len(expected_keywords)
        )

        if all_keywords_found:
            evidence_recall_hits += 1

        top1_cosines.append(
            retrieved_items[0]["cosine_similarity"]
        )
        latencies.append(latency_ms)

        question_results.append(
            {
                "id": question_data["id"],
                "question": question,
                "expected_answer": question_data["expected_answer"],
                "expected_source": expected_source,
                "expected_keywords": expected_keywords,
                "found_keywords": found_keywords,
                "source_recalled_at_k": source_recalled,
                "all_keywords_found_at_k": all_keywords_found,
                "latency_ms": latency_ms,
                "query_vector_shape": [1, len(query_vector)],
                "query_embedding_first_8": [
                    float(value) for value in query_vector[:8]
                ],
                "stacked_document_vector_shape": list(
                    stacked_vectors.shape
                ),
                "retrieved": retrieved_items,
            }
        )

    question_count = len(questions)

    metrics = {
        "chunk_count": len(nodes),
        "average_chunk_length": (
            sum(chunk_lengths) / len(chunk_lengths)
        ),
        "stored_embedding_matrix_shape": [
            len(nodes),
            embedding_dimension,
        ],
        "mean_top1_cosine": float(np.mean(top1_cosines)),
        "mean_cosine_at_k": float(
            np.mean(all_top_k_cosines)
        ),
        "source_recall_at_k": (
            source_recall_hits / question_count
        ),
        "evidence_recall_at_k": (
            evidence_recall_hits / question_count
        ),
        "mean_latency_ms": float(np.mean(latencies)),
    }

    false_positive = evaluate_false_positive(retriever)

    print(f"\nMetrics for {strategy_name}:")
    print(json.dumps(metrics, indent=2))
    print("\nUnsupported-question retrieval:")
    print(json.dumps(false_positive, indent=2))

    return {
        "strategy": strategy_name,
        "index_type": "VectorStoreIndex",
        "vector_store_type": "SimpleVectorStore",
        "metrics": metrics,
        "questions": question_results,
        "confident_false_positive": false_positive,
    }


def main() -> None:
    """Run and save the retrieval comparison."""

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    print("Loading embedding model...")
    embedding_model = HuggingFaceEmbedding(
        model_name=MODEL_NAME
    )

    documents = load_documents()
    questions = load_questions()
    strategies = build_strategies(embedding_model)

    print(f"Loaded PDF-page documents: {len(documents)}")
    print(f"Loaded committed questions: {len(questions)}")
    print(f"Top K: {TOP_K}")

    results: dict[str, Any] = {
        "domain": "Municipal Transit Incidents",
        "embedding_model": MODEL_NAME,
        "top_k": TOP_K,
        "retrieval_only": True,
        "index_type": "VectorStoreIndex",
        "vector_store_type": "SimpleVectorStore",
        "strategies": {},
    }

    for strategy_name, parser in strategies.items():
        results["strategies"][strategy_name] = (
            evaluate_strategy(
                strategy_name,
                parser,
                documents,
                questions,
                embedding_model,
            )
        )

    OUTPUT_PATH.write_text(
        json.dumps(results, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\nSaved machine-readable results to:")
    print(OUTPUT_PATH.relative_to(ROOT_DIR))


if __name__ == "__main__":
    main()