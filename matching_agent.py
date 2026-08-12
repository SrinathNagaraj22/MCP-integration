from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END
from search import semantic_search
import re


# ============================================================
# AGENT STATE
# ============================================================

class AgentState(TypedDict):
    conversation_history: List[Dict[str, str]]
    job_description: str
    job_requirements: Dict[str, Any]
    candidate_shortlist: List[Dict[str, Any]]
    candidate_reasoning: Dict[str, str]
    user_feedback: str
    screening_round: int
    final_recommendations: List[Dict[str, Any]]


# ============================================================
# AVAILABLE SKILLS
# ============================================================

POSSIBLE_SKILLS = [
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
    "scrum"
]


# ============================================================
# NODE 1 - PARSE JOB DESCRIPTION
# ============================================================

def parse_jd(state: AgentState):

    print("\n[1] Parsing Job Description...")
    print("Job Description received successfully.")

    state["conversation_history"].append({
        "role": "agent",
        "message": "Job description parsed successfully."
    })

    return state


# ============================================================
# NODE 2 - EXTRACT REQUIREMENTS
# ============================================================

def extract_requirements(state: AgentState):

    print("\n[2] Extracting Requirements...")

    jd = state["job_description"]
    jd_lower = jd.lower()

    requirements = {
        "must_have": [],
        "nice_to_have": [],
        "experience": None
    }

    # --------------------------------------------------------
    # EXPERIENCE
    # --------------------------------------------------------

    experience_match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?",
        jd_lower
    )

    if experience_match:

        requirements["experience"] = float(
            experience_match.group(1)
        )

    # --------------------------------------------------------
    # NICE-TO-HAVE SECTION
    # --------------------------------------------------------

    nice_to_have_section = ""

    preferred_match = re.search(
        r"(preferred|nice to have|nice-to-have)",
        jd_lower
    )

    if preferred_match:

        nice_to_have_section = jd_lower[
            preferred_match.start():
        ]

    # --------------------------------------------------------
    # EXTRACT SKILLS
    # --------------------------------------------------------

    for skill in POSSIBLE_SKILLS:

        if skill in jd_lower:

            if skill in ["agile", "scrum"]:

                requirements["nice_to_have"].append(
                    skill
                )

            elif (
                nice_to_have_section
                and skill in nice_to_have_section
            ):

                requirements["nice_to_have"].append(
                    skill
                )

            else:

                requirements["must_have"].append(
                    skill
                )

    state["job_requirements"] = requirements

    print("Requirements extracted:")
    print(requirements)

    return state


# ============================================================
# HELPER - EXTRACT EXPERIENCE
# ============================================================

def extract_experience(text):

    text_lower = text.lower()

    patterns = [
        r"around\s+(\d+(?:\.\d+)?)\s*years?",
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+of\s+experience",
        r"(\d+(?:\.\d+)?)\s*years?\s+experience",
        r"(\d+(?:\.\d+)?)\s*years?"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text_lower
        )

        if match:

            try:
                return float(
                    match.group(1)
                )

            except ValueError:
                pass

    return 0.0


# ============================================================
# NODE 3 - SEARCH RESUMES
# ============================================================

def search_resumes(state: AgentState):

    print("\n[3] Searching Resumes...")

    requirements = state["job_requirements"]

    search_skills = (
        requirements["must_have"]
        + requirements["nice_to_have"]
    )

    search_query = " ".join(
        search_skills
    )

    if requirements["experience"]:

        search_query += (
            f" candidate with "
            f"{requirements['experience']}+ years experience"
        )

    print("\nRAG Search Query:")
    print(search_query)

    results = semantic_search(
        search_query,
        top_k=20
    )

    candidates = []

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    # --------------------------------------------------------
    # DEDUPLICATE RESUME CHUNKS
    # --------------------------------------------------------

    seen_candidates = set()

    for i in range(len(documents)):

        metadata = metadatas[i]

        candidate_name = metadata.get(
            "candidate_name",
            "Unknown"
        )

        resume_path = metadata.get(
            "resume_path",
            ""
        )

        candidate_id = resume_path.lower()

        if not candidate_id:

            candidate_id = candidate_name.lower()

        if candidate_id in seen_candidates:
            continue

        seen_candidates.add(candidate_id)

        resume_text = documents[i]

        candidate = {
            "candidate_id": candidate_id,
            "candidate_name": candidate_name,
            "resume_path": resume_path,
            "section": metadata.get(
                "section",
                ""
            ),
            "experience_years": extract_experience(
                resume_text
            ),
            "skills": metadata.get(
                "skills",
                []
            ),
            "distance": distances[i],
            "text": resume_text
        }

        candidates.append(candidate)

    state["candidate_shortlist"] = candidates

    print(
        f"\nRetrieved {len(candidates)} unique candidates."
    )

    return state


