import os

USE_RERANKER = os.getenv("USE_RERANKER", "false").lower() == "true"


def _get_score(item):
    """Extract score from a (result, score) tuple or a SearchResult object."""
    if isinstance(item, tuple):
        return float(item[1]) if item[1] is not None else 0.0
    return float(item.score) if item.score is not None else 0.0


def rerank_results(question: str, results: list):
    """Return results sorted by their existing score.

    Local cross-encoder reranking is disabled on the free tier to avoid
    loading PyTorch (~400 MB). Results are sorted by their retrieval score.
    """
    if not results:
        return []

    ranked = sorted(
        results,
        key=_get_score,
        reverse=True,
    )

    return [(r, _get_score(r)) for r in ranked]
