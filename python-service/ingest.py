
from uuid import uuid5, NAMESPACE_URL

from chunker import chunk_text
from delete_document import delete_document
from embedder import generate_embedding
from mongodb_db import collection, initialize_collection
from pii_guard import PIIGuard
from text_cleaner import normalize_text

_pii_guard = PIIGuard.from_env()


def make_chunk_id(document_id: str, chunk_index: int) -> str:
    unique_name = f"docuquery:{document_id}:chunk:{chunk_index}"
    return str(uuid5(NAMESPACE_URL, unique_name))


def ingest_chunks(chunks: list[dict]) -> list[str]:
    if not chunks:
        return []

    initialize_collection()

    documents = []

    for chunk in chunks:
        chunk_text_value = chunk["text"]
        vector = generate_embedding(chunk_text_value)

        documents.append(
            {
                "_id": make_chunk_id(
                    chunk["document_id"], chunk["chunk_index"]
                ),
                "embedding": vector,
                "text": chunk_text_value,
                "source": chunk["source"],
                "document_id": chunk["document_id"],
                "chunk_index": chunk["chunk_index"],
                "chunk_length": len(chunk_text_value),
                "pii_redacted": chunk.get("pii_redacted", False),
                "pii_types": chunk.get("pii_types", []),
            }
        )

    collection.insert_many(documents, ordered=False)

    return [str(doc["_id"]) for doc in documents]


def ingest_document(
    text: str,
    source: str,
    document_id: str,
    chunk_size: int = 500,
    overlap: int = 100,
) -> list[str]:
    # Step 0: Redact PII before any text is chunked or embedded. This ensures
    # raw PII never reaches MongoDB vectors or the LLM context.
    redacted_text, pii_findings = _pii_guard.redact(text)
    pii_types = sorted({f.pii_type for f in pii_findings})

    # Step 1: Normalize whitespace before chunking.
    text = normalize_text(redacted_text)

    # Step 2: Split the normalized text into chunks.
    text_chunks = chunk_text(
        text,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    # Step 3: Replace any previously stored version.
    delete_document(document_id)

    # Step 4: Attach metadata to every chunk, including PII redaction info.
    chunks = [
        {
            "text": chunk,
            "source": source,
            "document_id": document_id,
            "chunk_index": index,
            "pii_redacted": len(pii_types) > 0,
            "pii_types": pii_types,
        }
        for index, chunk in enumerate(text_chunks)
    ]

    # Step 5: Generate embeddings and store chunks in MongoDB.
    return ingest_chunks(chunks)


if __name__ == "__main__":
    try:
        document_id = "replacement-test"

        original_text = (
            "FastAPI validates request data. "
            "MongoDB stores vector embeddings. "
        ) * 100

        updated_text = (
            "FastAPI validates request data. "
        ) * 20

        first_ids = ingest_document(
            text=original_text,
            source="guide.txt",
            document_id=document_id,
            chunk_size=200,
            overlap=40,
        )

        print("Original chunks:", len(first_ids))

        updated_ids = ingest_document(
            text=updated_text,
            source="guide.txt",
            document_id=document_id,
            chunk_size=200,
            overlap=40,
        )

        result = collection.count_documents(
            {"document_id": document_id}
        )

        print("Updated chunks:", len(updated_ids))
        print("Stored chunks:", result)
        print(
            "Replacement successful:",
            result == len(updated_ids),
        )

    finally:
        from mongodb_db import client

        client.close()
