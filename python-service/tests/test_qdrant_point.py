
from mongodb_db import (
    client,
    COLLECTION_NAME,
    initialize_collection,
)


try:
    initialize_collection()

    result = collection.insert_one(
        {
            "_id": "101",
            "embedding": [0.1] * 384,
            "text": "FastAPI uses Python type hints to define request data.",
            "source": "fastapi-intro.txt",
            "document_id": "fastapi-intro",
            "chunk_index": 0,
        }
    )

    docs = list(
        collection.find(
            {
                "embedding": {"$exists": True},
                "document_id": "fastapi-intro",
            }
        ).limit(1)
    )

    for doc in docs:
        print("Point ID:", doc["_id"])
        print("Payload:", {k: v for k, v in doc.items() if k != "embedding"})
        print("Score: N/A")

finally:
    client.close()
