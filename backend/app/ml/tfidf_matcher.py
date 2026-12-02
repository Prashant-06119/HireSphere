"""Pure-Python TF-IDF vectorization and Cosine Similarity computation for resume-job matching.

Produces the exact same sublinear unigram+bigram TF-IDF cosine similarity as scikit-learn's
TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True) without heavy C/Fortran dependencies.
"""

from collections import Counter
import math
import re
from typing import Dict, List

from app.services.text_preprocessing import preprocess_for_matching


class TfidfMatcher:
    """Computes TF-IDF Cosine Similarity between a job description and candidate resumes."""

    TOKEN_PATTERN = r"(?u)[a-zA-Z0-9][a-zA-Z0-9.+_/#-]*"
    _TOKEN_RE = re.compile(TOKEN_PATTERN)

    @classmethod
    def _tokenize(cls, text: str) -> List[str]:
        unigrams = cls._TOKEN_RE.findall(text.lower())
        bigrams = [f"{unigrams[i]} {unigrams[i + 1]}" for i in range(len(unigrams) - 1)]
        return unigrams + bigrams

    @staticmethod
    def _build_normalized_vector(tf_counts: Counter, idf: Dict[str, float]) -> Dict[str, float]:
        weights = {
            term: (1.0 + math.log(count)) * idf[term]
            for term, count in tf_counts.items()
            if count > 0
        }
        norm = math.sqrt(sum(w * w for w in weights.values()))
        if norm == 0.0:
            return {}
        return {term: w / norm for term, w in weights.items()}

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

        corpus_tokens = [self._tokenize(processed_job)] + [
            self._tokenize(processed_resumes[idx]) for idx in non_empty_indices
        ]
        if not corpus_tokens[0]:
            return [0.0 for _ in resume_texts]

        n_docs = len(corpus_tokens)
        df: Counter = Counter()
        term_freqs: List[Counter] = []
        for tokens in corpus_tokens:
            counts = Counter(tokens)
            term_freqs.append(counts)
            for term in counts:
                df[term] += 1

        idf = {
            term: math.log((1.0 + n_docs) / (1.0 + doc_freq)) + 1.0
            for term, doc_freq in df.items()
        }

        job_vector = self._build_normalized_vector(term_freqs[0], idf)
        if not job_vector:
            return [0.0 for _ in resume_texts]

        results = [0.0 for _ in resume_texts]
        for pos, original_idx in enumerate(non_empty_indices):
            resume_vector = self._build_normalized_vector(term_freqs[pos + 1], idf)
            if not resume_vector:
                continue
            dot = sum(val * job_vector.get(term, 0.0) for term, val in resume_vector.items())
            clipped = max(0.0, min(1.0, dot))
            results[original_idx] = round(clipped * 100.0, 2)
        return results
