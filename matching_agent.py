import asyncio
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).parent.resolve()

SERVER_FILE = BASE_DIR / "filesystem_mcp_server.py"
RESUME_DIR = BASE_DIR / "Resume"
JOB_DIR = BASE_DIR / "Job_Description"

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".md",
    ".csv",
    ".json",
}


# ============================================================
# DISPLAY
# ============================================================

def print_header(title: str):
    print()
    print("=" * 60)
    print(f"       {title}")
    print("=" * 60)


def print_error(message: str):
    print()
    print(f"[ERROR] {message}")


# ============================================================
# MCP SERVER PARAMETERS
# ============================================================

def get_server_params() -> StdioServerParameters:
    """
    Start filesystem_mcp_server.py using the same Python
    interpreter that is running this agent.
    """

    return StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_FILE)],
        env=dict(os.environ),
    )


# ============================================================
# MCP RESULT HANDLING
# ============================================================

def extract_text_from_mcp_result(result: Any) -> str:
    """
    Safely extract text from MCP CallToolResult.

    Works with different MCP SDK result representations.
    """

    if result is None:
        return ""

    # MCP CallToolResult
    content = getattr(result, "content", None)

    if content is not None:
        parts = []

        for item in content:

            text = getattr(item, "text", None)

            if text is not None:
                parts.append(str(text))
            else:
                # Some SDK versions may expose content differently.
                if isinstance(item, dict):
                    if "text" in item:
                        parts.append(str(item["text"]))
                    else:
                        parts.append(json.dumps(item, default=str))
                else:
                    parts.append(str(item))

        return "\n".join(parts)

    # Direct string
    if isinstance(result, str):
        return result

    # Direct dictionary
    if isinstance(result, dict):
        return json.dumps(result, default=str)

    return str(result)


def parse_mcp_json(result: Any) -> dict[str, Any]:
    """
    Convert MCP result into dictionary.
    """

    text = extract_text_from_mcp_result(result)

    if not text:
        return {}

    try:
        data = json.loads(text)

        if isinstance(data, dict):
            return data

        return {
            "data": data
        }

    except json.JSONDecodeError:

        return {
            "success": False,
            "raw": text
        }


# ============================================================
# JOB DESCRIPTION
# ============================================================

def load_job_descriptions() -> list[Path]:

    if not JOB_DIR.exists():
        return []

    files = [
        path
        for path in JOB_DIR.iterdir()
        if (
            path.is_file()
            and path.suffix.lower() in {".txt", ".md"}
        )
    ]

    return sorted(
        files,
        key=lambda p: p.name.lower()
    )


def load_job_description_from_file(path: Path) -> str:

    try:
        return path.read_text(
            encoding="utf-8",
            errors="replace"
        )

    except Exception as e:

        print_error(
            f"Unable to read {path.name}: {e}"
        )

        return ""


def get_job_description() -> str:

    print_header("JOB DESCRIPTION INPUT")

    job_files = load_job_descriptions()

    if job_files:

        print("Available Job Descriptions:\n")

        for index, path in enumerate(
            job_files,
            start=1
        ):
            print(
                f"  [{index}] {path.name}"
            )

        print()

        choice = input(
            "Enter JD number or press ENTER for first JD: "
        ).strip()

        if not choice:

            selected = job_files[0]

        else:

            try:

                number = int(choice)

                if (
                    number < 1
                    or number > len(job_files)
                ):
                    print(
                        "Invalid selection. "
                        "Using first JD."
                    )

                    selected = job_files[0]

                else:
                    selected = job_files[number - 1]

            except ValueError:

                print(
                    "Invalid selection. "
                    "Using first JD."
                )

                selected = job_files[0]

        content = load_job_description_from_file(
            selected
        )

        if content.strip():

            print(
                f"\nUsing Job Description: "
                f"{selected.name}"
            )

            return content

    print(
        "\nNo usable JD file found."
    )

    print(
        "Paste the Job Description below."
    )

    print(
        "Type END on a new line when finished.\n"
    )

    lines = []

    while True:

        try:
            line = input()

        except EOFError:
            break

        if line.strip() == "END":
            break

        lines.append(line)

    return "\n".join(lines)


