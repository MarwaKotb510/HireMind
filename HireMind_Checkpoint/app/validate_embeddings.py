import json
import numpy as np
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

EMBEDDINGS_PATH = BASE_DIR / "vector_store" / "embeddings.json"


def validate_embeddings():

    with open(EMBEDDINGS_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)

    embeddings = data["data"]

    print("=" * 50)
    print("EMBEDDING VALIDATION")
    print("=" * 50)

    # 1. Total chunks
    total_chunks = len(embeddings)

    print(f"\nTotal Chunks: {total_chunks}")

    assert total_chunks == 102, "Unexpected number of chunks!"

    # 2. Dimensions
    vectors = np.array([
        item["embedding"] for item in embeddings
    ], dtype=np.float32)

    print(f"Vector Matrix Shape: {vectors.shape}")

    assert vectors.shape == (102, 768), "Incorrect vector dimensions!"

    # 3. Check NaN and Infinity
    assert np.isfinite(vectors).all(), "Invalid numerical values detected!"

    print("Numerical Values: Valid")

    # 4. Check vector norms
    norms = np.linalg.norm(vectors, axis=1)

    print(f"Minimum Vector Norm: {norms.min():.4f}")
    print(f"Maximum Vector Norm: {norms.max():.4f}")

    assert (norms > 0).all(), "Zero vector detected!"

    # 5. Unique chunk IDs
    chunk_ids = [
        item["chunk_id"] for item in embeddings
    ]

    assert len(chunk_ids) == len(set(chunk_ids)), \
        "Duplicate chunk IDs detected!"

    print(f"Unique Chunk IDs: {len(set(chunk_ids))}")

    # 6. Metadata validation
    for item in embeddings:

        assert item["text"]
        assert item["kind"]
        assert item["source_ids"]

    print("Metadata: Valid")

    print("\n" + "=" * 50)
    print("ALL VALIDATION TESTS PASSED!")
    print("=" * 50)


if __name__ == "__main__":
    validate_embeddings()