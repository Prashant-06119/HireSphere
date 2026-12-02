"""Optional Sentence-Transformers semantic similarity helper."""

from typing import Optional


class SemanticMatcher:
    """Optional semantic similarity scorer using sentence-transformers when installed."""

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._checked = False
        self._available = False

    def is_available(self) -> bool:
        """Check whether sentence_transformers is installed in the environment."""
        if not self._checked:
            self._checked = True
            try:
                import sentence_transformers  # noqa: F401

                self._available = True
            except ImportError:
                self._available = False
        return self._available

    def compute_similarity(self, resume_text: str, job_text: str) -> Optional[float]:
        """Compute semantic cosine similarity (0-100) if sentence-transformers is available."""
        if not self.is_available() or not resume_text.strip() or not job_text.strip():
            return None
        from sentence_transformers import SentenceTransformer, util

        if self._model is None:
            self._model = SentenceTransformer(self.model_name)
        embeddings = self._model.encode([resume_text, job_text], normalize_embeddings=True)
        sim = float(util.cos_sim(embeddings[0], embeddings[1]).item())
        return round(max(0.0, min(1.0, sim)) * 100.0, 2)