# ============================================================
# NODE 4 - RANK CANDIDATES
# ============================================================

def rank_candidates(state: AgentState):

    print("\n[4] Ranking Candidates...")

    candidates = state["candidate_shortlist"]
    requirements = state["job_requirements"]

    required_skills = requirements["must_have"]
    nice_to_have = requirements["nice_to_have"]

    required_experience = requirements.get(
        "experience"
    )

    for candidate in candidates:

        resume_text = candidate.get(
            "text",
            ""
        ).lower()

        # ----------------------------------------------------
        # MUST-HAVE MATCHES
        # ----------------------------------------------------

        matched_skills = []

        for skill in required_skills:

            if skill.lower() in resume_text:

                matched_skills.append(
                    skill
                )

        candidate["matched_skills"] = sorted(
            set(matched_skills)
        )

        # ----------------------------------------------------
        # NICE-TO-HAVE MATCHES
        # ----------------------------------------------------

        matched_nice_to_have = []

        for skill in nice_to_have:

            if skill.lower() in resume_text:

                matched_nice_to_have.append(
                    skill
                )

        candidate[
            "matched_nice_to_have"
        ] = sorted(
            set(matched_nice_to_have)
        )

        # ----------------------------------------------------
        # SKILL SCORE
        # ----------------------------------------------------

        if required_skills:

            skill_score = (
                len(candidate["matched_skills"])
                / len(required_skills)
            ) * 100

        else:

            skill_score = 100

        # ----------------------------------------------------
        # NICE-TO-HAVE SCORE
        # ----------------------------------------------------

        if nice_to_have:

            nice_score = (
                len(
                    candidate[
                        "matched_nice_to_have"
                    ]
                )
                / len(nice_to_have)
            ) * 100

        else:

            nice_score = 0

        # ----------------------------------------------------
        # EXPERIENCE SCORE
        # ----------------------------------------------------

        candidate_experience = candidate.get(
            "experience_years",
            0
        )

        if required_experience:

            if candidate_experience >= required_experience:

                experience_score = 100

            elif candidate_experience > 0:

                experience_score = (
                    candidate_experience
                    / required_experience
                ) * 100

            else:

                experience_score = 0

        else:

            experience_score = 100

        # ----------------------------------------------------
        # RAG SCORE
        # ----------------------------------------------------

        distance = candidate.get(
            "distance",
            1
        )

        rag_score = max(
            0,
            100 - (distance * 50)
        )

        # ----------------------------------------------------
        # FINAL SCORE
        # ----------------------------------------------------

        final_score = (
            skill_score * 0.45
            + experience_score * 0.30
            + rag_score * 0.15
            + nice_score * 0.10
        )

        candidate["skill_score"] = round(
            skill_score,
            2
        )

        candidate["nice_score"] = round(
            nice_score,
            2
        )

        candidate["experience_score"] = round(
            experience_score,
            2
        )

        candidate["rag_score"] = round(
            rag_score,
            2
        )

        candidate["match_score"] = round(
            final_score,
            2
        )

        # ----------------------------------------------------
        # STRENGTHS
        # ----------------------------------------------------

        candidate["strengths"] = (
            candidate["matched_skills"]
            + candidate["matched_nice_to_have"]
        )

        # ----------------------------------------------------
        # GAPS
        # ----------------------------------------------------

        candidate["gaps"] = [
            skill
            for skill in required_skills
            if skill not in candidate[
                "matched_skills"
            ]
        ]

    # --------------------------------------------------------
    # SORT
    # --------------------------------------------------------

    candidates.sort(
        key=lambda candidate:
        candidate["match_score"],
        reverse=True
    )

    state["candidate_shortlist"] = candidates

    print("\nCandidates ranked successfully.")

    for index, candidate in enumerate(
        candidates[:10],
        start=1
    ):

        print(
            f"{index}. "
            f"{candidate['candidate_name']} - "
            f"{candidate['match_score']}%"
        )

        print(
            f"   Skills matched: "
            f"{candidate['matched_skills']}"
        )

        print(
            f"   Experience: "
            f"{candidate['experience_years']} years"
        )

    return state


