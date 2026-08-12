import streamlit as st

from matching_agent import (
    agent,
    AgentState,
    compare_candidates,
    generate_interview_questions,
    explain_ranking,
    refine_requirements
)


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Resume Matching Agent",
    page_icon="📄",
    layout="wide"
)


# ============================================================
# TITLE
# ============================================================

st.title("📄 Resume Matching Agent")

st.write(
    "AI-powered resume screening using LangGraph, RAG "
    "and conversational candidate analysis."
)


# ============================================================
# JOB DESCRIPTION
# ============================================================

st.subheader("1. Job Description")

default_jd = """
Software Test Engineer with 3+ years of experience.

Required skills:
Java, Selenium WebDriver, TestNG, Maven and Jenkins.

Strong experience in automation testing,
manual testing, regression testing,
functional testing and integration testing.

Experience working in Agile Scrum environments
is preferred.
"""

job_description = st.text_area(
    "Enter Job Description",
    value=default_jd,
    height=250
)


# ============================================================
# RUN AGENT
# ============================================================

if st.button(
    "🚀 Run Resume Matching Agent",
    type="primary"
):

    initial_state = {
        "conversation_history": [],
        "job_description": job_description,
        "job_requirements": {},
        "candidate_shortlist": [],
        "candidate_reasoning": {},
        "user_feedback": ""
    }

    with st.spinner(
        "Running LangGraph Resume Matching Agent..."
    ):

        final_state = agent.invoke(
            initial_state
        )

    st.session_state["agent_state"] = final_state

    st.success(
        "Resume matching completed successfully!"
    )


# ============================================================
# DISPLAY RESULTS
# ============================================================

