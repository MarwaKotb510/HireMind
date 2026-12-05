from app.source_validator import SourceValidator


def main():

    print("\n" + "=" * 60)
    print("HIREMIND - SOURCE VALIDATION TEST")
    print("=" * 60)

    validator = SourceValidator()

    # Test 1: Validate all registered sources
    source_ids = list(validator.sources.keys())

    results = validator.validate_source_ids(source_ids)

    print("\n[TEST 1] Checking All Sources")

    assert len(results) == 13, "Expected exactly 13 sources."

    assert all(
        result["exists"] for result in results
    ), "Some registered sources are missing."

    print(f"Total Sources: {len(results)}")
    print("All Sources Exist: PASSED")

    # Test 2: Check source classifications
    print("\n[TEST 2] Checking Source Classifications")

    for result in results:

        print(
            f"{result['source_id']} | "
            f"{result['source_type']} | "
            f"{result['evidence_type']}"
        )

    # S09: Internal team-written content
    s09 = next(
        item for item in results
        if item["source_id"] == "S09"
    )

    assert s09["source_type"] == "internal_content"
    assert s09["evidence_type"] == "team_written_guidance"

    # S10: Fictional job descriptions
    s10 = next(
        item for item in results
        if item["source_id"] == "S10"
    )

    assert s10["source_type"] == "fictional_data"
    assert s10["evidence_type"] == "fictional_example"

    # External sources must remain external
    external_ids = [
        "S01", "S02", "S03", "S04", "S05",
        "S06", "S07", "S08", "S11", "S12", "S13"
    ]

    for source_id in external_ids:

        source = next(
            item for item in results
            if item["source_id"] == source_id
        )

        assert source["source_type"] == "external_source"
        assert source["evidence_type"] == "external_reference"

    print("\nAll Source Classifications: PASSED")

    # Test 3: Fictional data must never be external
    print("\n[TEST 3] Checking Fictional Data Protection")

    for result in results:

        if result["evidence_type"] == "fictional_example":

            assert result["source_type"] != "external_source"

    print("Fictional Data Classification: PASSED")

    # Test 4: Review status
    print("\n[TEST 4] Checking Review Status")

    reviewed_count = sum(
        1 for result in results
        if result["reviewed"]
    )

    unreviewed_count = len(results) - reviewed_count

    print(f"Reviewed Sources: {reviewed_count}")
    print(f"Unreviewed Sources: {unreviewed_count}")

    for result in results:

        expected_status = (
            "reviewed" if result["reviewed"] else "unreviewed"
        )

        assert result["review_status"] == expected_status

    print("Review Status Validation: PASSED")

    # Test 5: Unknown source
    print("\n[TEST 5] Checking Unknown Source Handling")

    unknown_result = validator.validate_source_ids(
        ["UNKNOWN_SOURCE"]
    )[0]

    assert unknown_result["exists"] is False
    assert unknown_result["review_status"] == "unknown"

    print("Unknown Source Handling: PASSED")

    print("\n" + "=" * 60)
    print("ALL SOURCE VALIDATION TESTS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    main()