# ============================================================
# NODE 5 - GENERATE REPORT
# ============================================================

def generate_report(state: AgentState):

    print("\n[5] Generating Match Report...")

    candidates = state["candidate_shortlist"]

    state["candidate_reasoning"] = {}

    for candidate in candidates:

        candidate_id = candidate.get(
            "candidate_id",
            candidate["candidate_name"]
        )

        matched_skills = candidate.get(
            "matched_skills",
            []
        )

        matched_nice = candidate.get(
            "matched_nice_to_have",
            []
        )

        gaps = candidate.get(
            "gaps",
            []
        )

        match_score = candidate.get(
            "match_score",
            0
        )

        experience = candidate.get(
            "experience_years",
            0
        )

        reasoning = (
            f"Match score: {match_score}%. "
            f"Must-have skills matched: "
            f"{', '.join(matched_skills) if matched_skills else 'None'}. "
            f"Nice-to-have skills matched: "
            f"{', '.join(matched_nice) if matched_nice else 'None'}. "
            f"Gaps: "
            f"{', '.join(gaps) if gaps else 'None'}. "
            f"Detected experience: "
            f"{experience} years."
        )

        state["candidate_reasoning"][
            candidate_id
        ] = reasoning

    return state


# ============================================================
# NODE 6 - HUMAN FEEDBACK LOOP
# ============================================================

def human_feedback(state: AgentState):

    print("\n[6] Human Feedback Loop")

    print(
        "\nAgent is ready for conversational feedback."
    )

    return state


# ============================================================
# MULTI-ROUND SCREENING
# ============================================================

def multi_round_screening(state: AgentState):

    candidates = state["candidate_shortlist"]

    # --------------------------------------------------------
    # ROUND 1
    # --------------------------------------------------------

    print(
        "\n========== ROUND 1: INITIAL SCREEN =========="
    )

    top_10 = candidates[:10]

    print(
        f"Initial screening completed. "
        f"Top {len(top_10)} candidates selected."
    )

    # --------------------------------------------------------
    # ROUND 2
    # --------------------------------------------------------

    print(
        "\n========== ROUND 2: DEEP ANALYSIS =========="
    )

    for candidate in top_10:

        score = candidate["match_score"]

        if score >= 70:

            candidate["screening_status"] = (
                "Strong Match"
            )

        elif score >= 50:

            candidate["screening_status"] = (
                "Potential Match"
            )

        else:

            candidate["screening_status"] = (
                "Weak Match"
            )

    # --------------------------------------------------------
    # ROUND 3
    # --------------------------------------------------------

    print(
        "\n========== ROUND 3: FINAL RECOMMENDATION =========="
    )

    recommendations = []

    for candidate in top_10[:5]:

        score = candidate["match_score"]

        experience = candidate[
            "experience_years"
        ]

        if (
            score >= 70
            and experience >= state[
                "job_requirements"
            ].get("experience", 0)
        ):

            recommendation = "HIRE"

        elif score >= 50:

            recommendation = "CONSIDER"

        else:

            recommendation = "NO-HIRE"

        candidate["recommendation"] = (
            recommendation
        )

        recommendations.append({
            "candidate_id":
                candidate["candidate_id"],

            "candidate_name":
                candidate["candidate_name"],

            "match_score":
                score,

            "recommendation":
                recommendation,

            "strengths":
                candidate.get(
                    "strengths",
                    []
                ),

            "gaps":
                candidate.get(
                    "gaps",
                    []
                )
        })

    state["final_recommendations"] = (
        recommendations
    )

    state["screening_round"] = 3

    return state


