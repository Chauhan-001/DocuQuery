import os
from dataclasses import dataclass

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

COLLECTION_NAME = "document_chunks"
VECTOR_SIZE = 384


@dataclass(frozen=True)
class MongoConfig:
    uri: str
    db_name: str
    collection_name: str


def resolve_mongo_config(env=None) -> MongoConfig:
    """Resolve MongoDB Atlas configuration. MONGODB_URI is required."""
    env = os.environ if env is None else env
    uri = (env.get("MONGODB_URI") or "").strip()
    db_name = (env.get("MONGODB_DB") or "docuquery").strip()
    collection_name = (env.get("MONGODB_COLLECTION") or COLLECTION_NAME).strip()

    if not uri:
        raise RuntimeError(
            "MONGODB_URI must be set. Create a free cluster at cloud.mongodb.com."
        )

    return MongoConfig(uri=uri, db_name=db_name, collection_name=collection_name)


def build_mongo_client(config: MongoConfig | None = None) -> MongoClient:
    config = config or resolve_mongo_config()
    return MongoClient(config.uri)


CONFIG = resolve_mongo_config()
client = build_mongo_client(CONFIG)
db = client[CONFIG.db_name]
collection = db[CONFIG.collection_name]


def initialize_collection():
    """Create the vector search index if it doesn't exist."""
    try:
        existing_indexes = list(collection.list_search_indexes())
        index_names = [idx.get("name") for idx in existing_indexes]

        if "vector_index" not in index_names:
            collection.create_search_index(
                {
                    "name": "vector_index",
                    "definition": {
                        "fields": [
                            {
                                "type": "vector",
                                "path": "embedding",
                                "numDimensions": VECTOR_SIZE,
                                "similarity": "cosine",
                            }
                        ]
                    },
                }
            )
    except Exception:
        # Index may already exist or search indexes not yet ready on the cluster.
        # Retrieval will degrade gracefully if the index is absent.
        pass

    return collection


def retrieve_documents(ids: list[str]):
    """Fetch documents by their _id values."""
    if not ids:
        return []
    return list(collection.find({"_id": {"$in": ids}}))


if __name__ == "__main__":
    try:
        collection = initialize_collection()
        print("Collection:", COLLECTION_NAME)
        print("Database:", CONFIG.db_name)
    finally:
        client.close()
