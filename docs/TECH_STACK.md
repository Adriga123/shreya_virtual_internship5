# BugScope – Technology Stack

## 1. Overview

BugScope is an AI-assisted defect diagnosis platform developed using Python. It combines rule-based analysis, semantic retrieval, historical defect knowledge, and specialised agents to support software bug diagnosis.

## 2. Implemented Technologies

| Layer | Technology | Purpose |
|---|---|---|
| Programming Language | Python 3.12 | Application and agent logic |
| User Interface | Streamlit | Bug submission, analysis results, and dashboards |
| Local Database | SQLite | Store submitted bug reports and analysis records |
| Vector Database | ChromaDB | Store and retrieve historical defect embeddings |
| Embedding Model | all-MiniLM-L6-v2 (ONNX) | Generate 384-dimensional text embeddings |
| Semantic Retrieval | ChromaDB similarity search | Retrieve related historical defects |
| PDF Processing | PyMuPDF | Extract text from PDF bug reports |
| Data Analysis | Pandas, NumPy | Process and analyse defect data |
| Agent Coordination | Custom Python orchestrator | Coordinate the five specialised agents |
| Text Processing | Python and regular expressions | Extract errors and analyse log patterns |
| Version Control | Git and GitHub | Track source-code changes |

## 3. Agent Components

The application includes five specialised agents:

1. **Triage Agent:** Classifies bugs and estimates severity and priority.
2. **Log Analysis Agent:** Examines error messages, logs, and stack traces.
3. **Root Cause Analysis Agent:** Uses retrieved historical defects and available evidence to identify possible causes.
4. **Duplicate Detection Agent:** Identifies potentially duplicate or related historical defects using semantic similarity.
5. **Remediation Agent:** Recommends debugging steps and possible fixes using available evidence and historical resolutions.

The custom Agent Orchestrator coordinates these components and combines their findings.

## 4. Historical Defect Knowledge Base

The historical defect knowledge base uses:

- ChromaDB for vector storage and retrieval.
- ONNX-based all-MiniLM-L6-v2 for embedding generation.
- 384-dimensional numerical embeddings.
- Historical defect records and metadata.
- Semantic similarity search to identify relevant records.

The original collection contains 63 records from Mozilla, Apache, Eclipse, and sample data. The current collection contains 64 records after adding a test record through the knowledge base growth functionality.

## 5. Additional Features

### Defect Analytics
Uses Python, Pandas, NumPy, and SQLite to analyse defect patterns, severity distribution, trends, and resolution information.

### Knowledge Base Growth
Uses developer-confirmed defect information, duplicate checks, ChromaDB insertion, and retrieval verification to support knowledge base updates.

## 6. Proposed Technologies

The following technologies are not currently integrated into the application:

- **FastAPI:** Proposed for a separate backend API.
- **LangChain:** Proposed as an orchestration framework.
- **Google Gemini API:** Proposed for future LLM-based analysis.

The current system uses custom Python agent logic and semantic retrieval. It should not be described as having a fully generative LLM-based diagnosis pipeline.

## 7. Development and Execution Environment

- Operating System: Windows
- Python Environment: Python 3.12 virtual environment
- Development Tools: Visual Studio Code and PowerShell
- Application Framework: Streamlit
- Repository Hosting: GitHub

## 8. Summary

BugScope combines Streamlit, Python, SQLite, ChromaDB, and ONNX-based semantic embeddings to provide an integrated defect diagnosis workflow. Its five specialised agents support triage, log analysis, root cause investigation, duplicate detection, and remediation recommendations.