# Resume RAG – Intelligent Job Matching System

## Project Overview

This project implements a Retrieval-Augmented Generation (RAG) based
resume screening and job matching system.

The system processes resumes, extracts metadata, creates semantic
embeddings, stores resume chunks in a vector database, and retrieves
the most relevant candidates for a given job description.

## Objectives

- Implement document chunking and embedding
- Build a vector database
- Implement semantic search
- Implement resume retrieval
- Extract resume metadata
- Match candidates against job descriptions
- Implement hybrid skill-based matching
- Calculate candidate match scores
- Provide match reasoning
- Measure retrieval accuracy and latency

## Technology Stack

- Python
- OpenRouter API
- OpenAI Embedding Model
- ChromaDB
- PyMuPDF
- Pandas
- Matplotlib
- Jupyter Notebook
- VS Code

## Project Structure

```text
Resume_RAG_Project/
│
├── Resume/
│   └── 30+ resume PDFs
│
├── Job_Descriptions/
│   ├── job_01.txt
│   ├── job_02.txt
│   ├── job_03.txt
│   ├── job_04.txt
│   └── job_05.txt
│
├── chroma_db/
│
├── resume_rag.py
├── job_matcher.py
├── search.py
├── Resume_RAG_Analysis.ipynb
├── requirements.txt
├── .env
├── .gitignore
└── README.md


Diagram : 


                    START
                      |
                      v
              ┌──────────────┐
              │   Parse JD   │
              └──────┬───────┘
                     |
                     v
          ┌──────────────────────┐
          │ Extract Requirements │
          └──────────┬───────────┘
                     |
                     v
          ┌──────────────────────┐
          │   Search Resumes     │
          │       (RAG)          │
          └──────────┬───────────┘
                     |
                     v
          ┌──────────────────────┐
          │  Rank Candidates     │
          └──────────┬───────────┘
                     |
                     v
          ┌──────────────────────┐
          │  Generate Report     │
          └──────────┬───────────┘
                     |
                     v
          ┌──────────────────────┐
          │  Human Feedback      │
          │  / Conversation      │
          └──────────┬───────────┘
                     |
                     v
                    END