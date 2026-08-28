# Resume Matching RAG System using MCP

## Overview

This project implements a Resume Matching system using the Model Context Protocol (MCP).

The system reads candidate resumes through an MCP filesystem server, extracts relevant information from resumes, parses a Job Description, and ranks candidates based on their skills and experience.

The project demonstrates how MCP can be used to replace custom filesystem integrations with standardized MCP tools.

---

## Architecture

```text
                    Job Description
                           |
                           v
                +----------------------+
                |  Matching Agent      |
                |                      |
                | JD Parsing           |
                | Requirement Extract  |
                | Candidate Ranking    |
                +----------+-----------+
                           |
                           | MCP Client
                           v
                +----------------------+
                | Filesystem MCP       |
                | Server               |
                +----------+-----------+
                           |
             +-------------+-------------+
             |             |             |
             v             v             v
        list_files    batch_process  search_files
             |
             v
       Resume Directory
             |
             v
        PDF / Text Files


        Learning Objectives

This project demonstrates:

Understanding Model Context Protocol (MCP)
Implementing an MCP filesystem server
Creating standardized MCP tool interfaces
Reading and processing PDF resumes
Discovering files through MCP
Batch processing multiple resumes
Parsing Job Descriptions
Matching candidate skills with job requirements
Ranking candidates based on relevance

Technology Stack
Python
MCP Python SDK
pypdf
asyncio
JSON
Regular Expressions
PDF text extraction

MCP Server

The filesystem_mcp_server.py file implements the filesystem MCP server.

The server restricts filesystem access to the Resume directory and provides the following tools.

MCP Tools
1. list_files

Discovers resume files available in the Resume directory.

2. read_file

Reads a resume and extracts its text.

PDF files are processed using pypdf.

3. write_file

Writes text content to a file inside the Resume directory.

4. search_files

Searches resume contents for a keyword or phrase.

5. watch_directory

Monitors the Resume directory for newly added files.

6. batch_process

Processes multiple resume files through a single MCP request.

MCP Resources

The server exposes the following resources:

filesystem://resumes

Provides information about available resume files.

config://filesystem

Provides filesystem server configuration and security information.

Security

The filesystem server includes path traversal protection.

All requested paths are resolved and verified to remain inside the configured Resume directory.

This prevents access to files outside the permitted directory.

Resume Matching Workflow

The matching agent performs the following steps:

Starts the filesystem MCP server.
Establishes an MCP stdio connection.
Initializes the MCP session.
Discovers available MCP tools.
Discovers available MCP resources.
Loads a Job Description.
Extracts required skills and experience.
Calls the MCP list_files tool.
Discovers available resume files.
Calls the MCP batch_process tool.
Retrieves resume content through MCP.
Calculates candidate matching scores.
Ranks candidates.
Displays the final recommendations.
Matching Algorithm

Candidate scores are calculated using:

Required skill matching
Preferred skill matching
Candidate experience
Role relevance

Required skills have the highest weight because they represent essential requirements from the Job Description.

The system produces a score between 0 and 100.