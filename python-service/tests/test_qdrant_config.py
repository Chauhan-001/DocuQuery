import os
import unittest
from unittest.mock import patch, MagicMock

from mongodb_db import MongoConfig, resolve_mongo_config, build_mongo_client, COLLECTION_NAME, VECTOR_SIZE


class MongoConfigTests(unittest.TestCase):
    def test_config_uses_uri_db_and_collection(self):
        config = resolve_mongo_config({
            "MONGODB_URI": "mongodb+srv://user:pass@cluster.mongodb.net/?retryWrites=true&w=majority",
            "MONGODB_DB": "test-db",
            "MONGODB_COLLECTION": "test-collection",
        })

        self.assertEqual(
            config.uri,
            "mongodb+srv://user:pass@cluster.mongodb.net/?retryWrites=true&w=majority",
        )
        self.assertEqual(config.db_name, "test-db")
        self.assertEqual(config.collection_name, "test-collection")

    def test_config_raises_when_uri_missing(self):
        with self.assertRaises(RuntimeError):
            resolve_mongo_config({})

    def test_config_raises_when_uri_empty(self):
        with self.assertRaises(RuntimeError):
            resolve_mongo_config({"MONGODB_URI": "   "})

    def test_config_defaults(self):
        config = resolve_mongo_config({
            "MONGODB_URI": "mongodb+srv://user:pass@cluster.mongodb.net/",
        })
        self.assertEqual(config.db_name, "docuquery")
        self.assertEqual(config.collection_name, COLLECTION_NAME)

    def test_build_mongo_client_passes_uri(self):
        config = MongoConfig(
            uri="mongodb+srv://user:pass@cluster.mongodb.net/",
            db_name="test-db",
            collection_name="test-collection",
        )

        with patch("mongodb_db.MongoClient") as client_class:
            build_mongo_client(config)

        client_class.assert_called_once_with(
            "mongodb+srv://user:pass@cluster.mongodb.net/",
        )


class FakeCollection:
    def __init__(self):
        self.docs = {}
        self.indexes = {}
        self.insert_calls = []
        self.delete_calls = []
        self.find_calls = []
        self.aggregate_calls = []
        self.count_calls = []

    def insert_many(self, documents, ordered=False):
        self.insert_calls.append(documents)
        for doc in documents:
            self.docs[doc["_id"]] = doc
        return MagicMock(inserted_ids=[doc["_id"] for doc in documents])

    def delete_many(self, filter):
        self.delete_calls.append(filter)
        doc_id = filter.get("document_id")
        if doc_id:
            to_delete = [k for k, v in self.docs.items() if v.get("document_id") == doc_id]
            for k in to_delete:
                del self.docs[k]
        return MagicMock(deleted_count=len(to_delete) if doc_id else 0)

    def find(self, filter, projection=None):
        self.find_calls.append((filter, projection))
        doc_id_filter = filter.get("_id", {})
        if "$in" in doc_id_filter:
            ids = doc_id_filter["$in"]
            return [self.docs.get(i) for i in ids if i in self.docs]
        return list(self.docs.values())

    def count_documents(self, filter):
        self.count_calls.append(filter)
        doc_id = filter.get("document_id")
        if doc_id:
            return sum(1 for v in self.docs.values() if v.get("document_id") == doc_id)
        return len(self.docs)

    def aggregate(self, pipeline):
        self.aggregate_calls.append(pipeline)
        # Simple mock: return docs matching document_id filter from $vectorSearch
        for stage in pipeline:
            if "$vectorSearch" in stage:
                filter_condition = stage["$vectorSearch"].get("filter", {})
                doc_id = filter_condition.get("document_id")
                if doc_id:
                    matching = [
                        v for v in self.docs.values()
                        if v.get("document_id") == doc_id
                    ]
                    limit = stage["$vectorSearch"].get("limit", 10)
                    return [
                        {**doc, "score": 0.9 - i * 0.1}
                        for i, doc in enumerate(matching[:limit])
                    ]
        return []

    def list_search_indexes(self):
        return list(self.indexes.values())

    def create_search_index(self, index_def):
        self.indexes[index_def["name"]] = index_def


class CollectionInitializationTests(unittest.TestCase):
    def setUp(self):
        import mongodb_db

        self.fake = FakeCollection()
        self.patcher_client = patch.object(mongodb_db, "collection", self.fake)
        self.patcher_client.start()

    def tearDown(self):
        self.patcher_client.stop()

    def test_initialization_creates_vector_index(self):
        import mongodb_db

        mongodb_db.initialize_collection()

        self.assertIn("vector_index", self.fake.indexes)
        index_def = self.fake.indexes["vector_index"]
        self.assertEqual(index_def["definition"]["fields"][0]["path"], "embedding")
        self.assertEqual(index_def["definition"]["fields"][0]["numDimensions"], 384)
        self.assertEqual(index_def["definition"]["fields"][0]["similarity"], "cosine")


if __name__ == "__main__":
    unittest.main()
