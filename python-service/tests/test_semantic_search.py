
from mongodb_db import client, collection, COLLECTION_NAME, initialize_collection
from embedder import generate_embedding

documents = [
    {
        "_id": "201",
        "text": "FastAPI uses Python type hints to validate request data.",
        "source": "fastapi-intro.txt",
        "document_id": "fastapi-intro",
        "chunk_index": 0,
    },
    {
        "_id": "202",
        "text": "React components help developers build interactive user interfaces.",
        "source": "react-intro.txt",
        "document_id": "react-intro",
        "chunk_index": 0,
    },
]

try:
    initialize_collection()

    for document in documents:
        vector = generate_embedding(document["text"])
        document["embedding"] = vector

    collection.insert_many(documents, ordered=False)

    question = "How does FastAPI validate incoming data?"
    query_vector = generate_embedding(question)

    # Simple vector similarity: fetch all docs for the document_id and compute
    # cosine similarity in Python (fallback when $vectorSearch index is absent).
    docs = list(
        collection.find(
            {"document_id": "fastapi-intro"},
            {"embedding": 1, "text": 1, "source": 1, "document_id": 1, "chunk_index": 1, "_id": 1},
        )
    )

    import math

    def cosine_similarity(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    scored = [
        (doc, cosine_similarity(query_vector, doc.get("embedding", [])))
        for doc in docs
    ]
    scored.sort(key=lambda x: x[1], reverse=True)

    print("\nQuestion:", question)

    for doc, score in scored[:2]:
        print("\nScore:", round(score, 4))
        print("Source:", doc["source"])
        print("Text:", doc["text"])

finally:
    client.close()
