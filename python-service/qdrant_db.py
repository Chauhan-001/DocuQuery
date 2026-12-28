from mongodb_db import (
    client,
    db,
    collection,
    COLLECTION_NAME,
    VECTOR_SIZE,
    initialize_collection,
    MongoConfig,
    resolve_mongo_config,
    build_mongo_client,
    CONFIG,
)

# Backward-compatible alias: QdrantConfig → MongoConfig
QdrantConfig = MongoConfig
resolve_qdrant_config = resolve_mongo_config
build_qdrant_client = build_mongo_client

__all__ = [
    "client",
    "db",
    "collection",
    "COLLECTION_NAME",
    "VECTOR_SIZE",
    "initialize_collection",
    "QdrantConfig",
    "resolve_qdrant_config",
    "build_qdrant_client",
    "CONFIG",
]
