from kb_loader import (
    load_knowledge_base,
    print_knowledge_base_summary
)


if __name__ == "__main__":

    knowledge_base = load_knowledge_base()

    print_knowledge_base_summary(knowledge_base)

    # Test multi-track resource normalization

    print("\nMulti-track Resource Test:")

    for resource in knowledge_base["resources"]:

        if len(resource["track_codes"]) > 1:

            print(
                resource["resource_id"],
                "->",
                resource["track_codes"]
            )

    # Test fictional job descriptions

    print("\nJob Description Test:")

    print(
        knowledge_base["job_descriptions"][0]["title"]
    )

    print("\nAll tests completed successfully!")