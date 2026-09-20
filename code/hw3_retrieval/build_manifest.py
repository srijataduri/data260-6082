"""Build the reproducible corpus manifest for DATA 260 HW3."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
CORPUS_DIR = ROOT_DIR / "reports" / "hw03" / "corpus"
OUTPUT_PATH = ROOT_DIR / "reports" / "hw03" / "CORPUS_MANIFEST.json"
MINIMUM_BYTES = 200 * 1024


def sha256_file(path: Path) -> str:
    """Return the SHA-256 checksum of a file."""

    digest = hashlib.sha256()

    with path.open("rb") as source:
        for block in iter(lambda: source.read(65536), b""):
            digest.update(block)

    return digest.hexdigest()


def main() -> None:
    """Create a manifest for every PDF in the graded corpus."""

    pdf_files = sorted(CORPUS_DIR.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {CORPUS_DIR}")

    files = [
        {
            "filename": path.name,
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        for path in pdf_files
    ]

    total_bytes = sum(item["bytes"] for item in files)

    manifest = {
        "domain": "Municipal Transit Incidents",
        "minimum_required_bytes": MINIMUM_BYTES,
        "total_bytes": total_bytes,
        "meets_minimum_size": total_bytes >= MINIMUM_BYTES,
        "files": files,
    }

    OUTPUT_PATH.write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Created: {OUTPUT_PATH.relative_to(ROOT_DIR)}")
    print(f"Files: {len(files)}")
    print(f"Total bytes: {total_bytes}")
    print(f"Meets 200 KB minimum: {total_bytes >= MINIMUM_BYTES}")


if __name__ == "__main__":
    main()