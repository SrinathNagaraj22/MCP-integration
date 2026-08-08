import os
import re
import shutil
from pathlib import Path

import fitz
import chromadb
from dotenv import load_dotenv
from openai import OpenAI


# ============================================================
# CONFIGURATION
# ============================================================

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

if not OPENROUTER_API_KEY:
    raise ValueError(
        "OPENROUTER_API_KEY not found. Please check your .env file."
    )

client = OpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1"
)

PROJECT_DIR = Path(__file__).parent
RESUME_DIR = PROJECT_DIR / "Resume"
CHROMA_DIR = PROJECT_DIR / "chroma_db"

COLLECTION_NAME = "resume_collection"

EMBEDDING_MODEL = "openai/text-embedding-3-small"


# ============================================================
# PDF TEXT EXTRACTION
# ============================================================

def extract_text_from_pdf(pdf_path):

    document = fitz.open(pdf_path)

    pages = []

    for page in document:
        pages.append(page.get_text())

    document.close()

    return "\n".join(pages)


# ============================================================
# SECTION DETECTION
# ============================================================

SECTION_NAMES = [
    "summary",
    "professional summary",
    "objective",
    "introduction",
    "executive digest",
    "career scan",
    "experience",
    "work experience",
    "professional experience",
    "education",
    "academia",
    "skills",
    "skill set",
    "technical skills",
    "projects",
    "projects handled",
    "certifications"
]


def detect_sections(text):

    lines = text.splitlines()

    sections = []

    current_section = "Introduction"
    current_text = []

    for line in lines:

        clean_line = line.strip()

        if not clean_line:
            continue

        normalized = clean_line.lower().strip(": ")

        matched_section = None

        for section in SECTION_NAMES:

            if normalized == section:
                matched_section = section.title()
                break

        if matched_section:

            if current_text:

                sections.append({
                    "section": current_section,
                    "text": " ".join(current_text)
                })

            current_section = matched_section
            current_text = []

        else:

            current_text.append(clean_line)

    if current_text:

        sections.append({
            "section": current_section,
            "text": " ".join(current_text)
        })

    return sections


# ============================================================
# METADATA EXTRACTION
# ============================================================

KNOWN_SKILLS = [
    "Java",
    "Python",
    "JavaScript",
    "TypeScript",
    "C++",
    "C#",
    "React",
    "Node.js",
    "Express",
    "Spring Boot",
    "Spring",
    "Hibernate",
    "JPA",
    "SQL",
    "MySQL",
    "PostgreSQL",
    "MongoDB",
    "AWS",
    "Azure",
    "Docker",
    "Kubernetes",
    "Terraform",
    "Jenkins",
    "Git",
    "GitHub Actions",
    "Selenium",
    "Selenium WebDriver",
    "TestNG",
    "Maven",
    "PyTest",
    "Postman",
    "API Testing",
    "Manual Testing",
    "Automation Testing",
    "Regression Testing",
    "Agile",
    "Scrum",
    "Kafka",
    "Redis",
    "Spark",
    "Airflow",
    "Machine Learning",
    "TensorFlow",
    "PyTorch",
    "Pandas",
    "Power BI",
    "Excel",
    "Tableau",
    "Linux",
    "REST API",
    "Microservices",
    "Data Structures",
    "Algorithms"
]


def extract_name(text, pdf_path):

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    # Usually the first meaningful line is the candidate name.
    if lines:

        first_line = lines[0]

        if len(first_line) < 60 and not any(
            keyword in first_line.lower()
            for keyword in [
                "resume",
                "curriculum",
                "email",
                "phone",
                "mobile"
            ]
        ):
            return first_line

    # Fallback to filename
    name = pdf_path.stem

    name = re.sub(r"^\d+_", "", name)
    name = name.replace("_", " ")

    return name


def extract_skills(text):

    text_lower = text.lower()

    found = []

    for skill in KNOWN_SKILLS:

        if skill.lower() in text_lower:

            found.append(skill)

    return found