if "agent_state" in st.session_state:

    state = st.session_state["agent_state"]

    # --------------------------------------------------------
    # REQUIREMENTS
    # --------------------------------------------------------

    st.subheader("2. Extracted Job Requirements")

    requirements = state["job_requirements"]

    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("### Must Have")
        for skill in requirements["must_have"]:
            st.write(f"• {skill}")

    with col2:
        st.write("### Nice to Have")
        for skill in requirements["nice_to_have"]:
            st.write(f"• {skill}")

    with col3:
        st.write("### Experience")
        st.write(
            f"{requirements['experience']} years"
        )


    # --------------------------------------------------------
    # TOP CANDIDATES
    # --------------------------------------------------------

    st.subheader("3. Top Candidates")

    candidates = state[
        "candidate_shortlist"
    ]

    for index, candidate in enumerate(
        candidates[:10],
        start=1
    ):

        with st.expander(
            f"{index}. "
            f"{candidate['candidate_name']} "
            f"— {candidate['match_score']}%"
        ):

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Match Score",
                    f"{candidate['match_score']}%"
                )

            with col2:
                st.metric(
                    "Experience",
                    f"{candidate['experience_years']} years"
                )

            with col3:
                st.metric(
                    "RAG Score",
                    f"{candidate['rag_score']}"
                )

            st.write(
                "**Matched Skills:**"
            )

            st.write(
                candidate.get(
                    "matched_skills",
                    []
                )
            )

            st.write(
                "**Nice-to-have Skills:**"
            )

            st.write(
                candidate.get(
                    "matched_nice_to_have",
                    []
                )
            )

            st.write(
                "**Gaps:**"
            )

            st.write(
                candidate.get(
                    "gaps",
                    []
                )
            )


    # --------------------------------------------------------
    # FINAL RECOMMENDATIONS
    # --------------------------------------------------------

    st.subheader("4. Final Recommendations")

    for candidate in candidates[:5]:

        score = candidate[
            "match_score"
        ]

        if score >= 75:
            recommendation = "HIRE"

        elif score >= 50:
            recommendation = "CONSIDER"

        else:
            recommendation = "NO-HIRE"

        st.write(
            f"### {candidate['candidate_name']}"
        )

        st.write(
            f"**Match Score:** {score}%"
        )

        st.write(
            f"**Recommendation:** {recommendation}"
        )

        st.write(
            f"**Strengths:** "
            f"{candidate.get('matched_skills', [])}"
        )

        st.write(
            f"**Gaps:** "
            f"{candidate.get('gaps', [])}"
        )


    # ========================================================
    # CONVERSATIONAL FEATURES
    # ========================================================

    st.subheader("5. Conversational Agent")

    user_query = st.text_input(
        "Ask the agent something",
        placeholder=(
            "Example: Why did the top candidate rank higher?"
        )
    )


    if st.button("Ask Agent") and user_query:

        query = user_query.lower()

        # ----------------------------------------------------
        # COMPARE
        # ----------------------------------------------------

        if (
            "compare" in query
            and "top" in query
        ):

            st.write(
                "### Top 3 Candidates"
            )

            for index, candidate in enumerate(
                candidates[:3],
                start=1
            ):

                st.write(
                    f"**{index}. "
                    f"{candidate['candidate_name']}**"
                )

                st.write(
                    f"Match Score: "
                    f"{candidate['match_score']}%"
                )

                st.write(
                    f"Experience: "
                    f"{candidate['experience_years']} years"
                )

                st.write(
                    f"Skills: "
                    f"{candidate['matched_skills']}"
                )


        # ----------------------------------------------------
        # WHY RANKED HIGHER
        # ----------------------------------------------------

        elif (
            "why" in query
            and "rank" in query
        ):

            first = candidates[0]
            second = candidates[1]

            st.write(
                f"### Why {first['candidate_name']} ranked higher"
            )

            st.write(
                f"{first['candidate_name']} scored "
                f"{first['match_score']}%, compared with "
                f"{second['candidate_name']} at "
                f"{second['match_score']}%."
            )

            st.write(
                "**Top candidate strengths:**"
            )

            st.write(
                first["matched_skills"]
            )

            st.write(
                "**Second candidate strengths:**"
            )

            st.write(
                second["matched_skills"]
            )


        # ----------------------------------------------------
        # INTERVIEW QUESTIONS
        # ----------------------------------------------------

        elif (
            "interview" in query
            or "questions" in query
        ):

            candidate = candidates[0]

            st.write(
                f"### Interview Questions for "
                f"{candidate['candidate_name']}"
            )

            questions = [
                "Tell me about your recent project.",
                "How have you used Java?",
                "Explain your Selenium WebDriver experience.",
                "How do you design a TestNG framework?",
                "How have you used Maven?",
                "How have you integrated testing with Jenkins?",
                "Explain your regression testing approach.",
                "Explain functional and integration testing.",
                "Describe a difficult defect you investigated.",
                "How have you worked in Agile Scrum?"
            ]

            for index, question in enumerate(
                questions,
                start=1
            ):

                st.write(
                    f"{index}. {question}"
                )


        # ----------------------------------------------------
        # SHOW TOP CANDIDATES
        # ----------------------------------------------------

        elif (
            "top candidates" in query
            or "show candidates" in query
        ):

            for index, candidate in enumerate(
                candidates[:10],
                start=1
            ):

                st.write(
                    f"{index}. "
                    f"{candidate['candidate_name']} — "
                    f"{candidate['match_score']}%"
                )


        # ----------------------------------------------------
        # FINAL RECOMMENDATION
        # ----------------------------------------------------

        elif (
            "recommendation" in query
            or "hire" in query
        ):

            candidate = candidates[0]

            st.write(
                f"### Final Recommendation"
            )

            st.write(
                f"**Candidate:** "
                f"{candidate['candidate_name']}"
            )

            st.write(
                f"**Match Score:** "
                f"{candidate['match_score']}%"
            )

            if candidate["match_score"] >= 75:

                st.success(
                    "Recommendation: HIRE"
                )

            elif candidate["match_score"] >= 50:

                st.warning(
                    "Recommendation: CONSIDER"
                )

            else:

                st.error(
                    "Recommendation: NO-HIRE"
                )


        # ----------------------------------------------------
        # UNKNOWN QUERY
        # ----------------------------------------------------

        else:

            st.info(
                "Try asking: Compare the top 3 candidates, "
                "Why did the top candidate rank higher?, "
                "Generate interview questions, or "
                "Give final hire recommendation."
            )