# ============================================================
# SKILLS
# ============================================================

COMMON_SKILLS = [
    "java",
    "python",
    "javascript",
    "typescript",
    "react",
    "angular",
    "node.js",
    "node",
    "spring boot",
    "springboot",
    "spring",
    "sql",
    "mysql",
    "postgresql",
    "mongodb",
    "redis",
    "docker",
    "kubernetes",
    "aws",
    "azure",
    "gcp",
    "git",
    "github",
    "jenkins",
    "maven",
    "gradle",
    "selenium webdriver",
    "selenium",
    "testng",
    "junit",
    "manual testing",
    "automation testing",
    "regression testing",
    "functional testing",
    "integration testing",
    "api testing",
    "rest api",
    "rest",
    "microservices",
    "agile",
    "scrum",
    "ci/cd",
    "cicd",
    "html",
    "css",
    "tailwind",
    "redux",
    "express",
    "kotlin",
    "c++",
    "c",
]


def normalize_text(text: str) -> str:

    return re.sub(
        r"\s+",
        " ",
        text.lower()
    ).strip()


def extract_experience(text: str) -> float:

    text_lower = normalize_text(text)

    patterns = [

        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+of\s+experience",

        r"minimum\s+(?:of\s+)?(\d+(?:\.\d+)?)\s*\+?\s*years?",

        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+experience",

    ]

    values = []

    for pattern in patterns:

        for match in re.finditer(
            pattern,
            text_lower
        ):

            try:
                values.append(
                    float(match.group(1))
                )

            except Exception:
                pass

    return max(values, default=0.0)


def extract_requirements(
    jd: str
) -> dict[str, Any]:

    normalized = normalize_text(jd)

    found_skills = []

    for skill in COMMON_SKILLS:

        if skill in normalized:

            found_skills.append(skill)

    # Remove duplicate aliases
    if (
        "selenium webdriver" in found_skills
        and "selenium" in found_skills
    ):
        found_skills.remove("selenium")

    if (
        "spring boot" in found_skills
        and "spring" in found_skills
    ):
        found_skills.remove("spring")

    if "springboot" in found_skills:

        if "spring boot" not in found_skills:
            found_skills.append("spring boot")

        if "spring" in found_skills:
            found_skills.remove("spring")

        found_skills.remove("springboot")

    must_have = []
    nice_to_have = []

    lines = [
        line.strip()
        for line in jd.splitlines()
        if line.strip()
    ]

    section = ""

    for line in lines:

        lower = line.lower()

        if any(
            keyword in lower
            for keyword in [
                "must have",
                "must-have",
                "required skills",
                "required qualification",
                "requirements",
                "mandatory",
            ]
        ):

            section = "must"

        elif any(
            keyword in lower
            for keyword in [
                "nice to have",
                "nice-to-have",
                "preferred",
                "good to have",
            ]
        ):

            section = "nice"

        for skill in found_skills:

            if skill in lower:

                if (
                    section == "must"
                    and skill not in must_have
                ):
                    must_have.append(skill)

                elif (
                    section == "nice"
                    and skill not in nice_to_have
                ):
                    nice_to_have.append(skill)

    # If JD does not explicitly classify skills,
    # use all detected skills as useful requirements.
    if not must_have and not nice_to_have:

        nice_to_have = found_skills.copy()

    must_have = list(
        dict.fromkeys(must_have)
    )

    nice_to_have = [
        skill
        for skill in dict.fromkeys(nice_to_have)
        if skill not in must_have
    ]

    return {
        "must_have": must_have,
        "nice_to_have": nice_to_have,
        "experience": extract_experience(jd),
    }


