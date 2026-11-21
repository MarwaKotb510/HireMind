class ContextBuilder:

    def __init__(self, max_chunks=5):

        self.max_chunks = max_chunks

    def build_context(self, retrieved_chunks):

        selected_chunks = retrieved_chunks[:self.max_chunks]

        context_parts = []

        used_sources = set()
        used_chunk_ids = set()

        for index, chunk in enumerate(selected_chunks, start=1):

            chunk_id = chunk["chunk_id"]

            # Avoid duplicate chunks
            if chunk_id in used_chunk_ids:
                continue

            used_chunk_ids.add(chunk_id)

            source_ids = chunk["source_ids"]

            used_sources.update(source_ids)

            context_part = f"""
[CONTEXT {index}]

Chunk ID: {chunk_id}

Content Type: {chunk["kind"]}

Track: {chunk.get("track")}

Relevance Score: {chunk["score"]:.4f}

Source IDs: {", ".join(source_ids)}

Content:
{chunk["text"]}
"""

            context_parts.append(context_part.strip())

        context = "\n\n".join(context_parts)

        metadata = {
            "total_chunks": len(context_parts),
            "chunk_ids": list(used_chunk_ids),
            "source_ids": sorted(used_sources)
        }

        return {
            "context": context,
            "metadata": metadata
        }