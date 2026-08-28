from pathlib import Path
from typing import Any
import json
import time


from pypdf import PdfReader
from mcp.server.mcpserver import MCPServer


# ============================================================
# CONFIGURATION
# ============================================================

SERVER_NAME = "resume-filesystem-mcp"
SERVER_VERSION = "1.0.0"

BASE_DIR = Path(__file__).parent.resolve()

# IMPORTANT:
# Your actual folder is "Resume", not "resumes"
RESUME_DIR = BASE_DIR / "Resume"

RESUME_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# MCP SERVER
# ============================================================

server = MCPServer(
    name=SERVER_NAME,
    version=SERVER_VERSION,
    description=(
        "Filesystem MCP server for a Resume Matching RAG system. "
        "Provides tools to discover, read, search and process resumes."
    ),
    instructions=(
        "Use the filesystem tools to discover and retrieve candidate resumes."
    ),
)


# ============================================================
# HELPER - SAFE PATH
# ============================================================

def safe_path(file_path: str) -> Path:
    """
    Resolve a path while preventing access outside Resume directory.
    """

    requested = Path(file_path)

    if not requested.is_absolute():
        requested = RESUME_DIR / requested

    resolved = requested.resolve()

    try:
        resolved.relative_to(RESUME_DIR)
    except ValueError:
        raise ValueError(
            "Access denied: path must remain inside the Resume directory."
        )

    return resolved


# ============================================================
# HELPER - READ RESUME
# ============================================================

def extract_file_content(path: Path) -> str:
    """
    Extract text from TXT, MD and PDF files.
    """

    extension = path.suffix.lower()

    if extension == ".pdf":
        reader = PdfReader(str(path))

        pages = []

        for page in reader.pages:
            try:
                text = page.extract_text() or ""
                pages.append(text)
            except Exception:
                pages.append("")

        return "\n".join(pages)

    if extension in {".txt", ".md", ".csv", ".json"}:
        return path.read_text(
            encoding="utf-8",
            errors="replace"
        )

    # Try text extraction for other formats
    try:
        return path.read_text(
            encoding="utf-8",
            errors="replace"
        )
    except Exception:
        return ""


# ============================================================
# TOOL 1 - LIST FILES
# ============================================================

