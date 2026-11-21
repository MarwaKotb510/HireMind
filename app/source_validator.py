import csv

from pathlib import Path


# Project Configuration
BASE_DIR = Path(__file__).resolve().parent.parent

SOURCES_PATH = BASE_DIR / "kb" / "sources_registry.csv"


class SourceValidator:

    def __init__(self):

        self.sources = {}

        self.load_sources()

    def load_sources(self):

        if not SOURCES_PATH.exists():
            raise FileNotFoundError(
                f"Sources registry not found: {SOURCES_PATH}"
            )

        with open(
            SOURCES_PATH,
            mode="r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                source_id = row["source_id"].strip()

                self.sources[source_id] = row

        print(
            f"Source Registry Loaded: {len(self.sources)} sources."
        )

    def classify_source(self, source_id, source):

        reuse_decision = (
            source.get("reuse_decision", "")
            .strip()
            .lower()
        )

        # Fictional Job Descriptions
        if source_id == "S10":

            return {
                "source_type": "fictional_data",
                "evidence_type": "fictional_example"
            }

        # Team-written Internal Content
        if reuse_decision == "internal":

            return {
                "source_type": "internal_content",
                "evidence_type": "team_written_guidance"
            }

        # External Sources
        return {
            "source_type": "external_source",
            "evidence_type": "external_reference"
        }

    def validate_source_ids(self, source_ids):

        results = []

        for source_id in source_ids:

            source = self.sources.get(source_id)

            if source is None:

                results.append({
                    "source_id": source_id,
                    "exists": False,
                    "reviewed": False,
                    "review_status": "unknown"
                })

                continue

            reviewed = (
                source.get("content_reviewed_by_team", "")
                .strip()
                .lower() == "yes"
            )

            classification = self.classify_source(
                source_id,
                source
            )

            results.append({

                "source_id": source_id,

                "exists": True,

                "title": source.get("title", ""),

                "publisher": source.get("publisher", ""),

                "url": source.get("url", ""),

                "access_cost": source.get("access_cost", ""),

                "reuse_decision": source.get("reuse_decision", ""),

                "source_type": classification["source_type"],

                "evidence_type": classification["evidence_type"],

                "reviewed": reviewed,

                "review_status": (
                    "reviewed" if reviewed else "unreviewed"
                ),

                "last_reviewed": source.get("last_reviewed", "")

            })

        return results