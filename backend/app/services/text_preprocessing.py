"""Text preprocessing, tokenization, stop-word filtering, and lemmatization.

Preserves technical acronyms, symbols (e.g., C++, C#, .NET, Node.js), and programming terms.
"""

import re
import unicodedata
from typing import List, Set

# Preserve technical terms and short programming language tokens during filtering/lemmatization
PROTECTED_TECH_TERMS: Set[str] = {
    "c",
    "r",
    "go",
    "c++",
    "c#",
    ".net",
    "ai",
    "ml",
    "dl",
    "nlp",
    "llm",
    "llms",
    "rag",
    "sql",
    "nosql",
    "css",
    "html",
    "js",
    "ts",
    "api",
    "apis",
    "rest",
    "grpc",
    "aws",
    "gcp",
    "ci/cd",
    "git",
    "oop",
    "etl",
    "bi",
    "ui",
    "ux",
    "qa",
    "ios",
    "orm",
    "jwt",
    "node.js",
    "next.js",
    "vue.js",
    "scikit-learn",
    "fastapi",
    "pytorch",
    "tensorflow",
    "postgresql",
    "mongodb",
    "mysql",
    "sqlite",
    "pandas",
    "numpy",
    "keras",
    "spacy",
    "nltk",
    "bert",
    "gpt",
}

DEFAULT_STOPWORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "for", "from",
    "has", "have", "had", "he", "her", "hers", "him", "his", "i", "if", "in", "into",
    "is", "it", "its", "me", "my", "no", "nor", "not", "of", "on", "or", "our", "ours",
    "she", "so", "such", "that", "the", "their", "theirs", "them", "then", "there",
    "these", "they", "this", "those", "through", "to", "too", "under", "up", "very",
    "was", "we", "were", "what", "when", "where", "which", "while", "who", "whom",
    "why", "will", "with", "would", "you", "your", "yours", "about", "above", "after",
    "again", "against", "all", "am", "any", "because", "before", "below", "between",
    "both", "but", "can", "could", "did", "do", "does", "doing", "down", "during",
    "each", "few", "further", "here", "how", "more", "most", "other", "out", "over",
    "own", "same", "should", "some", "than", "until", "using", "used", "use",
}


def _load_nltk_resources():
    """Load NLTK stopwords and WordNet lemmatizer if corpora are available locally."""
    stopwords_set = set(DEFAULT_STOPWORDS)
    lemmatizer = None
    try:
        import nltk  # noqa: F401
        from nltk.corpus import stopwords
        from nltk.stem import WordNetLemmatizer

        try:
            stopwords_set.update(stopwords.words("english"))
        except LookupError:
            pass

        try:
            wn = WordNetLemmatizer()
            # Probe wordnet availability without network download at request time
            wn.lemmatize("running")
            lemmatizer = wn
        except LookupError:
            lemmatizer = None
    except Exception:
        pass
    return stopwords_set, lemmatizer


_STOPWORDS, _LEMMATIZER = _load_nltk_resources()
# Ensure protected terms are never removed as stopwords (e.g., "c", "r", "go", "it" excluded carefully)
_EFFECTIVE_STOPWORDS = _STOPWORDS - PROTECTED_TECH_TERMS


_TOKEN_PATTERN = re.compile(
    r"(?:c\+\+|c#|f#|\.net|ci/cd|node\.js|next\.js|vue\.js|scikit-learn|"
    r"[a-zA-Z0-9]+(?:[._+/-][a-zA-Z0-9]+)*)",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    """Normalize unicode characters and collapse noisy whitespace while keeping line structure."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    # Replace common bullet symbols with spaces
    normalized = re.sub(r"[•●▪◦‣–—]", " ", normalized)
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def tokenize_technical(text: str) -> List[str]:
    """Tokenize text while preserving technical tokens such as C++, C#, Node.js, and Scikit-learn."""
    if not text:
        return []
    return _TOKEN_PATTERN.findall(text)


def _simple_lemmatize(token: str) -> str:
    """Deterministic fallback lemmatizer when WordNet corpus is unavailable."""
    if len(token) <= 3:
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith("ing") and len(token) > 5:
        stem = token[:-3]
        if len(stem) >= 2 and stem[-1] == stem[-2]:
            stem = stem[:-1]
        return stem
    if token.endswith("ed") and len(token) > 4:
        return token[:-2]
    if token.endswith("s") and not token.endswith(("ss", "us", "is", "js", "ts")):
        return token[:-1]
    return token


def preprocess_for_matching(text: str) -> str:
    """Preprocess resume or job description text into normalized tokens for TF-IDF vectorization.

    Preserves technical acronyms and programming language names while removing general stopwords
    and lemmatizing standard English words.
    """
    normalized = normalize_text(text)
    tokens = tokenize_technical(normalized)
    processed: List[str] = []

    for raw_token in tokens:
        lower = raw_token.lower().strip(".,;:!?()[]{}\"'")
        if not lower:
            continue
        # Keep protected technical terms intact
        if lower in PROTECTED_TECH_TERMS:
            processed.append(lower)
            continue
        # Remove pure digits unless meaningful version-like tokens
        if lower.isdigit():
            continue
        if lower in _EFFECTIVE_STOPWORDS:
            continue
        if len(lower) == 1 and lower not in {"c", "r"}:
            continue

        if _LEMMATIZER is not None:
            lemma = _LEMMATIZER.lemmatize(lower)
            if lemma == lower:
                lemma = _LEMMATIZER.lemmatize(lower, pos="v")
        else:
            lemma = _simple_lemmatize(lower)

        if lemma and lemma not in _EFFECTIVE_STOPWORDS:
            processed.append(lemma)

    return " ".join(processed)
