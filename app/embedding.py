import time
import os
import json
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

CHUNKS_PATH = BASE_DIR / "kb" / "chunks.jsonl"
OUTPUT_PATH = BASE_DIR / "vector_store" / "embeddings.json"


# Gemini configuration
MODEL_NAME = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY was not found in the .env file.")

client = genai.Client(api_key=API_KEY)


def load_chunks():
    """Load and validate knowledge chunks."""

    if not CHUNKS_PATH.exists():
        raise FileNotFoundError(f"Chunks file not found: {CHUNKS_PATH}")

    chunks = []

    with open(CHUNKS_PATH, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            chunk = json.loads(line)

            required_fields = ["chunk_id", "kind", "text", "source_ids"]

            for field in required_fields:
                if field not in chunk:
                    raise ValueError(
                        f"Missing field '{field}' in line {line_number}"
                    )

            if not chunk["text"].strip():
                raise ValueError(
                    f"Empty text in chunk: {chunk['chunk_id']}"
                )

            chunks.append(chunk)

    chunk_ids = [chunk["chunk_id"] for chunk in chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk IDs detected!")

    print(f"Loaded {len(chunks)} chunks successfully.")

    return chunks


def generate_embedding(text):
    """Generate one document embedding."""

    response = client.models.embed_content(
        model=MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT",
            output_dimensionality=EMBEDDING_DIMENSIONS
        )
    )

    vector = response.embeddings[0].values

    return vector


def create_embeddings(chunks):

    embedded_chunks = []

    # Load previously saved embeddings if available
    if OUTPUT_PATH.exists():

        with open(OUTPUT_PATH, "r", encoding="utf-8") as file:
            saved_data = json.load(file)

        if saved_data.get("model") == MODEL_NAME and \
           saved_data.get("dimensions") == EMBEDDING_DIMENSIONS:

            embedded_chunks = saved_data.get("data", [])

            print(
                f"Resuming from checkpoint: "
                f"{len(embedded_chunks)} embeddings found."
            )

    completed_ids = {
        item["chunk_id"] for item in embedded_chunks
    }

    for index, chunk in enumerate(chunks, start=1):

        if chunk["chunk_id"] in completed_ids:
            continue

        print(
            f"Embedding {index}/{len(chunks)}: "
            f"{chunk['chunk_id']}"
        )

        # Retry if rate limit is reached
        for attempt in range(3):

            try:
                vector = generate_embedding(chunk["text"])
                break

            except Exception as error:

                if "429" in str(error) and attempt < 2:

                    wait_time = 40 * (attempt + 1)

                    print(
                        f"Rate limit reached. "
                        f"Waiting {wait_time} seconds..."
                    )

                    time.sleep(wait_time)

                else:
                    raise

        embedded_chunks.append({
            "chunk_id": chunk["chunk_id"],
            "kind": chunk["kind"],
            "track": chunk.get("track"),
            "text": chunk["text"],
            "source_ids": chunk["source_ids"],
            "embedding": vector
        })

        # Save checkpoint after every successful embedding
        save_embeddings(embedded_chunks)

        # Keep requests below the free-tier RPM limit
        time.sleep(1.2)

    return embedded_chunks

def save_embeddings(embedded_chunks):

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

        json.dump(
            {
                "model": MODEL_NAME,
                "dimensions": EMBEDDING_DIMENSIONS,
                "total_chunks": len(embedded_chunks),
                "data": embedded_chunks
            },
            file,
            ensure_ascii=False,
            indent=2
        )

    print(f"\nEmbeddings saved successfully!")
    print(f"Output: {OUTPUT_PATH}")


def main():

    chunks = load_chunks()

    embedded_chunks = create_embeddings(chunks)

    save_embeddings(embedded_chunks)

    print("\nEmbedding pipeline completed!")


if __name__ == "__main__":
    main()