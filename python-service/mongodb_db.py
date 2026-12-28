import os
from dataclasses import dataclass
from pymongo import MongoClient

# Load .env only if env vars are not already set (for local development)
# In production, environment variables should be set directly by the deployment platform
if not os.getenv("MONGODB_URI"):
    from dotenv import load_dotenv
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