# ============================================================
# CANDIDATE HELPERS
# ============================================================

def candidate_name_from_file(
    file_name: str
) -> str:

    name = Path(file_name).stem

    name = re.sub(
        r"^\d+[_\-\s]*",
        "",
        name
    )

    return (
        name
        .replace("_", " ")
        .replace("-", " ")
        .strip()
    )


def detect_candidate_experience(
    content: str
) -> float:

    normalized = normalize_text(content)

    patterns = [
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+(?:of\s+)?experience",
        r"(\d+(?:\.\d+)?)\s*\+?\s*years?\s+in",
        r"experience\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*\+?\s*years?",
    ]

    values = []

    for pattern in patterns:

        for match in re.finditer(
            pattern,
            normalized
        ):

            try:

                value = float(
                    match.group(1)
                )

                if 0 <= value <= 50:
                    values.append(value)

            except Exception:
                pass

    return max(values, default=0.0)


# ============================================================
# CANDIDATE SCORING
# ============================================================

def calculate_candidate_score(
    candidate: dict[str, Any],
    requirements: dict[str, Any]
) -> dict[str, Any]:

    content = normalize_text(
        candidate.get("content", "")
    )

    must_have = requirements.get(
        "must_have",
        []
    )

    nice_to_have = requirements.get(
        "nice_to_have",
        []
    )

    matched_must = []
    missing_must = []

    for skill in must_have:

        if skill in content:
            matched_must.append(skill)

        else:
            missing_must.append(skill)

    matched_nice = []

    for skill in nice_to_have:

        if skill in content:
            matched_nice.append(skill)

    # --------------------------------------------------------
    # MUST HAVE = 60 points
    # --------------------------------------------------------

    if must_have:

        must_score = (
            len(matched_must)
            / len(must_have)
        ) * 60

    else:

        must_score = 0

    # --------------------------------------------------------
    # NICE TO HAVE = 25 points
    # --------------------------------------------------------

    if nice_to_have:

        nice_score = (
            len(matched_nice)
            / len(nice_to_have)
        ) * 25

    else:

        nice_score = 0

    # --------------------------------------------------------
    # EXPERIENCE = 15 points
    # --------------------------------------------------------

    required_exp = float(
        requirements.get(
            "experience",
            0
        )
    )

    candidate_exp = detect_candidate_experience(
        content
    )

    if required_exp <= 0:

        experience_score = 15

    elif candidate_exp >= required_exp:

        experience_score = 15

    elif candidate_exp > 0:

        experience_score = (
            candidate_exp / required_exp
        ) * 15

    else:

        experience_score = 0

    # --------------------------------------------------------
    # ROLE RELEVANCE BONUS
    # --------------------------------------------------------

    role_keywords = [
        "software engineer",
        "software developer",
        "developer",
        "backend",
        "frontend",
        "full stack",
        "fullstack",
        "qa",
        "tester",
        "automation",
    ]

    role_matches = sum(
        1
        for keyword in role_keywords
        if keyword in content
    )

    role_bonus = min(
        role_matches * 1.0,
        5
    )

    total_score = min(
        100,
        must_score
        + nice_score
        + experience_score
        + role_bonus
    )

    return {

        "name": candidate_name_from_file(
            candidate.get("file", "")
        ),

        "file": candidate.get(
            "file",
            ""
        ),

        "score": round(
            total_score,
            2
        ),

        "candidate_experience": candidate_exp,

        "matched_must_have": matched_must,

        "missing_must_have": missing_must,

        "matched_nice_to_have": matched_nice,

        "content_length": len(content),
    }


# ============================================================
# MCP TOOL NAME EXTRACTION
# ============================================================