def extract_experience(text):

    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s*(?:of)?\s*experience",
        r"experience\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*years?",
        r"(\d+(?:\.\d+)?)\s*years?\s*experience"
    ]

    values = []

    for pattern in patterns:

        matches = re.findall(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        for match in matches:

            try:
                values.append(float(match))
            except:
                pass

    if values:

        return max(values)

    return 0.0


def extract_education(text):

    education_keywords = [
        "B.E",
        "B.Tech",
        "Bachelor",
        "B.Sc",
        "BCA",
        "M.E",
        "M.Tech",
        "Master",
        "M.Sc",
        "MCA",
        "MBA",
        "M.Tech"
    ]

    education = []

    for line in text.splitlines():

        clean = line.strip()

        if not clean:
            continue

        if any(
            keyword.lower() in clean.lower()
            for keyword in education_keywords
        ):

            education.append(clean)

    return education[:5]


def extract_metadata(text, pdf_path):

    return {

        "candidate_name": extract_name(
            text,
            pdf_path
        ),

        "skills": extract_skills(text),

        "experience_years": extract_experience(
            text
        ),

        "education": extract_education(
            text
        ),

        "resume_path": str(
            pdf_path.relative_to(PROJECT_DIR)
        )
    }


# ============================================================
# CHUNKING
# ============================================================

def create_chunks(sections, chunk_size=900):

    chunks = []

    chunk_number = 0

    for section in sections:

        text = section["text"]

        words = text.split()

        start = 0

        while start < len(words):

            chunk_words = words[
                start:start + chunk_size
            ]

            chunk_text = " ".join(chunk_words)

            if chunk_text.strip():

                chunks.append({

                    "text": chunk_text,

                    "section": section["section"],

                    "chunk_number": chunk_number

                })

                chunk_number += 1

            start += chunk_size

    return chunks


# ============================================================
# EMBEDDINGS
# ============================================================

def generate_embedding(text):

    response = client.embeddings.create(

        model=EMBEDDING_MODEL,

        input=text

    )

    return response.data[0].embedding


# ============================================================
# CHROMADB
# ============================================================

def create_collection():

    chroma_client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    # Delete old collection so we don't duplicate data
    try:

        chroma_client.delete_collection(
            COLLECTION_NAME
        )

        print("Old collection removed.")

    except Exception:

        pass

    collection = chroma_client.create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "Resume RAG vector database"
        }
    )

    return collection


# ============================================================
# PROCESS ALL RESUMES
# ============================================================

def process_resumes():

    if not RESUME_DIR.exists():

        raise FileNotFoundError(
            f"Resume folder not found: {RESUME_DIR}"
        )

    pdf_files = sorted(
        RESUME_DIR.glob("*.pdf")
    )

    if not pdf_files:

        raise FileNotFoundError(
            "No PDF resumes found in Resume folder."
        )

    print()
    print("======================================")
    print("        RESUME RAG INDEXING")
    print("======================================")
    print()

    print(
        f"Found {len(pdf_files)} resume PDFs."
    )

    print()

    collection = create_collection()

    total_chunks = 0

    candidate_count = 0

    for resume_index, pdf_path in enumerate(
        pdf_files,
        start=1
    ):

        print(
            f"[{resume_index}/{len(pdf_files)}] "
            f"Processing: {pdf_path.name}"
        )

        try:

            text = extract_text_from_pdf(
                pdf_path
            )

            if not text.strip():

                print("  WARNING: Empty PDF")
                continue

            metadata = extract_metadata(
                text,
                pdf_path
            )

            sections = detect_sections(
                text
            )

            chunks = create_chunks(
                sections
            )

            print(
                f"  Candidate: "
                f"{metadata['candidate_name']}"
            )

            print(
                f"  Experience: "
                f"{metadata['experience_years']} years"
            )

            print(
                f"  Skills: "
                f"{len(metadata['skills'])}"
            )

            print(
                f"  Chunks: "
                f"{len(chunks)}"
            )

            for chunk in chunks:

                embedding = generate_embedding(
                    chunk["text"]
                )

                chunk_id = (
                    f"{pdf_path.stem}_"
                    f"{chunk['chunk_number']}"
                )

                collection.add(

                    ids=[chunk_id],

                    embeddings=[embedding],

                    documents=[
                        chunk["text"]
                    ],

                    metadatas=[

                        {
                            "candidate_name":
                                metadata[
                                    "candidate_name"
                                ],

                            "resume_path":
                                metadata[
                                    "resume_path"
                                ],

                            "experience_years":
                                metadata[
                                    "experience_years"
                                ],

                            "skills":
                                ", ".join(
                                    metadata[
                                        "skills"
                                    ]
                                ),

                            "education":
                                " | ".join(
                                    metadata[
                                        "education"
                                    ]
                                ),

                            "section":
                                chunk[
                                    "section"
                                ],

                            "chunk_number":
                                chunk[
                                    "chunk_number"
                                ]
                        }

                    ]

                )

                total_chunks += 1

            candidate_count += 1

            print("  ✓ Indexed successfully")
            print()

        except Exception as e:

            print(
                f"  ERROR processing "
                f"{pdf_path.name}: {e}"
            )

            print()

    print("======================================")
    print("       INDEXING COMPLETE")
    print("======================================")
    print()

    print(
        f"Candidates indexed : {candidate_count}"
    )

    print(
        f"Total chunks       : {total_chunks}"
    )

    print(
        f"Vector database    : {CHROMA_DIR}"
    )

    print()

    print("Resume RAG database is ready!")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    process_resumes()