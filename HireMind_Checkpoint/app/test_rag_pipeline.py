from app.retriever import SemanticRetriever
from app.context_builder import ContextBuilder
from app.gemini_service import GeminiService


def test_rag_pipeline():

    print("\n" + "=" * 60)
    print("HIREMIND - FULL RAG PIPELINE TEST")
    print("=" * 60)

    # 1. User Question
    question = "What skills do I need to become a Data Analyst?"
    selected_track = "DA"

    print("\n[1] USER QUESTION")
    print(question)

    # 2. Semantic Retrieval
    print("\n[2] RETRIEVING RELEVANT KNOWLEDGE...")

    retriever = SemanticRetriever()

    retrieved_chunks = retriever.search(
        query=question,
        top_k=5,
        track=selected_track
    )

    print(f"Retrieved Chunks: {len(retrieved_chunks)}")

    for chunk in retrieved_chunks:
        print(
            f"- {chunk['chunk_id']} "
            f"(Score: {chunk['score']:.4f})"
        )

    # 3. Context Building
    print("\n[3] BUILDING CONTEXT...")

    context_builder = ContextBuilder(max_chunks=5)

    context_data = context_builder.build_context(
        retrieved_chunks
    )

    context = context_data["context"]
    metadata = context_data["metadata"]

    print("Context successfully built!")
    print(f"Total Chunks: {metadata['total_chunks']}")
    print(f"Source IDs: {metadata['source_ids']}")

    # 4. Gemini Response
    print("\n[4] GENERATING GEMINI RESPONSE...")

    gemini_service = GeminiService()

    answer = gemini_service.generate_response(
        question=question,
        context=context
    )

    # 5. Final Answer
    print("\n" + "=" * 60)
    print("HIREMIND RESPONSE")
    print("=" * 60)

    print(answer)

    print("\n" + "=" * 60)
    print("RAG PIPELINE COMPLETED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    test_rag_pipeline()