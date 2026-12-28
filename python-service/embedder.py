import os
import hashlib
import json
import urllib.request
from threading import Lock

HF_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
HF_API_URL = f"https://api-inference.huggingface.co/models/{HF_MODEL}"

_embedding_cache = {}
_cache_lock = Lock()
_local_model = None
_local_model_lock = Lock()

MAX_CACHE_SIZE = 5000


def _cache_key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _get_cached_embedding(text: str):
    with _cache_lock:
        return _embedding_cache.get(_cache_key(text))


def _set_cached_embedding(text: str, vector: list[float]) -> None:
    with _cache_lock:
        if len(_embedding_cache) >= MAX_CACHE_SIZE:
            _embedding_cache.pop(next(iter(_embedding_cache)))
        _embedding_cache[_cache_key(text)] = vector


def _get_local_model():
    """Lazy-load a local SentenceTransformer model as HF API fallback."""
    global _local_model
    if _local_model is None:
        with _local_model_lock:
            if _local_model is None:
                from sentence_transformers import SentenceTransformer
                _local_model = SentenceTransformer(HF_MODEL)
    return _local_model


def _try_hf_api(text: str) -> list[float] | None:
    """Try to get embedding from Hugging Face Inference API. Returns None on failure."""
    api_key = os.getenv("HF_API_KEY")
    headers = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = json.dumps({"inputs": text}).encode("utf-8")
    req = urllib.request.Request(
        HF_API_URL,
        data=payload,
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read()
            data = json.loads(body)
    except Exception:
        return None

    if isinstance(data, dict) and "error" in data:
        return None

    if isinstance(data, list) and data and isinstance(data[0], list):
        return [float(v) for v in data[0]]

    return None


def generate_embedding(text: str) -> list[float]:
    """Get a 384-dim embedding.

    Tries Hugging Face Inference API first. If unreachable, falls back to a
    local SentenceTransformer model. If both fail, returns a zero vector.
    """
    cached = _get_cached_embedding(text)
    if cached is not None:
        return cached

    # Try HF API first
    vector = _try_hf_api(text)
    if vector is not None:
        _set_cached_embedding(text, vector)
        return vector

    # Fall back to local model
    try:
        model = _get_local_model()
        vector = model.encode(text).tolist()
        _set_cached_embedding(text, vector)
        return vector
    except Exception:
        pass

    # Last resort: zero vector (degraded retrieval quality, but service stays up)
    zero_vector = [0.0] * 384
    _set_cached_embedding(text, zero_vector)
    return zero_vector


if __name__ == "__main__":
    sample_text = "FastAPI uses Python type hints to validate request data."
    vector = generate_embedding(sample_text)
    print("Vector dimensions:", len(vector))
    print("First five values:", vector[:5])
