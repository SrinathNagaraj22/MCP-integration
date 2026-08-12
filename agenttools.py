from typing import List, Dict, Any
import re


# ============================================================
# TOOL 1 - EXTRACT REQUIREMENTS
# ============================================================

def extract_requirements(jd: str) -> Dict[str, Any]:

    jd_lower = jd.lower()

    requirements = {
        "must_have": [],
        "nice_to_have": [],
        "experience": None
    }

    possible_skills = [
        "java",
        "python",
        "javascript",
        "react",
        "node.js",
        "spring boot",
        "selenium",
        "selenium webdriver",
        "testng",
        "maven",
        "jenkins",
        "manual testing",
        "automation testing",
        "regression testing",
        "functional testing",
        "integration testing",
        "agile",
        "scrum",
        "sql",
        "mongodb",
        "docker",
        "aws"
    ]

    for skill in possible_skills:

        if skill in jd_lower:

            requirements["must_have"].append(skill)

    # Detect experience requirement

    experience_patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+of\s+experience",
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+experience",
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?"
    ]

    for pattern in experience_patterns:

        match = re.search(
            pattern,
            jd_lower
        )

        if match:

            requirements["experience"] = float(
                match.group(1)
            )

            break

    # Detect nice-to-have skills

    nice_to_have_keywords = [
        "preferred",
        "nice to have",
        "good to have",
        "plus",
        "bonus"
    ]

    for skill in possible_skills:

        for keyword in nice_to_have_keywords:

            if keyword in jd_lower and skill in jd_lower:

                if skill in requirements["must_have"]:

                    requirements["must_have"].remove(skill)

                if skill not in requirements["nice_to_have"]:

                    requirements["nice_to_have"].append(skill)

                break

    return requirements


# ============================================================
# TOOL 2 - COMPARE CANDIDATES
# ============================================================

def compare_candidates(candidate_ids: List[Dict[str, Any]]) -> Dict[str, Any]:

    comparison = []

    for candidate in candidate_ids:

        comparison.append({
            "candidate_name": candidate.get(
                "candidate_name",
                "Unknown"
            ),
            "match_score": candidate.get(
                "match_score",
                0
            ),
            "experience_years": candidate.get(
                "experience_years",
                0
            ),
            "matched_skills": candidate.get(
                "matched_skills",
                []
            ),
            "skill_score": candidate.get(
                "skill_score",
                0
            ),
            "experience_score": candidate.get(
                "experience_score",
                0
            ),
            "rag_score": candidate.get(
                "rag_score",
                0
            )
        })

    comparison.sort(
        key=lambda x: x["match_score"],
        reverse=True
    )

    return {
        "comparison": comparison,
        "best_candidate": (
            comparison[0]["candidate_name"]
            if comparison
            else None
        )
    }


# ============================================================
# TOOL 3 - GENERATE INTERVIEW QUESTIONS
# ============================================================

def generate_interview_questions(
    candidate_id: str
) -> List[str]:

    candidate_name = candidate_id

    questions = [

        f"Tell me about your experience and recent projects, {candidate_name}.",

        "How have you used Java in your previous projects?",

        "Explain your experience with Selenium WebDriver.",

        "How do you design and maintain a TestNG automation framework?",

        "How have you used Maven in your testing projects?",

        "How have you integrated automated tests with Jenkins CI/CD?",

        "Explain how you approach regression testing.",

        "What is your approach to functional and integration testing?",

        "Describe a difficult defect you identified and how you investigated it.",

        "How have you worked in an Agile Scrum environment?"
    ]

    return questions


# ============================================================
# TEST THE TOOLS
# ============================================================

if __name__ == "__main__":

    print("\n======================================")
    print("        AGENT TOOLS TEST")
    print("======================================")

    # --------------------------------------------------------
    # TEST EXTRACT REQUIREMENTS
    # --------------------------------------------------------

    test_jd = """
    Software Test Engineer with 3+ years of experience.

    Required skills:
    Java, Selenium WebDriver, TestNG, Maven and Jenkins.

    Strong experience in automation testing,
    manual testing, regression testing,
    functional testing and integration testing.

    Experience working in Agile Scrum environments
    is preferred.
    """

    requirements = extract_requirements(test_jd)

    print("\n[1] Extract Requirements")

    print(requirements)

    # --------------------------------------------------------
    # TEST COMPARE CANDIDATES
    # --------------------------------------------------------

    test_candidates = [

        {
            "candidate_name": "Vijayakumar",
            "match_score": 83.27,
            "experience_years": 3.0,
            "matched_skills": [
                "java",
                "selenium",
                "testng",
                "maven",
                "jenkins"
            ],
            "skill_score": 80,
            "experience_score": 100,
            "rag_score": 70
        },

        {
            "candidate_name": "Priya Sharma",
            "match_score": 70.99,
            "experience_years": 5.0,
            "matched_skills": [
                "java",
                "selenium",
                "testng",
                "maven"
            ],
            "skill_score": 70,
            "experience_score": 100,
            "rag_score": 60
        }
    ]

    comparison = compare_candidates(
        test_candidates
    )

    print("\n[2] Compare Candidates")

    print(comparison)

    # --------------------------------------------------------
    # TEST INTERVIEW QUESTIONS
    # --------------------------------------------------------

    questions = generate_interview_questions(
        "Vijayakumar"
    )

    print("\n[3] Interview Questions")

    for index, question in enumerate(
        questions,
        start=1
    ):

        print(
            f"{index}. {question}"
        )

    print("\n======================================")
    print("        ALL TOOLS WORKING")
    print("======================================")