def list_files(directory: str = "") -> dict[str, Any]:
    """
    List resume files from the Resume directory.
    """

    try:
        target = safe_path(directory)

        if not target.exists():
            return {
                "success": False,
                "error": f"Directory does not exist: {directory}"
            }

        if not target.is_dir():
            return {
                "success": False,
                "error": f"Not a directory: {directory}"
            }

        files = []

        for path in target.rglob("*"):

            if not path.is_file():
                continue

            files.append(
                {
                    "name": path.name,
                    "path": str(path.relative_to(RESUME_DIR)),
                    "extension": path.suffix.lower(),
                    "size": path.stat().st_size
                }
            )

        files.sort(key=lambda x: x["name"].lower())

        return {
            "success": True,
            "directory": (
                "."
                if target == RESUME_DIR
                else str(target.relative_to(RESUME_DIR))
            ),
            "count": len(files),
            "files": files
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


server.add_tool(
    list_files,
    name="list_files",
    description="List resume files available in the Resume directory."
)


# ============================================================
# TOOL 2 - READ FILE
# ============================================================

def read_file(file_path: str) -> dict[str, Any]:
    """
    Read a resume file.

    PDF files are processed using pypdf.
    Text files are read as UTF-8.
    """

    try:
        path = safe_path(file_path)

        if not path.exists():
            return {
                "success": False,
                "error": f"File not found: {file_path}"
            }

        if not path.is_file():
            return {
                "success": False,
                "error": f"Not a file: {file_path}"
            }

        max_size = 20 * 1024 * 1024

        if path.stat().st_size > max_size:
            return {
                "success": False,
                "error": "File is too large to process."
            }

        content = extract_file_content(path)

        return {
            "success": True,
            "file": str(path.relative_to(RESUME_DIR)),
            "extension": path.suffix.lower(),
            "size": path.stat().st_size,
            "content_length": len(content),
            "content": content
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


server.add_tool(
    read_file,
    name="read_file",
    description="Read and extract text from a resume file including PDF files."
)


# ============================================================
# TOOL 3 - WRITE FILE
# ============================================================

def write_file(
    file_path: str,
    content: str
) -> dict[str, Any]:
    """
    Write a text file inside the Resume directory.
    """

    try:
        path = safe_path(file_path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        path.write_text(
            content,
            encoding="utf-8"
        )

        return {
            "success": True,
            "file": str(path.relative_to(RESUME_DIR)),
            "size": len(content),
            "message": "File written successfully."
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


server.add_tool(
    write_file,
    name="write_file",
    description="Write text content to a file inside the Resume directory."
)


# ============================================================
# TOOL 4 - SEARCH FILES
# ============================================================

def search_files(
    query: str,
    extension: str = ""
) -> dict[str, Any]:
    """
    Search resume contents for a keyword or phrase.

    Supports PDF and text files.
    """

    try:

        if not query or not query.strip():
            return {
                "success": False,
                "error": "Search query cannot be empty."
            }

        query_lower = query.lower()

        if extension:
            extension = extension.lower()

            if not extension.startswith("."):
                extension = "." + extension

        results = []

        for path in RESUME_DIR.rglob("*"):

            if not path.is_file():
                continue

            if extension and path.suffix.lower() != extension:
                continue

            try:
                content = extract_file_content(path)

                if query_lower in content.lower():

                    results.append(
                        {
                            "file": str(
                                path.relative_to(RESUME_DIR)
                            ),
                            "extension": path.suffix.lower(),
                            "size": path.stat().st_size
                        }
                    )

            except Exception:
                continue

        return {
            "success": True,
            "query": query,
            "count": len(results),
            "results": results
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


server.add_tool(
    search_files,
    name="search_files",
    description="Search resume files for a keyword or phrase."
)


# ============================================================
# TOOL 5 - WATCH DIRECTORY
# ============================================================

def watch_directory(
    seconds: int = 10
) -> dict[str, Any]:
    """
    Monitor the Resume directory for newly added files.
    """

    try:

        seconds = max(
            1,
            min(seconds, 60)
        )

        initial_files = {
            str(path.relative_to(RESUME_DIR))
            for path in RESUME_DIR.rglob("*")
            if path.is_file()
        }

        start = time.time()

        while time.time() - start < seconds:

            time.sleep(1)

            current_files = {
                str(path.relative_to(RESUME_DIR))
                for path in RESUME_DIR.rglob("*")
                if path.is_file()
            }

            new_files = current_files - initial_files

            if new_files:

                return {
                    "success": True,
                    "detected": True,
                    "new_files": sorted(new_files),
                    "message": "New file(s) detected."
                }

        return {
            "success": True,
            "detected": False,
            "new_files": [],
            "message": "No new files detected."
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


server.add_tool(
    watch_directory,
    name="watch_directory",
    description="Monitor the Resume directory for newly added files."
)


# ============================================================
# TOOL 6 - BATCH PROCESS
# ============================================================

def batch_process(
    files: list[str]
) -> dict[str, Any]:
    """
    Process multiple resume files in one MCP request.
    """

    results = []

    for file_path in files:

        try:

            path = safe_path(file_path)

            if not path.exists():

                results.append(
                    {
                        "file": file_path,
                        "success": False,
                        "error": "File not found."
                    }
                )

                continue

            if not path.is_file():

                results.append(
                    {
                        "file": file_path,
                        "success": False,
                        "error": "Not a file."
                    }
                )

                continue

            content = extract_file_content(path)

            results.append(
                {
                    "file": file_path,
                    "success": True,
                    "extension": path.suffix.lower(),
                    "size": path.stat().st_size,
                    "content_length": len(content),
                    "content": content
                }
            )

        except Exception as e:

            results.append(
                {
                    "file": file_path,
                    "success": False,
                    "error": str(e)
                }
            )

    successful = sum(
        1
        for result in results
        if result["success"]
    )

    return {
        "success": True,
        "total_files": len(files),
        "processed": successful,
        "failed": len(files) - successful,
        "results": results
    }


server.add_tool(
    batch_process,
    name="batch_process",
    description="Process multiple resume files in a single MCP request."
)


# ============================================================
# RESOURCE 1 - RESUME FILESYSTEM
# ============================================================

@server.resource(
    "filesystem://resumes",
    name="resume_filesystem",
    title="Resume Filesystem",
    description="Information about available resume files.",
    mime_type="application/json"
)
def resume_filesystem_resource() -> str:

    return json.dumps(
        {
            "server": SERVER_NAME,
            "version": SERVER_VERSION,
            "resume_directory": str(RESUME_DIR),
            "files": list_files()
        },
        indent=2
    )


# ============================================================
# RESOURCE 2 - CONFIGURATION
# ============================================================

@server.resource(
    "config://filesystem",
    name="filesystem_configuration",
    title="Filesystem Configuration",
    description="Filesystem MCP server configuration.",
    mime_type="application/json"
)
def filesystem_configuration_resource() -> str:

    return json.dumps(
        {
            "server_name": SERVER_NAME,
            "server_version": SERVER_VERSION,
            "base_directory": str(BASE_DIR),
            "resume_directory": str(RESUME_DIR),
            "resume_directory_exists": RESUME_DIR.exists(),
            "supported_formats": [
                ".pdf",
                ".txt",
                ".md",
                ".csv",
                ".json"
            ],
            "security": {
                "path_traversal_protection": True,
                "restricted_to_resume_directory": True
            },
            "tools": [
                "list_files",
                "read_file",
                "write_file",
                "search_files",
                "watch_directory",
                "batch_process"
            ]
        },
        indent=2
    )


# ============================================================
# START MCP SERVER
# ============================================================

if __name__ == "__main__":
    server.run(transport="stdio")