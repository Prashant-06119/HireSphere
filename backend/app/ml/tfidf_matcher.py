"""TF-IDF vectorization and Cosine Similarity computation for resume-job matching."""

from typing import List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.services.text_preprocessing import preprocess_for_matching


class TfidfMatcher:
    """Computes TF-IDF Cosine Similarity between a job description and candidate resumes."""

    TOKEN_PATTERN = r"(?u)[a-zA-Z0-9][a-zA-Z0-9.+_/#-]*"

    def compute_similarity(self, resume_text: str, job_text: str) -> float:
        """Return cosine similarity percentage (0.0 - 100.0) between one resume and one job."""
        scores = self.compute_batch_similarities([resume_text], job_text)
        return scores[0] if scores else 0.0

    def compute_batch_similarities(self, resume_texts: List[str], job_text: str) -> List[float]:
        """Compute TF-IDF cosine similarity percentages (0.0 - 100.0) for a batch of resumes."""
        if not resume_texts:
            return []

        processed_job = preprocess_for_matching(job_text or "")
        if not processed_job:
            return [0.0 for _ in resume_texts]

        processed_resumes = [preprocess_for_matching(text or "") for text in resume_texts]
        non_empty_indices = [idx for idx, doc in enumerate(processed_resumes) if doc]
        if not non_empty_indices:
            return [0.0 for _ in resume_texts]

        corpus = [processed_job] + [processed_resumes[idx] for idx in non_empty_indices]
        vectorizer = TfidfVectorizer(
            token_pattern=self.TOKEN_PATTERN,
            lowercase=True,
            ngram_range=(1, 2),
            sublinear_tf=True,
        )

        try:
            tfidf_matrix = vectorizer.fit_transform(corpus)
        except ValueError:
            return [0.0 for _ in resume_texts]

        job_vector = tfidf_matrix[0:1]
        if np.linalg.norm(job_vector.toarray()) == 0.0:
            return [0.0 for _ in resume_texts]

        resume_vectors = tfidf_matrix[1:]
        similarities = cosine_similarity(resume_vectors, job_vector).flatten()

        results = [0.0 for _ in resume_texts]
        for pos, original_idx in enumerate(non_empty_indices):
            score = float(np.clip(similarities[pos], 0.0, 1.0)) * 100.0
            results[original_idx] = round(score, 2)
        return results