def get_tool_name(tool_item: Any) -> str:

    # Normal MCP Tool object
    name = getattr(
        tool_item,
        "name",
        None
    )

    if name:
        return str(name)

    # Dictionary representation
    if isinstance(
        tool_item,
        dict
    ):

        if "name" in tool_item:
            return str(
                tool_item["name"]
            )

    # Tuple/list representation
    if isinstance(
        tool_item,
        (tuple, list)
    ):

        if len(tool_item) > 0:

            first = tool_item[0]

            name = getattr(
                first,
                "name",
                None
            )

            if name:
                return str(name)

            if isinstance(
                first,
                dict
            ) and "name" in first:

                return str(
                    first["name"]
                )

            return str(first)

    return str(tool_item)


def get_tool_description(
    tool_item: Any
) -> str:

    description = getattr(
        tool_item,
        "description",
        None
    )

    if description:
        return str(description)

    if isinstance(
        tool_item,
        dict
    ):

        return str(
            tool_item.get(
                "description",
                ""
            )
        )

    if isinstance(
        tool_item,
        (tuple, list)
    ):

        if len(tool_item) > 1:

            second = tool_item[1]

            if isinstance(
                second,
                str
            ):
                return second

            description = getattr(
                second,
                "description",
                None
            )

            if description:
                return str(
                    description
                )

    return ""


# ============================================================
# MCP CONNECTION
# ============================================================

async def connect_mcp():

    server_params = get_server_params()

    return stdio_client(
        server_params
    )


# ============================================================
# SHOW MCP INFORMATION
# ============================================================

async def show_mcp_information(
    session: ClientSession
):

    print_header(
        "MCP SERVER INFORMATION"
    )

    tools_result = await session.list_tools()

    tools = getattr(
        tools_result,
        "tools",
        []
    )

    print(
        "\nDiscovered MCP Tools:"
    )

    if not tools:

        print(
            "  No tools discovered."
        )

    else:

        for tool_item in tools:

            name = get_tool_name(
                tool_item
            )

            description = get_tool_description(
                tool_item
            )

            print(
                f"  - {name}: "
                f"{description or 'No description'}"
            )

    # --------------------------------------------------------
    # RESOURCES
    # --------------------------------------------------------

    try:

        resources_result = (
            await session.list_resources()
        )

        resources = getattr(
            resources_result,
            "resources",
            []
        )

        print(
            "\nDiscovered MCP Resources:"
        )

        if not resources:

            print(
                "  - None"
            )

        else:

            for resource_item in resources:

                uri = getattr(
                    resource_item,
                    "uri",
                    None
                )

                name = getattr(
                    resource_item,
                    "name",
                    None
                )

                if uri:

                    if name:
                        print(
                            f"  - {uri} ({name})"
                        )

                    else:
                        print(
                            f"  - {uri}"
                        )

    except Exception as e:

        print(
            f"\nResource discovery skipped: {e}"
        )

    print(
        "\nMCP connection successful."
    )


# ============================================================
# MCP RESUME RETRIEVAL
# ============================================================

