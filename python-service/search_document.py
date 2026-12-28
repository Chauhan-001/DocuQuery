
import math

from mongodb_db import collection, initialize_collection
from embedder import generate_embedding
from reranker import rerank_results


RETRIEVAL_CANDIDATES = 10


class SearchResult:
    """Compatibility wrapper for MongoDB documents."""

    def __init__(self, doc: dict, score: float):
        self.id = str(doc.get("_id", ""))
        self.score = float(score)
        self.payload = {
            "text": doc.get("text", ""),
            "source": doc.get("source", ""),
            "document_id": doc.get("document_id", ""),
            "chunk_index": doc.get("chunk_index", -1),
            "chunk_length": doc.get("chunk_length", 0),
            "pii_redacted": doc.get("pii_redacted", False),
            "pii_types": doc.get("pii_types", []),
        }


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _vector_search_fallback(
    question: str,
    document_id: str,
    limit: int,
    score_threshold: float | None,
    query_vector: list[float],
):
    """Fetch all chunks for document and compute cosine similarity locally."""
    docs = list(
        collection.find(
            {"document_id": document_id},
            {
                "embedding": 1,
                "text": 1,
                "source": 1,
                "document_id": 1,
                "chunk_index": 1,
                "chunk_length": 1,
                "pii_redacted": 1,
                "pii_types": 1,
                "_id": 1,
            },
        )
    )

    scored = []
    for doc in docs:
        emb = doc.get("embedding", [])
        score = _cosine_similarity(query_vector, emb)
        scored.append(SearchResult(doc, score))

    scored.sort(key=lambda x: x.score, reverse=True)
    return scored[:limit]


def retrieve_candidates(
    question: str,
    document_id: str,
    limit: int = 3,
    score_threshold: float | None = None,
    query_vector: list[float] | None = None,
):
    """Vector search using MongoDB Atlas $vectorSearch, with local cosine fallback."""
    initialize_collection()

    # Use a supplied vector (HyDE) or embed the question normally.
    if query_vector is None:
        query_vector = generate_embedding(question)

    # Try Atlas $vectorSearch first (works on clusters with vector search index).
    try:
        pipeline = [
            {
                "$vectorSearch": {
                    "index": "vector_index",
                    "path": "embedding",
                    "queryVector": query_vector,
                    "numCandidates": max(limit, RETRIEVAL_CANDIDATES) * 10,
                    "limit": max(limit, RETRIEVAL_CANDIDATES),
                    "filter": {"document_id": document_id},
                }
            },
            {
                "$project": {
                    "score": {"$meta": "vectorSearchScore"},
                    "text": 1,
                    "source": 1,
                    "document_id": 1,
                    "chunk_index": 1,
                    "chunk_length": 1,
                    "pii_redacted": 1,
                    "pii_types": 1,
                    "_id": 1,
                }
            },
        ]

        if score_threshold is not None:
            pipeline.append({"$match": {"score": {"$gte": score_threshold}}})

        results = list(collection.aggregate(pipeline))
        if results:
            return [SearchResult(doc, doc.get("score", 0.0)) for doc in results]
    except Exception:
        pass

    # Fall back to local cosine similarity (works on M0 free tier without index).
    return _vector_search_fallback(
        question, document_id, limit, score_threshold, query_vector
    )


def search_document(
    question: str,
    document_id: str,
    limit: int = 3,
    score_threshold: float | None = None,
):
    candidates = retrieve_candidates(
        question=question,
        document_id=document_id,
        limit=limit,
        score_threshold=score_threshold,
    )

    ranked_results = rerank_results(question, candidates)

    return [
        result
        for result, rerank_score in ranked_results[:limit]
    ]


if __name__ == "__main__":
    try:
        question = "Which database stores vectors for similarity search?"
        document_id = "sample"
        limit = 3
        score_threshold = 0.4

        candidates = retrieve_candidates(
            question=question,
            document_id=document_id,
            limit=limit,
            score_threshold=score_threshold,
        )

        print("\n========== RETRIEVAL RESULTS ==========")
        for rank, result in enumerate(candidates, start=1):
            print(
                "\nRank: {}\nScore: {:.4f}\nChunk: {}\nText: {}".format(
                    rank,
                    result.score,
                    result.payload.get("chunk_index"),
                    result.payload.get("text", ""),
                )
            )

    finally:
        from mongodb_db import client

        client.close()
