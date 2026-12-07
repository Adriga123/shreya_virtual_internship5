# BugScope – Intelligent Bug Diagnosis Platform

An AI-assisted defect diagnosis platform that analyses software bug reports, identifies potential root causes, detects related historical defects, and recommends remediation actions.

## 1. Project Overview

BugScope is a Streamlit-based application designed to support software defect analysis through multiple coordinated diagnostic agents and a historical defect knowledge base.

The platform combines rule-based analysis, semantic retrieval, vector search, and historical resolution information to provide structured diagnostic findings.

## 2. Key Features

- Bug report submission through text input and file uploads.
- Support for `.txt`, `.log`, `.md`, and `.pdf` files.
- SQLite storage for submitted bug reports.
- Historical defect knowledge base using ChromaDB.
- Semantic retrieval using ONNX-based vector embeddings.
- Five coordinated diagnostic agents:
  - Triage Agent
  - Log Analysis Agent
  - Root Cause Analysis Agent
  - Duplicate Detection Agent
  - Remediation Agent
- Structured diagnosis and analysis reports.
- Defect Pattern Analytics dashboard.
- Semantic clustering of related historical defects.
- Historical resolution analysis.
- Knowledge Base Growth through confirmed resolved bug submissions.
- Duplicate record prevention and insertion verification.

## 3. Technology Stack

| Area | Technologies |
|---|---|
| Programming Language | Python 3.12 |
| Frontend | Streamlit |
| Data Processing | Pandas, NumPy |
| Database | SQLite |
| Vector Database | ChromaDB |
| Embedding Model | ONNX `all-MiniLM-L6-v2` |
| Similarity Search | Semantic retrieval and cosine similarity |
| Document Processing | PyMuPDF |
| Version Control | Git and GitHub |

## 4. Project Structure

```text
shreya_virtual_internship5/
│
├── src/
│   ├── app.py
│   ├── agent_orchestrator.py
│   ├── triage_agent.py
│   ├── log_analysis_agent.py
│   ├── root_cause_agent.py
│   ├── duplicate_detection_agent.py
│   ├── remediation_agent.py
│   ├── semantic_retrieval.py
│   ├── defect_analytics.py
│   └── knowledge_base_growth.py
│
├── data/
│   ├── submissions.db
│   ├── chroma_db/
│   ├── processed/
│   └── sample/
│
├── docs/
│   ├── README.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── TECH_STACK.md
│   ├── HISTORICAL_DEFECT_KNOWLEDGE_BASE.md
│   ├── M2_ACCURACY_VALIDATION.md
│   ├── M3_VALIDATION.md
│   ├── DEFECT_ANALYTICS.md
│   ├── KNOWLEDGE_BASE_GROWTH.md
│   └── RESEARCH_AND_TECHNICAL_UNDERSTANDING.md
│
├── architecture/
├── requirements.txt
└── readme.md
```

## 5. Application Modules

### Bug Diagnosis

Submitted bug reports are processed through the diagnostic orchestrator. The agents perform triage, log analysis, root-cause hypothesis generation, duplicate detection, and remediation recommendation.

### Historical Defect Knowledge Base

ChromaDB stores historical defect documents, embeddings, and metadata. Semantic retrieval identifies related records for use during diagnosis.

### Defect Pattern Analytics

The analytics dashboard examines severity, priority, affected components, recurring exceptions, root-cause patterns, duplicate classifications, remediation recommendations, historical resolutions, and submission trends.

It also groups related historical defects using embedding similarity.

### Knowledge Base Growth

Users can submit resolved bug information after explicitly confirming the fix. The module validates required fields, prevents duplicate records, inserts the new document into ChromaDB, and verifies successful insertion.

## 6. Installation and Execution

### Prerequisites

- Python 3.10 or later
- Git
- Windows PowerShell (for the commands below)

### Setup

Open PowerShell in the project directory:

```powershell
python -m venv .venv312
.venv312\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks virtual environment activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### Run the application

```powershell
python -m streamlit run src\app.py
```

## 7. Database and Storage

- SQLite stores submitted bug reports and diagnosis results.
- ChromaDB stores historical defect documents, vector embeddings, and metadata.
- The persistent vector database is located in `data/chroma_db`.
- The ChromaDB collection is named `bug_knowledge_base`.

## 8. Documentation

Detailed project documentation is available in the `docs/` directory.

See [Documentation Index](docs/README.md) for architecture, technical stack, implementation, and validation details.

## 9. Scope and Limitations

- Root-cause findings are hypotheses and should be reviewed by developers.
- Duplicate detection and semantic clustering identify similarity, not guaranteed duplicate defects.
- Remediation recommendations are suggestions, not automatically applied code fixes.
- Knowledge Base Growth relies on user-provided fix confirmation; it does not independently execute or verify software fixes.
- Analytics depend on the completeness of stored bug reports and agent results.
- Historical retrieval quality depends on the available records and their descriptions.
- The diagnostic agents use implemented analysis logic; the platform should not be described as an autonomous LLM-based system.

## 10. Conclusion

BugScope provides an integrated workflow for software defect submission, multi-agent diagnosis, historical defect retrieval, remediation assistance, and defect analytics.

The platform aims to make defect investigation more structured, consistent, and informed by previously documented software issues.