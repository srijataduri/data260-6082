"""Tiny Shakespeare chunking warm-up for DATA 260 HW3."""

from pathlib import Path

from llama_index.core import Document
from llama_index.core.node_parser import (
    SemanticSplitterNodeParser,
    SentenceWindowNodeParser,
    TokenTextSplitter,
)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding


ROOT_DIR = Path(__file__).resolve().parents[2]
SHAKESPEARE_PATH = (
    ROOT_DIR / "reports" / "hw03" / "warmup" / "tinyshakespeare.txt"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def show_results(name: str, nodes: list) -> None:
    """Print a short summary for one chunking strategy."""

    lengths = [len(node.get_content()) for node in nodes]

    print(f"\n{name}")
    print(f"Number of chunks: {len(nodes)}")
    print(f"Average chunk length: {sum(lengths) / len(lengths):.2f}")
    print(f"First chunk preview: {nodes[0].get_content()[:200]!r}")


def main() -> None:
    """Compare three LlamaIndex chunking strategies."""

    full_text = SHAKESPEARE_PATH.read_text(encoding="utf-8")

    # The warm-up uses a smaller sample so semantic chunking runs quickly.
    sample_text = full_text[:20000]
    document = Document(
        text=sample_text,
        metadata={"source": "tinyshakespeare"},
    )

    print("Tiny Shakespeare warm-up")
    print(f"Full file characters: {len(full_text)}")
    print(f"Warm-up sample characters: {len(sample_text)}")
    print(f"Embedding model: {MODEL_NAME}")

    embedding_model = HuggingFaceEmbedding(model_name=MODEL_NAME)

    token_splitter = TokenTextSplitter(
        chunk_size=256,
        chunk_overlap=32,
    )

    semantic_splitter = SemanticSplitterNodeParser(
        buffer_size=1,
        breakpoint_percentile_threshold=95,
        embed_model=embedding_model,
    )

    sentence_window_splitter = SentenceWindowNodeParser.from_defaults(
        window_size=3,
        window_metadata_key="window",
        original_text_metadata_key="original_text",
    )

    token_nodes = token_splitter.get_nodes_from_documents([document])
    semantic_nodes = semantic_splitter.get_nodes_from_documents([document])
    window_nodes = sentence_window_splitter.get_nodes_from_documents(
        [document]
    )

    show_results("1. TokenTextSplitter", token_nodes)
    show_results("2. SemanticSplitterNodeParser", semantic_nodes)
    show_results("3. SentenceWindowNodeParser", window_nodes)


if __name__ == "__main__":
    main()