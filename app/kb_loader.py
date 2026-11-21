import json
import csv

from pathlib import Path

from config import (
    KB_DIR,
    CHUNKS_FILE,
    SOURCES_FILE
)


# ==========================================
# 1. Knowledge Base File Paths
# ==========================================

TRACKS_FILE = KB_DIR / "track_cards.json"

SKILLS_FILE = KB_DIR / "skill_categories.json"

JOBS_FILE = KB_DIR / "job_descriptions.json"

RESOURCES_FILE = KB_DIR / "resources.csv"


# ==========================================
# 2. JSON Loader
# ==========================================

def load_json_file(file_path: Path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"JSON file not found: {file_path}"
        )

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


# ==========================================
# 3. CSV Loader
# ==========================================

def load_csv_file(file_path: Path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path}"
        )

    with open(
        file_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        return list(reader)


# ==========================================
# 4. JSONL Loader
# ==========================================

def load_jsonl_file(file_path: Path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"JSONL file not found: {file_path}"
        )

    records = []

    with open(file_path, "r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)

            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON at line {line_number}: {error}"
                )

            records.append(record)

    return records


# ==========================================
# 5. Track Normalization
# ==========================================

def normalize_tracks(track_value):

    if not track_value:
        return []

    return [
        track.strip()
        for track in track_value.split("|")
        if track.strip()
    ]


# ==========================================
# 6. Validate Chunks
# ==========================================

def validate_chunks(chunks, valid_track_ids, valid_source_ids):

    required_fields = {
        "chunk_id",
        "kind",
        "track",
        "text",
        "source_ids"
    }

    seen_chunk_ids = set()

    for index, chunk in enumerate(chunks, start=1):

        missing_fields = required_fields - chunk.keys()

        if missing_fields:
            raise ValueError(
                f"Chunk {index} is missing fields: {missing_fields}"
            )

        chunk_id = chunk["chunk_id"]

        if not chunk_id:
            raise ValueError(
                f"Chunk {index} has an empty chunk_id"
            )

        if chunk_id in seen_chunk_ids:
            raise ValueError(
                f"Duplicate chunk_id found: {chunk_id}"
            )

        seen_chunk_ids.add(chunk_id)

        if not isinstance(chunk["text"], str) or not chunk["text"].strip():
            raise ValueError(
                f"Chunk {chunk_id} has empty or invalid text"
            )

        if not isinstance(chunk["source_ids"], list):
            raise ValueError(
                f"Invalid source_ids in chunk: {chunk_id}"
            )

        if not chunk["source_ids"]:
            raise ValueError(
                f"Chunk {chunk_id} has no source references"
            )

        for source_id in chunk["source_ids"]:

            if source_id not in valid_source_ids:
                raise ValueError(
                    f"Unknown source ID {source_id} in chunk {chunk_id}"
                )

        # A resource may belong to multiple tracks.
        track_codes = normalize_tracks(chunk["track"])

        for track_code in track_codes:

            if track_code not in valid_track_ids:
                raise ValueError(
                    f"Unknown track {track_code} in chunk {chunk_id}"
                )

    return True


# ==========================================
# 7. Validate Job Descriptions
# ==========================================

def validate_jobs(jobs, valid_track_ids):

    seen_job_ids = set()

    for job in jobs:

        job_id = job.get("id")

        if not job_id:
            raise ValueError(
                "A job description is missing its ID"
            )

        if job_id in seen_job_ids:
            raise ValueError(
                f"Duplicate job description ID: {job_id}"
            )

        seen_job_ids.add(job_id)

        if job.get("track") not in valid_track_ids:
            raise ValueError(
                f"Unknown track in job description: {job_id}"
            )

    return True


# ==========================================
# 8. Validate Resources
# ==========================================

def validate_resources(resources, valid_track_ids, valid_source_ids):

    seen_resource_ids = set()

    for resource in resources:

        resource_id = resource.get("resource_id")

        if not resource_id:
            raise ValueError(
                "A resource is missing its ID"
            )

        if resource_id in seen_resource_ids:
            raise ValueError(
                f"Duplicate resource ID: {resource_id}"
            )

        seen_resource_ids.add(resource_id)

        provider_source_id = resource.get("provider_source_id")

        if provider_source_id not in valid_source_ids:
            raise ValueError(
                f"Unknown provider source in resource: {resource_id}"
            )

        track_codes = normalize_tracks(resource.get("tracks", ""))

        if not track_codes:
            raise ValueError(
                f"Resource has no track assignment: {resource_id}"
            )

        for track_code in track_codes:

            if track_code not in valid_track_ids:
                raise ValueError(
                    f"Unknown track {track_code} in resource {resource_id}"
                )

    return True


# ==========================================
# 9. Main Knowledge Base Loader
# ==========================================

def load_knowledge_base():

    print("\nLoading HireMind Knowledge Base...\n")

    # Load all files

    chunks = load_jsonl_file(CHUNKS_FILE)

    sources = load_csv_file(SOURCES_FILE)

    tracks_data = load_json_file(TRACKS_FILE)

    skills_data = load_json_file(SKILLS_FILE)

    jobs_data = load_json_file(JOBS_FILE)

    resources = load_csv_file(RESOURCES_FILE)

    # Extract structured data

    tracks = tracks_data["tracks"]

    skill_categories = skills_data["categories"]

    evidence_levels = skills_data["evidence_levels"]

    jobs = jobs_data["job_descriptions"]

    # Create lookup sets

    valid_track_ids = {
        track["id"]
        for track in tracks
    }

    valid_source_ids = {
        source["source_id"]
        for source in sources
    }

    # Validate loaded data

    validate_chunks(
        chunks,
        valid_track_ids,
        valid_source_ids
    )

    validate_jobs(
        jobs,
        valid_track_ids
    )

    validate_resources(
        resources,
        valid_track_ids,
        valid_source_ids
    )

    # Normalize resource track assignments

    for resource in resources:

        resource["track_codes"] = normalize_tracks(
            resource.get("tracks", "")
        )

    # Build the final Knowledge Base object

    knowledge_base = {

        "chunks": chunks,

        "sources": sources,

        "tracks": tracks,

        "skill_categories": skill_categories,

        "evidence_levels": evidence_levels,

        "job_descriptions": jobs,

        "resources": resources,

        "common_disclaimer": tracks_data.get(
            "common_disclaimer", ""
        )

    }

    return knowledge_base


# ==========================================
# 10. Knowledge Base Summary
# ==========================================

def print_knowledge_base_summary(knowledge_base):

    print("=" * 50)

    print("HIREMIND KNOWLEDGE BASE SUMMARY")

    print("=" * 50)

    print(f"Total Chunks: {len(knowledge_base['chunks'])}")

    print(f"Total Sources: {len(knowledge_base['sources'])}")

    print(f"Total Career Tracks: {len(knowledge_base['tracks'])}")

    print(
        f"Total Skill Categories: "
        f"{len(knowledge_base['skill_categories'])}"
    )

    print(
        f"Total Job Descriptions: "
        f"{len(knowledge_base['job_descriptions'])}"
    )

    print(f"Total Learning Resources: {len(knowledge_base['resources'])}")

    print("=" * 50)

    print("\nTrack IDs:")

    for track in knowledge_base["tracks"]:

        print(
            f"- {track['id']}: {track['name_en']}"
        )

    print("\nKnowledge Base loaded and validated successfully!")