from app.retriever import SemanticRetriever
from app.context_builder import ContextBuilder


def main():

    # Initialize Retriever
    retriever = SemanticRetriever()

    # Search for relevant information
    query = "What skills do I need to become a Data Analyst?"

    retrieved_chunks = retriever.search(
        query=query,
        top_k=5,
        track="DA"
    )

    # Initialize Context Builder
    builder = ContextBuilder(max_chunks=5)

    # Build context
    result = builder.build_context(retrieved_chunks)

    context = result["context"]
    metadata = result["metadata"]

    # Display Context
    print("\n" + "=" * 60)
    print("GENERATED CONTEXT")
    print("=" * 60)

    print(context)

    # Display Metadata
    print("\n" + "=" * 60)
    print("CONTEXT METADATA")
    print("=" * 60)

    print(f"Total Chunks: {metadata['total_chunks']}")
    print(f"Chunk IDs: {metadata['chunk_ids']}")
    print(f"Source IDs: {metadata['source_ids']}")

    # Validation
    assert metadata["total_chunks"] == 5
    assert len(metadata["chunk_ids"]) == 5
    assert len(metadata["source_ids"]) > 0

    assert all(
        chunk_id in context
        for chunk_id in metadata["chunk_ids"]
    )

    assert all(
        source_id in context
        for source_id in metadata["source_ids"]
    )

    print("\n" + "=" * 60)
    print("ALL CONTEXT BUILDER TESTS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    main()