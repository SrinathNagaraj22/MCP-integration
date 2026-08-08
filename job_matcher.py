import os
import re
import json
import chromadb

from dotenv import load_dotenv
from openai import OpenAI


# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

chroma_client = chromadb.PersistentClient(
    path="chroma_db"
)

collection = chroma_client.get_or_create_collection(
    name="resume_collection"
)


# ============================================================
# SKILLS DATABASE
# ============================================================

SKILLS = [
    "Python",
    "Java",
    "JavaScript",
    "C++",
    "C#",
    "SQL",
    "HTML",
    "CSS",
    "React",
    "Node.js",
    "Spring Boot",
    "Selenium",
    "Selenium WebDriver",
    "TestNG",
    "Maven",
    "Jenkins",
    "Docker",
    "Kubernetes",
    "AWS",
    "Azure",
    "GCP",
    "MongoDB",
    "MySQL",
    "PostgreSQL",
    "Git",
    "SVN",
    "REST API",
    "Manual Testing",
    "Automation Testing",
    "Agile",
    "Scrum",
    "Machine Learning",
    "Deep Learning",
    "TensorFlow",
    "PyTorch",
    "Pandas",
    "NumPy"
]


# ============================================================
# EMBEDDING
# ============================================================

def generate_embedding(text):

    response = client.embeddings.create(
        model="openai/text-embedding-3-small",
        input=text
    )

    return response.data[0].embedding


# ============================================================
# EXTRACT SKILLS FROM JD
# ============================================================

def extract_jd_skills(job_description):

    found_skills = []

    jd_lower = job_description.lower()

    for skill in SKILLS:

        if skill.lower() in jd_lower:

            found_skills.append(skill)

    return found_skills


# ============================================================
# EXTRACT EXPERIENCE REQUIREMENT
# ============================================================

def extract_required_experience(job_description):

    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+\s*years?",
        r"(\d+(?:\.\d+)?)\s*years?"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            job_description,
            re.IGNORECASE
        )

        if match:

            return float(match.group(1))

    return 0


# ============================================================
# DETECT MUST-HAVE SKILLS
# ============================================================

def extract_must_have_skills(job_description):

    jd_lower = job_description.lower()

    must_have_skills = []

    # Look at sentences containing must-have indicators
    sentences = re.split(
        r"[.!?\n]",
        job_description
    )

    for sentence in sentences:

        sentence_lower = sentence.lower()

        is_must_have = any(
            keyword in sentence_lower
            for keyword in [
                "required",
                "must have",
                "must-have",
                "mandatory",
                "essential",
                "required skills"
            ]
        )

        if is_must_have:

            for skill in SKILLS:

                if skill.lower() in sentence_lower:

                    if skill not in must_have_skills:

                        must_have_skills.append(skill)

    # If no explicit must-have skills are detected,
    # treat the extracted JD skills as important skills.

    if not must_have_skills:

        must_have_skills = extract_jd_skills(
            job_description
        )

    return must_have_skills


# ============================================================
# SEARCH CHROMADB
# ============================================================

def search_resumes(
    job_description,
    top_k=50
):

    print("\nGenerating job description embedding...")

    job_embedding = generate_embedding(
        job_description
    )

    print("Searching resume database...")

    results = collection.query(
        query_embeddings=[job_embedding],
        n_results=top_k
    )

    return results


# ============================================================
# GROUP CHUNKS BY RESUME
# ============================================================

def group_by_candidate(results):

    candidates = {}

    documents = results["documents"][0]

    metadatas = results["metadatas"][0]

    distances = results["distances"][0]

    for index in range(len(documents)):

        metadata = metadatas[index]

        candidate_name = metadata.get(
            "candidate_name",
            "Unknown"
        )

        resume_path = metadata.get(
            "resume_path",
            "Unknown"
        )

        candidate_key = resume_path

        if candidate_key not in candidates:

            candidates[candidate_key] = {

                "candidate_name":
                    candidate_name,

                "resume_path":
                    resume_path,

                "chunks": [],

                "distances": [],

                "sections": [],

                "metadata":
                    metadata
            }

        candidates[candidate_key]["chunks"].append(
            documents[index]
        )

        candidates[candidate_key]["distances"].append(
            distances[index]
        )

        candidates[candidate_key]["sections"].append(
            metadata.get(
                "section",
                "Unknown"
            )
        )

    return candidates


# ============================================================
# KEYWORD SEARCH SCORE
# ============================================================

def calculate_keyword_score(
    job_description,
    resume_skills
):

    jd_lower = job_description.lower()

    resume_lower = resume_skills.lower()

    matched = 0

    total = 0

    jd_skills = extract_jd_skills(
        job_description
    )

    for skill in jd_skills:

        total += 1

        if skill.lower() in resume_lower:

            matched += 1

    if total == 0:

        return 100

    return (
        matched / total
    ) * 100


# ============================================================
# GET MATCHED SKILLS
# ============================================================

def get_matched_skills(
    job_description,
    resume_skills
):

    jd_skills = extract_jd_skills(
        job_description
    )

    resume_lower = resume_skills.lower()

    matched = []

    for skill in jd_skills:

        if skill.lower() in resume_lower:

            matched.append(skill)

    return matched


# ============================================================
# SEMANTIC SCORE
# ============================================================

def calculate_semantic_score(
    distances
):

    if not distances:

        return 0

    # Use the best matching chunk.

    best_distance = min(
        distances
    )

    score = (
        100 /
        (1 + best_distance)
    )

    return min(
        score,
        100
    )


