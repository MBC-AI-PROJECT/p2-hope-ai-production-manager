"""Offline dense retrieval over the already verified policy corpus."""
from threading import Lock

MODEL_ID = "BAAI/bge-m3"
MODEL_REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
DIMENSION = 1024
DEMO_THRESHOLD = 0.50


class SearchUnavailable(RuntimeError):
    pass


def load_model():
    from huggingface_hub import snapshot_download
    from pathlib import Path
    from sentence_transformers import SentenceTransformer

    path = Path(snapshot_download(MODEL_ID, revision=MODEL_REVISION, local_files_only=True))
    if path.name != MODEL_REVISION:
        raise SearchUnavailable("Unexpected model revision")
    return SentenceTransformer(str(path), device="cpu", local_files_only=True, trust_remote_code=False)


class SearchEngine:
    def __init__(self, model_loader=load_model):
        self._load = model_loader
        self._lock = Lock()
        self._model = None
        self._fingerprint = None
        self._index = None

    def rank(self, query, documents):
        if not documents:
            return []
        ordered = sorted(documents, key=lambda doc: doc.chunk_id)
        fingerprint = (MODEL_REVISION, tuple((doc.chunk_id, doc.source_hash, doc.text_hash) for doc in ordered))
        with self._lock:
            try:
                import faiss
                import numpy as np

                if self._model is None:
                    self._model = self._load()
                model = self._model
                if model is None:
                    raise SearchUnavailable("Local embedding model unavailable")

                def vectors(texts):
                    matrix = np.ascontiguousarray(model.encode(
                        texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False),
                        dtype=np.float32)
                    if (matrix.shape != (len(texts), DIMENSION) or not np.isfinite(matrix).all()
                            or not np.allclose(np.linalg.norm(matrix, axis=1), 1, atol=1e-4)):
                        raise SearchUnavailable("Invalid embedding vectors")
                    return matrix

                index = self._index
                if index is None or fingerprint != self._fingerprint:
                    index = faiss.IndexFlatIP(DIMENSION)
                    index.add(vectors([doc.text for doc in ordered]))
                    self._index, self._fingerprint = index, fingerprint
                scores, indexes = index.search(vectors([query]), len(ordered))
            except Exception:
                raise SearchUnavailable("Local embedding or search unavailable") from None

        ranked = [(ordered[int(index)], round(min(1.0, max(-1.0, float(score))), 6))
                  for index, score in zip(indexes[0], scores[0], strict=True)]
        return sorted(ranked, key=lambda pair: (-pair[1], pair[0].chunk_id))
