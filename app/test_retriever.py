from app.retriever import SemanticRetriever


def run_test(retriever, query, track, top_k=5):

    results = retriever.search(
        query=query,
        top_k=top_k,
        track=track
    )

    print("\n" + "=" * 60)
    print(f"QUERY: {query}")
    print(f"SELECTED TRACK: {track}")
    print("=" * 60)

    for rank, result in enumerate(results, start=1):

        print(f"\nRank: {rank}")
        print(f"Chunk ID: {result['chunk_id']}")
        print(f"Track: {result['track']}")
        print(f"Score: {result['score']:.4f}")
        print(f"Sources: {result['source_ids']}")

    return results


def main():

    retriever = SemanticRetriever()

    # Test 1: Data Analyst requirements
    da_results = run_test(
        retriever,
        "What skills do I need to become a Data Analyst?",
        track="DA"
    )

    # Test 2: Cybersecurity requirements
    sec_results = run_test(
        retriever,
        "What should I learn to start a career in Cybersecurity?",
        track="SEC"
    )

    # Test 3: Frontend requirements
    fe_results = run_test(
        retriever,
        "What technologies should I learn to become a Frontend Developer?",
        track="FE"
    )

    # Validate track filtering
    for results, expected_track in [
        (da_results, "DA"),
        (sec_results, "SEC"),
        (fe_results, "FE")
    ]:

        for result in results:

            result_track = result["track"]

            assert (
                result_track is None
                or expected_track in result_track.split("|")
            ), f"Incorrect track returned: {result['chunk_id']}"

    print("\n" + "=" * 60)
    print("ALL TRACK FILTERING TESTS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    main()