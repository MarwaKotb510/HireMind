import os
import json
import numpy as np

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types


# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

EMBEDDINGS_PATH = (
    BASE_DIR / "vector_store" / "embeddings.json"
)


# Gemini configuration
MODEL_NAME = "gemini-embedding-001"
EMBEDDING_DIMENSIONS = 768

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found!")

client = genai.Client(api_key=API_KEY)


class SemanticRetriever:

    def __init__(self):

        with open(
            EMBEDDINGS_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        self.documents = data["data"]

        self.embeddings = np.array(
            [
                item["embedding"]
                for item in self.documents
            ],
            dtype=np.float32
        )

        print(
            f"Retriever loaded {len(self.documents)} documents."
        )

    def embed_query(self, query):

        response = client.models.embed_content(
            model=MODEL_NAME,
            contents=query,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_QUERY",
                output_dimensionality=EMBEDDING_DIMENSIONS
            )
        )

        return np.array(
            response.embeddings[0].values,
            dtype=np.float32
        )

    def cosine_similarity(self, query_vector):

        query_norm = np.linalg.norm(query_vector)

        document_norms = np.linalg.norm(
            self.embeddings,
            axis=1
        )

        scores = np.dot(
            self.embeddings,
            query_vector
        ) / (
            document_norms * query_norm
        )

        return scores

    def search(self, query, top_k=5, track=None):

        query_vector = self.embed_query(query)

        scores = self.cosine_similarity(query_vector)

        results = []

        for index, score in enumerate(scores):

            document = self.documents[index]

            document_track = document.get("track")

            # Track filtering
            if track is not None:

                if document_track is not None:

                    supported_tracks = document_track.split("|")

                    if track not in supported_tracks:
                        continue

            results.append({
                "chunk_id": document["chunk_id"],
                "kind": document["kind"],
                "track": document_track,
                "text": document["text"],
                "source_ids": document["source_ids"],
                "score": float(score)
            })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:top_k]