async def retrieve_resumes(
    session: ClientSession
) -> list[dict[str, Any]]:

    print_header(
        "MCP RESUME RETRIEVAL"
    )

    # --------------------------------------------------------
    # LIST FILES
    # --------------------------------------------------------

    print(
        "\nCalling MCP tool: list_files"
    )

    result = await session.call_tool(
        "list_files",
        {
            "directory": ""
        }
    )

    data = parse_mcp_json(
        result
    )

    if not data.get(
        "success",
        False
    ):

        print_error(
            "list_files failed: "
            + str(
                data.get(
                    "error",
                    data
                )
            )
        )

        return []

    files = data.get(
        "files",
        []
    )

    print(
        f"MCP discovered {len(files)} file(s)."
    )

    # --------------------------------------------------------
    # FILTER RESUMES
    # --------------------------------------------------------

    resume_files = []

    for file_info in files:

        extension = str(
            file_info.get(
                "extension",
                ""
            )
        ).lower()

        if extension in SUPPORTED_EXTENSIONS:

            resume_files.append(
                file_info
            )

    print(
        f"Supported resume files: "
        f"{len(resume_files)}"
    )

    if not resume_files:

        print()
        print(
            "No supported resume files found."
        )

        print(
            f"Expected folder:\n{RESUME_DIR}"
        )

        return []

    # --------------------------------------------------------
    # DISPLAY FILES
    # --------------------------------------------------------

    print(
        "\nResume files:"
    )

    for index, file_info in enumerate(
        resume_files,
        start=1
    ):

        print(
            f"  {index}. "
            f"{file_info.get('path', '')}"
        )

    # --------------------------------------------------------
    # BATCH PROCESS
    # --------------------------------------------------------

    file_paths = [
        file_info.get(
            "path",
            ""
        )
        for file_info in resume_files
    ]

    print(
        "\nCalling MCP tool: batch_process"
    )

    batch_result = await session.call_tool(
        "batch_process",
        {
            "files": file_paths
        }
    )

    batch_data = parse_mcp_json(
        batch_result
    )

    if not batch_data.get(
        "success",
        False
    ):

        print_error(
            "batch_process failed: "
            + str(
                batch_data.get(
                    "error",
                    batch_data
                )
            )
        )

        return []

    candidates = []

    results = batch_data.get(
        "results",
        []
    )

    for item in results:

        if not item.get(
            "success",
            False
        ):
            continue

        content = item.get(
            "content",
            ""
        )

        if not content.strip():
            continue

        candidates.append(
            {
                "file": item.get(
                    "file",
                    ""
                ),

                "extension": item.get(
                    "extension",
                    ""
                ),

                "size": item.get(
                    "size",
                    0
                ),

                "content": content,
            }
        )

    print(
        f"\nSuccessfully retrieved "
        f"{len(candidates)} resume(s) through MCP."
    )

    return candidates


# ============================================================
# RANKING
# ============================================================

def rank_candidates(
    candidates: list[dict[str, Any]],
    requirements: dict[str, Any]
) -> list[dict[str, Any]]:

    ranked = []

    for candidate in candidates:

        score = calculate_candidate_score(
            candidate,
            requirements
        )

        ranked.append(
            score
        )

    ranked.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return ranked


# ============================================================
# RESULTS
# ============================================================

def display_results(
    ranked: list[dict[str, Any]],
    requirements: dict[str, Any]
):

    print_header(
        "FINAL CANDIDATE RESULTS"
    )

    if not ranked:

        print(
            "\nNo candidates found."
        )

        return

    print(
        f"\nTotal candidates: "
        f"{len(ranked)}"
    )

    print(
        f"Required experience: "
        f"{requirements.get('experience', 0)} years"
    )

    print(
        "\nRequired skills: "
        + (
            ", ".join(
                requirements.get(
                    "must_have",
                    []
                )
            )
            or "None explicitly identified"
        )
    )

    print(
        "\nPreferred skills: "
        + (
            ", ".join(
                requirements.get(
                    "nice_to_have",
                    []
                )
            )
            or "None"
        )
    )

    for index, candidate in enumerate(
        ranked,
        start=1
    ):

        print()
        print(
            "-" * 70
        )

        print(
            f"#{index} "
            f"{candidate['name']}"
        )

        print(
            f"Score: "
            f"{candidate['score']:.2f}/100"
        )

        print(
            f"Resume: "
            f"{candidate['file']}"
        )

        print(
            f"Experience detected: "
            f"{candidate['candidate_experience']} years"
        )

        if candidate[
            "matched_must_have"
        ]:

            print(
                "Matched required: "
                + ", ".join(
                    candidate[
                        "matched_must_have"
                    ]
                )
            )

        if candidate[
            "missing_must_have"
        ]:

            print(
                "Missing required: "
                + ", ".join(
                    candidate[
                        "missing_must_have"
                    ]
                )
            )

        if candidate[
            "matched_nice_to_have"
        ]:

            print(
                "Matched preferred: "
                + ", ".join(
                    candidate[
                        "matched_nice_to_have"
                    ]
                )
            )

    print()
    print(
        "=" * 70
    )

    print(
        "\nTOP RECOMMENDATIONS"
    )

    for index, candidate in enumerate(
        ranked[:5],
        start=1
    ):

        print(
            f"{index}. "
            f"{candidate['name']} "
            f"— "
            f"{candidate['score']:.2f}%"
        )