# ============================================================
# TOOL - COMPARE CANDIDATES
# ============================================================

def compare_candidates(
    candidates
):

    print(
        "\n========== TOP 3 COMPARISON =========="
    )

    for index, candidate in enumerate(
        candidates[:3],
        start=1
    ):

        print(
            f"\n{index}. "
            f"{candidate['candidate_name']}"
        )

        print(
            f"   Match Score: "
            f"{candidate['match_score']}%"
        )

        print(
            f"   Experience: "
            f"{candidate['experience_years']} years"
        )

        print(
            f"   Skills: "
            f"{candidate['matched_skills']}"
        )

        print(
            f"   Gaps: "
            f"{candidate.get('gaps', [])}"
        )

    if candidates:

        print(
            f"\nBest Candidate: "
            f"{candidates[0]['candidate_name']}"
        )


# ============================================================
# TOOL - INTERVIEW QUESTIONS
# ============================================================

def generate_interview_questions(
    candidate
):

    name = candidate[
        "candidate_name"
    ]

    print(
        f"\n========== INTERVIEW QUESTIONS FOR "
        f"{name.upper()} =========="
    )

    questions = [
        f"Tell me about your experience and recent projects, {name}.",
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

    for index, question in enumerate(
        questions,
        start=1
    ):

        print(
            f"\n{index}. {question}"
        )

    return questions


# ============================================================
# TOOL - EXPLAIN RANKING
# ============================================================

def explain_ranking(
    candidates
):

    if len(candidates) < 2:

        print(
            "\nNot enough candidates to compare."
        )

        return

    first = candidates[0]
    second = candidates[1]

    print(
        f"\n{first['candidate_name']} ranked higher "
        f"than {second['candidate_name']} because:"
    )

    print(
        f"\n{first['candidate_name']}:"
    )

    print(
        f"Match Score: "
        f"{first['match_score']}%"
    )

    print(
        f"Skills: "
        f"{first['matched_skills']}"
    )

    print(
        f"Experience: "
        f"{first['experience_years']} years"
    )

    print(
        f"\n{second['candidate_name']}:"
    )

    print(
        f"Match Score: "
        f"{second['match_score']}%"
    )

    print(
        f"Skills: "
        f"{second['matched_skills']}"
    )

    print(
        f"Experience: "
        f"{second['experience_years']} years"
    )

    print(
        "\nThe ranking is based on "
        "skills, experience, nice-to-have requirements "
        "and RAG relevance."
    )


# ============================================================
# ITERATIVE REQUIREMENT REFINEMENT
# ============================================================

def refine_requirements(
    state,
    user_query
):

    query = user_query.lower()

    requirements = state[
        "job_requirements"
    ]

    old_requirements = {
        "must_have":
            requirements[
                "must_have"
            ].copy(),

        "nice_to_have":
            requirements[
                "nice_to_have"
            ].copy(),

        "experience":
            requirements[
                "experience"
            ]
    }

    # --------------------------------------------------------
    # EXPERIENCE
    # --------------------------------------------------------

    experience_match = re.search(
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?",
        query
    )

    if experience_match:

        requirements[
            "experience"
        ] = float(
            experience_match.group(1)
        )

    # --------------------------------------------------------
    # ADD SKILLS
    # --------------------------------------------------------

    for skill in POSSIBLE_SKILLS:

        if skill in query:

            if skill not in requirements[
                "must_have"
            ]:

                requirements[
                    "must_have"
                ].append(skill)

            if skill in requirements[
                "nice_to_have"
            ]:

                requirements[
                    "nice_to_have"
                ].remove(skill)

    state[
        "job_requirements"
    ] = requirements

    # --------------------------------------------------------
    # SAVE USER FEEDBACK
    # --------------------------------------------------------

    state[
        "user_feedback"
    ] = user_query

    state[
        "conversation_history"
    ].append({
        "role": "user",
        "message": user_query
    })

    # --------------------------------------------------------
    # RE-RANK
    # --------------------------------------------------------

    state = search_resumes(
        state
    )

    state = rank_candidates(
        state
    )

    state = generate_report(
        state
    )

    print(
        "\n========== REQUIREMENTS UPDATED =========="
    )

    print(
        "\nPrevious Requirements:"
    )

    print(
        old_requirements
    )

    print(
        "\nUpdated Requirements:"
    )

    print(
        state["job_requirements"]
    )

    print(
        "\nCandidates have been re-ranked "
        "based on the updated requirements."
    )

    return state


# ============================================================
# NATURAL LANGUAGE QUERY HANDLER
# ============================================================

def handle_natural_language(
    state,
    query
):

    query_lower = query.lower()

    # --------------------------------------------------------
    # COMPARE
    # --------------------------------------------------------

    if (
        "compare" in query_lower
        or "side by side" in query_lower
    ):

        compare_candidates(
            state[
                "candidate_shortlist"
            ]
        )

        return state

    # --------------------------------------------------------
    # INTERVIEW
    # --------------------------------------------------------

    if (
        "interview" in query_lower
        or "questions" in query_lower
    ):

        if state[
            "candidate_shortlist"
        ]:

            generate_interview_questions(
                state[
                    "candidate_shortlist"
                ][0]
            )

        return state

    # --------------------------------------------------------
    # WHY RANKED
    # --------------------------------------------------------

    if (
        "why" in query_lower
        and "rank" in query_lower
    ):

        explain_ranking(
            state[
                "candidate_shortlist"
            ]
        )

        return state

    # --------------------------------------------------------
    # SHOW TOP
    # --------------------------------------------------------

    if (
        "top candidates" in query_lower
        or "show candidates" in query_lower
        or "shortlist" in query_lower
    ):

        show_top_candidates(
            state
        )

        return state

    # --------------------------------------------------------
    # FINAL RECOMMENDATION
    # --------------------------------------------------------

    if (
        "hire" in query_lower
        or "recommendation" in query_lower
        or "final decision" in query_lower
    ):

        multi_round_screening(
            state
        )

        show_final_recommendations(
            state
        )

        return state

    # --------------------------------------------------------
    # REFINEMENT
    # --------------------------------------------------------

    return refine_requirements(
        state,
        query
    )


# ============================================================
# SHOW TOP CANDIDATES
# ============================================================

def show_top_candidates(
    state
):

    print(
        "\n========== TOP CANDIDATES =========="
    )

    for index, candidate in enumerate(
        state[
            "candidate_shortlist"
        ][:10],
        start=1
    ):

        print(
            f"\n{index}. "
            f"{candidate['candidate_name']}"
        )

        print(
            f"   Match Score: "
            f"{candidate['match_score']}%"
        )

        print(
            f"   Experience: "
            f"{candidate['experience_years']} years"
        )

        print(
            f"   Matched Skills: "
            f"{candidate['matched_skills']}"
        )

        print(
            f"   Gaps: "
            f"{candidate.get('gaps', [])}"
        )


# ============================================================
# SHOW FINAL RECOMMENDATIONS
# ============================================================

def show_final_recommendations(
    state
):

    print(
        "\n========== FINAL RECOMMENDATIONS =========="
    )

    for recommendation in state[
        "final_recommendations"
    ]:

        print(
            f"\nCandidate: "
            f"{recommendation['candidate_name']}"
        )

        print(
            f"Match Score: "
            f"{recommendation['match_score']}%"
        )

        print(
            f"Recommendation: "
            f"{recommendation['recommendation']}"
        )

        print(
            f"Strengths: "
            f"{recommendation['strengths']}"
        )

        print(
            f"Gaps: "
            f"{recommendation['gaps']}"
        )


# ============================================================
# CONVERSATIONAL INTERFACE
# ============================================================

def conversational_loop(
    state
):

    print(
        "\n======================================"
    )

    print(
        "       CONVERSATIONAL AGENT"
    )

    print(
        "======================================"
    )

    print(
        "\nYou can use natural language."
    )

    print(
        '\nExample: "Find candidates with Java and 5+ years experience"'
    )

    print(
        'Example: "Compare the top 3 candidates"'
    )

    print(
        'Example: "Why did the top candidate rank higher?"'
    )

    print(
        'Example: "Generate interview questions"'
    )

    print(
        'Example: "Give final hire recommendation"'
    )

    print(
        '\nType "exit" to quit.'
    )

    while True:

        query = input(
            "\nYou: "
        ).strip()

        if not query:

            continue

        if query.lower() in [
            "exit",
            "quit",
            "5"
        ]:

            print(
                "\nAgent: Goodbye!"
            )

            break

        handle_natural_language(
            state,
            query
        )


# ============================================================
# BUILD LANGGRAPH
# ============================================================

workflow = StateGraph(
    AgentState
)

workflow.add_node(
    "parse_jd",
    parse_jd
)

workflow.add_node(
    "extract_requirements",
    extract_requirements
)

workflow.add_node(
    "search_resumes",
    search_resumes
)

workflow.add_node(
    "rank_candidates",
    rank_candidates
)

workflow.add_node(
    "generate_report",
    generate_report
)

workflow.add_node(
    "human_feedback",
    human_feedback
)


# ============================================================
# GRAPH EDGES
# ============================================================

workflow.add_edge(
    START,
    "parse_jd"
)

workflow.add_edge(
    "parse_jd",
    "extract_requirements"
)

workflow.add_edge(
    "extract_requirements",
    "search_resumes"
)

workflow.add_edge(
    "search_resumes",
    "rank_candidates"
)

workflow.add_edge(
    "rank_candidates",
    "generate_report"
)

workflow.add_edge(
    "generate_report",
    "human_feedback"
)

workflow.add_edge(
    "human_feedback",
    END
)


# ============================================================
# COMPILE AGENT
# ============================================================

agent = workflow.compile()


# ============================================================
# TEST AGENT
# ============================================================

if __name__ == "__main__":

    print(
        "\n======================================"
    )

    print(
        "       RESUME MATCHING AGENT"
    )

    print(
        "======================================"
    )

    job_description = """
    Software Test Engineer with 3+ years of experience.

    Required skills:
    Java, Selenium WebDriver, TestNG, Maven and Jenkins.

    Strong experience in automation testing,
    manual testing, regression testing,
    functional testing and integration testing.

    Experience working in Agile Scrum environments
    is preferred.
    """

    initial_state = {
        "conversation_history": [],
        "job_description": job_description,
        "job_requirements": {},
        "candidate_shortlist": [],
        "candidate_reasoning": {},
        "user_feedback": "",
        "screening_round": 0,
        "final_recommendations": []
    }

    # --------------------------------------------------------
    # RUN LANGGRAPH
    # --------------------------------------------------------

    final_state = agent.invoke(
        initial_state
    )

    # --------------------------------------------------------
    # MULTI-ROUND SCREENING
    # --------------------------------------------------------

    final_state = multi_round_screening(
        final_state
    )

    print(
        "\n======================================"
    )

    print(
        "       AGENT EXECUTION COMPLETE"
    )

    print(
        "======================================"
    )

    # --------------------------------------------------------
    # FINAL REQUIREMENTS
    # --------------------------------------------------------

    print(
        "\nFinal Requirements:"
    )

    print(
        final_state[
            "job_requirements"
        ]
    )

    # --------------------------------------------------------
    # TOP CANDIDATES
    # --------------------------------------------------------

    show_top_candidates(
        final_state
    )

    # --------------------------------------------------------
    # REASONING
    # --------------------------------------------------------

    print(
        "\n========== CANDIDATE REASONING =========="
    )

    for candidate in final_state[
        "candidate_shortlist"
    ][:10]:

        candidate_id = candidate.get(
            "candidate_id"
        )

        reasoning = final_state[
            "candidate_reasoning"
        ].get(
            candidate_id,
            "No reasoning available."
        )

        print(
            f"\n{candidate['candidate_name']}:"
        )

        print(
            reasoning
        )

    # --------------------------------------------------------
    # FINAL RECOMMENDATIONS
    # --------------------------------------------------------

    show_final_recommendations(
        final_state
    )

    # --------------------------------------------------------
    # START CONVERSATIONAL INTERFACE
    # --------------------------------------------------------

    conversational_loop(
        final_state
    )