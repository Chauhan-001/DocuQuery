
from mongodb_db import collection


def delete_document(document_id: str) -> None:
    collection.delete_many({"document_id": document_id})


if __name__ == "__main__":
    try:
        document_id = "idempotency-test"

        before = collection.count_documents({"document_id": document_id})

        print("Chunks before deletion:", before)

        delete_document(document_id)

        after = collection.count_documents({"document_id": document_id})

        print("Chunks after deletion:", after)

    finally:
        from mongodb_db import client

        client.close()
