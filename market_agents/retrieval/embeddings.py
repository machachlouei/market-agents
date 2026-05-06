from sentence_transformers import SentenceTransformer


class EmbeddingModel:
    """Local embedding model via sentence-transformers. No API call required."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self._model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of texts. Returns a list of float vectors."""
        embeddings = self._model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()
