"""Configurable technical & professional skill taxonomy and boundary-safe extractor."""

import re
from typing import Dict, Iterable, List, Set, Tuple


# Configurable skill dictionary: Category -> {Canonical Skill Name: [aliases]}
SKILL_TAXONOMY: Dict[str, Dict[str, List[str]]] = {
    "Programming": {
        "Python": ["python", "python3"],
        "Java": ["java"],
        "C++": ["c++", "cpp"],
        "C": ["c programming", "c language"],
        "C#": ["c#", "csharp"],
        "JavaScript": ["javascript", "js", "ecmascript"],
        "TypeScript": ["typescript", "ts"],
        "SQL": ["sql", "t-sql", "pl/sql"],
        "Go": ["golang", "go language"],
        "Rust": ["rust"],
        "R": ["r programming", "r language", "rstudio"],
        "PHP": ["php"],
        "Ruby": ["ruby"],
        "Bash": ["bash", "shell scripting"],
    },
    "Machine Learning": {
        "Scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
        "TensorFlow": ["tensorflow", "tf"],
        "PyTorch": ["pytorch"],
        "Keras": ["keras"],
        "Regression": ["regression", "linear regression", "logistic regression"],
        "Classification": ["classification"],
        "Clustering": ["clustering", "k-means"],
        "Deep Learning": ["deep learning", "neural networks", "cnn", "rnn"],
        "XGBoost": ["xgboost"],
        "Pandas": ["pandas"],
        "NumPy": ["numpy"],
        "Matplotlib": ["matplotlib"],
        "Seaborn": ["seaborn"],
        "Computer Vision": ["computer vision", "opencv"],
        "MLflow": ["mlflow"],
    },
    "AI and NLP": {
        "NLP": ["nlp", "natural language processing"],
        "LLM": ["llm", "llms", "large language model", "large language models"],
        "RAG": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
        "Transformers": ["transformers", "huggingface transformers", "hugging face"],
        "Prompt Engineering": ["prompt engineering"],
        "LangChain": ["langchain"],
        "spaCy": ["spacy"],
        "NLTK": ["nltk"],
        "BERT": ["bert"],
        "Embeddings": ["embeddings", "word embeddings", "sentence transformers"],
        "Vector Databases": ["vector database", "vector databases", "pinecone", "faiss", "chromadb"],
    },
    "Web Development": {
        "HTML": ["html", "html5"],
        "CSS": ["css", "css3"],
        "React": ["react", "reactjs", "react.js"],
        "Next.js": ["next.js", "nextjs"],
        "Angular": ["angular"],
        "Vue": ["vue", "vue.js", "vuejs"],
        "Node.js": ["node.js", "nodejs"],
        "Express": ["express", "express.js", "expressjs"],
        "FastAPI": ["fastapi"],
        "Django": ["django"],
        "Flask": ["flask"],
        "REST API": ["rest api", "restful api", "rest apis", "restful"],
        "GraphQL": ["graphql"],
        "Bootstrap": ["bootstrap"],
        "Tailwind CSS": ["tailwind", "tailwind css"],
    },
    "Databases": {
        "MySQL": ["mysql"],
        "PostgreSQL": ["postgresql", "postgres"],
        "MongoDB": ["mongodb", "mongo"],
        "SQLite": ["sqlite"],
        "Redis": ["redis"],
        "Elasticsearch": ["elasticsearch"],
        "Oracle": ["oracle db", "oracle database"],
    },
    "DevOps & Cloud": {
        "Git": ["git"],
        "GitHub": ["github"],
        "GitLab": ["gitlab"],
        "Docker": ["docker", "dockerfile"],
        "Kubernetes": ["kubernetes", "k8s"],
        "Linux": ["linux", "ubuntu"],
        "AWS": ["aws", "amazon web services"],
        "Azure": ["azure", "microsoft azure"],
        "GCP": ["gcp", "google cloud", "google cloud platform"],
        "CI/CD": ["ci/cd", "cicd", "github actions", "jenkins"],
        "Terraform": ["terraform"],
        "Nginx": ["nginx"],
    },
    "Data & Testing": {
        "Pytest": ["pytest"],
        "Unit Testing": ["unit testing", "unittest", "tdd"],
        "Apache Spark": ["apache spark", "pyspark", "spark"],
        "Power BI": ["power bi", "powerbi"],
        "Tableau": ["tableau"],
        "Excel": ["excel", "microsoft excel"],
        "ETL": ["etl"],
        "Agile": ["agile", "scrum"],
        "Microservices": ["microservices", "microservice"],
    },
}


def _compile_alias_pattern(alias: str) -> re.Pattern:
    """Compile a boundary-aware regex pattern that handles symbols like C++, C#, .NET, Node.js."""
    escaped = re.escape(alias.lower())
    return re.compile(rf"(?<![a-z0-9_]){escaped}(?![a-z0-9_])", re.IGNORECASE)


class SkillExtractor:
    """Extracts and normalizes technical skills from text using a configurable taxonomy."""

    def __init__(self, taxonomy: Dict[str, Dict[str, List[str]]] | None = None):
        self.taxonomy = taxonomy or SKILL_TAXONOMY
        self._compiled: List[Tuple[str, str, List[re.Pattern]]] = []
        self._alias_to_canonical: Dict[str, str] = {}

        for category, skills_map in self.taxonomy.items():
            for canonical, aliases in skills_map.items():
                all_aliases = [canonical] + list(aliases)
                patterns = [_compile_alias_pattern(alias) for alias in all_aliases]
                self._compiled.append((category, canonical, patterns))
                for alias in all_aliases:
                    self._alias_to_canonical[alias.lower()] = canonical

    def canonicalize(self, skill_name: str) -> str:
        """Map a skill alias (e.g., 'sklearn', 'postgres') to its canonical display name."""
        cleaned = skill_name.strip()
        if not cleaned:
            return ""
        return self._alias_to_canonical.get(cleaned.lower(), cleaned)

    def extract(self, text: str) -> Tuple[List[str], Dict[str, List[str]]]:
        """Extract canonical skills present in text, returning a flat list and categorized map."""
        if not text or not text.strip():
            return [], {}

        flat_skills: List[str] = []
        categorized: Dict[str, List[str]] = {}
        seen: Set[str] = set()

        for category, canonical, patterns in self._compiled:
            if any(pattern.search(text) for pattern in patterns):
                if canonical not in seen:
                    seen.add(canonical)
                    flat_skills.append(canonical)
                    categorized.setdefault(category, []).append(canonical)

        return flat_skills, categorized

    def text_contains_skill(self, text: str, candidate_skills: Iterable[str], target_skill: str) -> bool:
        """Check whether a target skill (canonical or custom) is present in candidate skills or text."""
        canonical_target = self.canonicalize(target_skill)
        candidate_lower = {self.canonicalize(s).lower() for s in candidate_skills}
        if canonical_target.lower() in candidate_lower or target_skill.strip().lower() in candidate_lower:
            return True

        # Also check aliases if canonical is in taxonomy
        for _category, canonical, patterns in self._compiled:
            if canonical.lower() == canonical_target.lower():
                return any(pattern.search(text) for pattern in patterns)

        # Fallback boundary match for custom user-entered skills not in taxonomy
        if target_skill.strip() and text:
            return bool(_compile_alias_pattern(target_skill.strip()).search(text))
        return False


_default_extractor = SkillExtractor()


def get_skill_extractor() -> SkillExtractor:
    """Return shared SkillExtractor instance."""
    return _default_extractor
