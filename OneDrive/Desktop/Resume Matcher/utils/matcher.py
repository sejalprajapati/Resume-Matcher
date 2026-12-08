
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


SKILLS = [
    "python", "java", "c++", "c", "javascript",
    "typescript", "html", "css", "react", "angular",
    "node.js", "flask", "django", "fastapi",
    "machine learning", "deep learning",
    "artificial intelligence", "nlp",
    "data science", "data analytics",
    "sql", "mysql", "postgresql", "mongodb",
    "aws", "azure", "docker", "kubernetes",
    "git", "github", "linux",
    "excel", "power bi", "tableau",
    "pandas", "numpy", "scikit-learn",
    "tensorflow", "pytorch",
    "rest api", "api development",
    "communication", "problem solving",
    "leadership", "teamwork"
]


_model = None
_model_attempted = False


def get_model():
    global _model, _model_attempted

    if not _model_attempted:
        _model_attempted = True

        try:
            from sentence_transformers import SentenceTransformer

            _model = SentenceTransformer(
                "all-MiniLM-L6-v2"
            )

        except Exception as error:
            print("Transformer unavailable:", error)
            _model = None

    return _model


def clean_text(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9+#.\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_skills(text):
    text = clean_text(text)
    found = []

    for skill in SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"

        if re.search(pattern, text):
            found.append(skill)

    return sorted(set(found))


def semantic_similarity(resume, job_description):
    model = get_model()

    if model is not None:
        try:
            embeddings = model.encode(
                [resume, job_description],
                normalize_embeddings=True
            )

            similarity = float(
                embeddings[0] @ embeddings[1]
            )

            return max(0, min(100, similarity * 100))

        except Exception as error:
            print("Semantic matching fallback:", error)

    vectorizer = TfidfVectorizer(
        stop_words="english",
        ngram_range=(1, 2)
    )

    vectors = vectorizer.fit_transform(
        [resume, job_description]
    )

    score = cosine_similarity(
        vectors[0:1], vectors[1:2]
    )[0][0]

    return float(score * 100)


def extract_required_experience(job_description):
    patterns = [
        r"(\d+(?:\.\d+)?)\+?\s*years?\s+(?:of\s+)?experience",
        r"minimum\s+(?:of\s+)?(\d+(?:\.\d+)?)\s*years?"
    ]

    for pattern in patterns:
        match = re.search(
            pattern, job_description, re.IGNORECASE
        )

        if match:
            return float(match.group(1))

    return None


def calculate_match(resume, job_description, experience=0):
    resume_clean = clean_text(resume)
    job_clean = clean_text(job_description)

    resume_skills = extract_skills(resume_clean)
    required_skills = extract_skills(job_clean)

    matched_skills = sorted(
        set(resume_skills) & set(required_skills)
    )

    missing_skills = sorted(
        set(required_skills) - set(resume_skills)
    )

    if required_skills:
        skill_score = (
            len(matched_skills) / len(required_skills)
        ) * 100
    else:
        skill_score = 50.0

    semantic_score = semantic_similarity(
        resume_clean, job_clean
    )

    required_experience = extract_required_experience(
        job_description
    )

    if required_experience is not None:
        experience_score = min(
            100,
            (experience / required_experience) * 100
        ) if required_experience > 0 else 100

        final_score = (
            semantic_score * 0.50
            + skill_score * 0.30
            + experience_score * 0.20
        )

    else:
        experience_score = None

        final_score = (
            semantic_score * 0.65
            + skill_score * 0.35
        )

    return {
        "match_score": round(final_score, 2),
        "semantic_score": round(semantic_score, 2),
        "skill_score": round(skill_score, 2),
        "experience_score": (
            round(experience_score, 2)
            if experience_score is not None else None
        ),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "required_skills": required_skills,
        "resume_skills": resume_skills
    }
