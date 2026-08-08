import os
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
# GENERATE QUERY EMBEDDING
# ============================================================

def generate_embedding(text):

    response = client.embeddings.create(
        model="openai/text-embedding-3-small",
        input=text
    )

    return response.data[0].embedding


# ============================================================
# SEMANTIC SEARCH
# ============================================================

def semantic_search(query, top_k=10):

    query_embedding = generate_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    return results


# ============================================================
# SEARCH RESUMES
# ============================================================

def search_resumes(job_description, top_k=10):

    results = semantic_search(
        job_description,
        top_k=top_k
    )

    matches = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for index in range(len(documents)):

        metadata = metadatas[index]

        matches.append({
            "candidate_name": metadata.get(
                "candidate_name",
                "Unknown"
            ),

            "resume_path": metadata.get(
                "resume_path",
                ""
            ),

            "section": metadata.get(
                "section",
                ""
            ),

            "experience_years": metadata.get(
                "experience_years",
                0
            ),

            "skills": metadata.get(
                "skills",
                ""
            ),

            "education": metadata.get(
                "education",
                ""
            ),

            "document": documents[index],

            "distance": distances[index]
        })

    return matches


# ============================================================
# DISPLAY RESULTS
# ============================================================

def display_results(results):

    print()
    print("======================================")
    print("          SEARCH RESULTS")
    print("======================================")

    for index, result in enumerate(results):

        print()
        print(f"--- Result {index + 1} ---")

        print(
            "Candidate:",
            result["candidate_name"]
        )

        print(
            "Section:",
            result["section"]
        )

        print(
            "Resume:",
            result["resume_path"]
        )

        print(
            "Experience:",
            result["experience_years"]
        )

        print(
            "Distance:",
            round(result["distance"], 4)
        )

        print(
            "Text:",
            result["document"][:500]
        )

    print()


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    query = input(
        "\nEnter your search query: "
    )

    results = search_resumes(
        query,
        top_k=10
    )

    display_results(results)