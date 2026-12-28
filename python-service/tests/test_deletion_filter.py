import os
import unittest
from unittest.mock import patch, MagicMock

from tests.test_qdrant_config import FakeCollection
import mongodb_db
import delete_document


class DeletionFilterIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["MONGODB_URI"] = "mongodb+srv://user:pass@cluster.mongodb.net/"
        os.environ["MONGODB_DB"] = "test-db"
        os.environ["MONGODB_COLLECTION"] = "test-collection"

    def setUp(self):
        self.fake = FakeCollection()
        self.patcher = patch.object(mongodb_db, "collection", self.fake)
        self.patcher.start()
        mongodb_db.initialize_collection()
        self.fake.docs.clear()

    def tearDown(self):
        self.patcher.stop()

    def _upsert(self, rows):
        documents = []
        for point_id, document_id, chunk_index in rows:
            documents.append({
                "_id": str(point_id),
                "embedding": [0.1] * 384,
                "text": f"text for {document_id}",
                "source": f"{document_id}.pdf",
                "document_id": document_id,
                "chunk_index": chunk_index,
                "chunk_length": 10,
            })
        self.fake.insert_many(documents)

    def _count(self, document_id: str) -> int:
        return self.fake.count_documents({"document_id": document_id})

    def test_delete_filter_removes_only_the_intended_document(self):
        self._upsert([
            (1001, "delete-a-1", 0),
            (1002, "delete-a-1", 1),
            (1003, "delete-b-1", 0),
        ])

        self.assertEqual(self._count("delete-a-1"), 2)
        self.assertEqual(self._count("delete-b-1"), 1)

        delete_document.delete_document("delete-a-1")

        self.assertEqual(self._count("delete-a-1"), 0)
        self.assertEqual(self._count("delete-b-1"), 1)

    def test_deletion_is_idempotent_and_retry_safe(self):
        self._upsert([
            (2001, "delete-a-2", 0),
            (2002, "delete-b-2", 0),
        ])

        delete_document.delete_document("delete-a-2")
        # Retrying an already-deleted document must not raise or touch others.
        delete_document.delete_document("delete-a-2")

        self.assertEqual(self._count("delete-a-2"), 0)
        self.assertEqual(self._count("delete-b-2"), 1)


if __name__ == "__main__":
    unittest.main()