# ============================================================
# EXPERIENCE SCORE
# ============================================================

def calculate_experience_score(
    candidate_experience,
    required_experience
):

    if required_experience <= 0:

        return 100

    if candidate_experience >= required_experience:

        return 100

    score = (
        candidate_experience /
        required_experience
    ) * 100

    return min(
        score,
        100
    )


# ============================================================
# MUST-HAVE CHECK
# ============================================================

def check_must_have_requirements(
    must_have_skills,
    matched_skills,
    candidate_experience,
    required_experience
):

    missing_skills = []

    for skill in must_have_skills:

        if skill not in matched_skills:

            missing_skills.append(
                skill
            )

    experience_ok = (
        candidate_experience >=
        required_experience
    )

    skills_ok = (
        len(missing_skills) == 0
    )

    return (
        skills_ok and experience_ok,
        missing_skills,
        experience_ok
    )


# ============================================================
# FINAL SCORE
# ============================================================

def calculate_final_score(
    semantic_score,
    keyword_score,
    experience_score
):

    # Hybrid ranking:
    #
    # Semantic similarity = 50%
    # Keyword skill match = 30%
    # Experience = 20%

    score = (
        semantic_score * 0.50
        +
        keyword_score * 0.30
        +
        experience_score * 0.20
    )

    return round(
        min(score, 100),
        2
    )


# ============================================================
# REASONING
# ============================================================

def generate_reasoning(
    matched_skills,
    missing_skills,
    candidate_experience,
    required_experience,
    matched_sections
):

    reasons = []

    if matched_skills:

        reasons.append(
            "Matched skills: "
            +
            ", ".join(matched_skills)
        )

    if missing_skills:

        reasons.append(
            "Missing required skills: "
            +
            ", ".join(missing_skills)
        )

    if required_experience > 0:

        if candidate_experience >= required_experience:

            reasons.append(
                f"Candidate has "
                f"{candidate_experience} years "
                f"of experience and meets the "
                f"{required_experience}+ years requirement."
            )

        else:

            reasons.append(
                f"Candidate has only "
                f"{candidate_experience} years "
                f"of experience compared with "
                f"the required "
                f"{required_experience}+ years."
            )

    if matched_sections:

        reasons.append(
            "Relevant sections: "
            +
            ", ".join(matched_sections)
        )

    return " ".join(reasons)


# ============================================================
# BUILD CANDIDATE MATCHES
# ============================================================

def build_matches(
    job_description,
    candidates
):

    required_skills = extract_jd_skills(
        job_description
    )

    must_have_skills = extract_must_have_skills(
        job_description
    )

    required_experience = extract_required_experience(
        job_description
    )

    matches = []

    for candidate in candidates.values():

        metadata = candidate["metadata"]

        candidate_experience = float(
            metadata.get(
                "experience_years",
                0
            )
        )

        resume_skills = metadata.get(
            "skills",
            ""
        )

        semantic_score = (
            calculate_semantic_score(
                candidate["distances"]
            )
        )

        keyword_score = (
            calculate_keyword_score(
                job_description,
                resume_skills
            )
        )

        experience_score = (
            calculate_experience_score(
                candidate_experience,
                required_experience
            )
        )

        matched_skills = (
            get_matched_skills(
                job_description,
                resume_skills
            )
        )

        (
            passes_requirements,
            missing_skills,
            experience_ok
        ) = check_must_have_requirements(
            must_have_skills,
            matched_skills,
            candidate_experience,
            required_experience
        )

        final_score = calculate_final_score(
            semantic_score,
            keyword_score,
            experience_score
        )

        # Strong penalty when mandatory
        # requirements are not satisfied.

        if not passes_requirements:

            final_score *= 0.70

            final_score = round(
                final_score,
                2
            )

        relevant_sections = list(
            dict.fromkeys(
                candidate["sections"]
            )
        )

        reasoning = generate_reasoning(
            matched_skills,
            missing_skills,
            candidate_experience,
            required_experience,
            relevant_sections
        )

        matches.append({

            "candidate_name":
                candidate["candidate_name"],

            "resume_path":
                candidate["resume_path"],

            "match_score":
                final_score,

            "matched_skills":
                matched_skills,

            "missing_must_have_skills":
                missing_skills,

            "experience_years":
                candidate_experience,

            "required_experience":
                required_experience,

            "must_have_requirements_met":
                passes_requirements,

            "relevant_excerpts":
                candidate["chunks"][:3],

            "matched_sections":
                relevant_sections,

            "reasoning":
                reasoning
        })

    # Rank highest score first.

    matches.sort(
        key=lambda x:
        x["match_score"],
        reverse=True
    )

    return matches[:10]


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    print("\n======================================")
    print("       RESUME JOB MATCHER")
    print("======================================")

    job_description = input(
        "\nPaste the Job Description:\n\n"
    )

    results = search_resumes(
        job_description,
        top_k=50
    )

    candidates = group_by_candidate(
        results
    )

    final_matches = build_matches(
        job_description,
        candidates
    )

    output = {

        "job_description":
            job_description,

        "top_matches":
            final_matches
    }

    print("\n======================================")
    print("       FINAL MATCH RESULTS")
    print("======================================\n")

    print(
        json.dumps(
            output,
            indent=2,
            ensure_ascii=False
        )
    )

    print("\n======================================")
    print(
        "Unique candidates retrieved:",
        len(final_matches)
    )

    print("======================================")