# ============================================================
# MAIN
# ============================================================

async def main():

    # --------------------------------------------------------
    # VALIDATION
    # --------------------------------------------------------

    if not SERVER_FILE.exists():

        print_error(
            f"MCP server not found:\n"
            f"{SERVER_FILE}"
        )

        return

    if not RESUME_DIR.exists():

        print_error(
            f"Resume directory not found:\n"
            f"{RESUME_DIR}"
        )

        return

    # --------------------------------------------------------
    # ONE MCP CONNECTION FOR EVERYTHING
    # --------------------------------------------------------

    print_header(
        "STARTING RESUME MATCHING AGENT"
    )

    print(
        "\nStarting MCP filesystem server..."
    )

    server_params = get_server_params()

    try:

        async with stdio_client(
            server_params
        ) as (
            read_stream,
            write_stream
        ):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                print(
                    "Initializing MCP connection..."
                )

                await session.initialize()

                print(
                    "MCP initialized successfully."
                )

                # ------------------------------------------------
                # MCP INFORMATION
                # ------------------------------------------------

                await show_mcp_information(
                    session
                )

                # ------------------------------------------------
                # JOB DESCRIPTION
                # ------------------------------------------------

                job_description = (
                    get_job_description()
                )

                if not job_description.strip():

                    print_error(
                        "Job description is empty."
                    )

                    return

                # ------------------------------------------------
                # PARSE JD
                # ------------------------------------------------

                print_header(
                    "RESUME MATCHING AGENT"
                )

                print(
                    "\n[1] Parsing Job Description..."
                )

                requirements = (
                    extract_requirements(
                        job_description
                    )
                )

                print(
                    "Requirements extracted:"
                )

                print(
                    json.dumps(
                        requirements,
                        indent=2
                    )
                )

                # ------------------------------------------------
                # RETRIEVE RESUMES
                # ------------------------------------------------

                print(
                    "\n[2] Retrieving resumes "
                    "through MCP..."
                )

                candidates = (
                    await retrieve_resumes(
                        session
                    )
                )

                if not candidates:

                    print_error(
                        "No resumes were retrieved."
                    )

                    return

                # ------------------------------------------------
                # RANK
                # ------------------------------------------------

                print(
                    "\n[3] Ranking candidates..."
                )

                ranked = rank_candidates(
                    candidates,
                    requirements
                )

                print(
                    "Candidates ranked successfully."
                )

                # ------------------------------------------------
                # FINAL RESULTS
                # ------------------------------------------------

                print(
                    "\n[4] Generating final "
                    "recommendations..."
                )

                display_results(
                    ranked,
                    requirements
                )

                print()
                print(
                    "=" * 60
                )

                print(
                    "          PROCESS COMPLETE"
                )

                print(
                    "=" * 60
                )

    except Exception as e:

        print_error(
            f"MCP/Agent error: {e}"
        )

        print()
        print(
            "Check that:"
        )

        print(
            f"  1. {SERVER_FILE.name} exists"
        )

        print(
            "  2. filesystem_mcp_server.py "
            "does not print to stdout"
        )

        print(
            "  3. filesystem_mcp_server.py "
            "uses server.run('stdio')"
        )

        print(
            "  4. Resume folder contains files"
        )

        print(
            "  5. pypdf works inside this .venv"
        )


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        print(
            "\n\nProcess stopped by user."
        )