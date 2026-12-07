# System Architecture – Intelligent Bug Diagnosis Platform

## 1. System Overview

The Intelligent Bug Diagnosis Platform, BugScope, analyses software bug reports and provides possible root causes, historical defect matches and remediation recommendations.

The system follows a multi-agent architecture supported by semantic retrieval from a historical defect knowledge base.

It accepts bug descriptions, stack traces, logs and uploaded files. The information is processed by five specialised agents, and their findings are combined into a structured diagnosis.

The platform is designed to assist developers during defect investigation. Its results require human review and verification.

## 2. System Architecture Diagram

![System Architecture](../architecture/architecturedig.png)

## 3. Main System Components

### 3.1 Bug Submission Module

- Accepts bug descriptions through direct text input.
- Collects stack traces and error logs.
- Supports uploading bug report files.
- Validates and stores submitted reports.
- Assigns a Bug ID to submitted reports.

### 3.2 Backend and Processing Layer

- Handles submitted bug reports.
- Coordinates processing and communication between system components.
- Prepares bug information for analysis and retrieval.
- Stores report and diagnosis information through SQLite.

### 3.3 Historical Defect Knowledge Base

- Contains historical defect records and illustrative sample entries.
- Stores defect information and associated metadata.
- Uses the `all-MiniLM-L6-v2` ONNX embedding model.
- Stores embeddings, documents and metadata in ChromaDB.
- Supports semantic retrieval of potentially related historical defects.

The original historical collection contained 63 records. The current collection contains 64 records following the addition of the `BUG-TEST-001` test record.

### 3.4 Agent Orchestrator

- Coordinates the five specialised agents.
- Controls the analysis workflow.
- Passes relevant information between agents.
- Collects individual agent findings and execution statuses.
- Combines the results into a structured diagnosis.

### 3.5 Results and Recommendation Module

- Displays bug classification and priority.
- Presents log-analysis findings.
- Shows possible root causes and supporting evidence.
- Displays similar historical defects and duplicate classifications.
- Provides suggested debugging actions and remediation recommendations.
- Presents structured diagnosis information.

### 3.6 Defect Analytics Module

- Analyses submitted bug reports and available diagnostic findings.
- Displays severity and priority distributions.
- Identifies recurring defect patterns.
- Provides component-wise and resolution-related summaries.
- Supports semantic clustering and agent analysis coverage.

### 3.7 Knowledge Base Growth Module

- Accepts resolved defect information for knowledge-base updates.
- Validates required fields.
- Requires explicit confirmation that a fix has been verified.
- Prevents duplicate Bug IDs.
- Adds approved records to ChromaDB.
- Verifies insertion through retrieval.

## 4. Agent Responsibilities

The platform consists of five specialised agents.

### 4.1 Triage Agent

- Examines the submitted bug report.
- Identifies the probable defect category.
- Estimates bug priority and severity.
- Organises initial bug information for further analysis.

### 4.2 Log Analysis Agent

- Examines error logs and stack traces.
- Identifies exceptions, error messages and suspicious execution patterns.
- Extracts useful technical information for diagnosis.

### 4.3 Root Cause Analysis Agent

- Analyses submitted bug information.
- Uses findings from triage and log analysis.
- Retrieves potentially relevant historical defects.
- Identifies possible causes of the reported problem.
- Provides root-cause hypotheses and supporting evidence.

### 4.4 Duplicate Detection Agent

- Compares submitted bugs with historical defect reports and previous submissions.
- Uses semantic similarity and vector retrieval.
- Considers component compatibility during classification.
- Identifies potentially duplicate, related or new issues.
- Provides relevant historical bug references and similarity scores.

### 4.5 Remediation Agent

- Examines diagnostic findings and relevant historical resolutions.
- Suggests debugging and investigation steps.
- Recommends potential fixes based on available evidence.
- Distinguishes historical fix evidence from general recommendations.
- Presents recommendations for developer review.

## 5. Agent Orchestration and Execution Flow

The Agent Orchestrator coordinates the execution of all five agents.

The workflow follows these steps:

1. The user submits a bug report through the Bug Submission Module.
2. The system validates and stores the submitted information.
3. The Triage Agent identifies the probable category and priority.
4. The Log Analysis Agent examines the stack trace and error logs.
5. The Root Cause Analysis Agent retrieves historical context and generates possible root-cause hypotheses.
6. The Duplicate Detection Agent identifies potentially duplicate or related issues.
7. The Remediation Agent generates investigation and remediation recommendations.
8. The Agent Orchestrator collects the findings and execution statuses.
9. The Results Module displays the structured diagnosis and recommendations.

The agents use the available diagnostic information and retrieval results. Their confidence values are heuristic indicators rather than calibrated probabilities.

## 6. Data Flow

### 6.1 Bug Diagnosis Flow

User Input → Bug Submission Module → SQLite Storage → Agent Orchestrator → Five Specialised Agents → Structured Diagnosis → Results Interface.

### 6.2 Historical Knowledge Base Flow

Historical Defect Records → Data Preparation → Text Processing → ONNX Embedding Generation → ChromaDB Storage → Semantic Retrieval.

### 6.3 Retrieval-Supported Diagnosis Flow

Submitted Bug → Query Embedding → ChromaDB Similarity Search → Retrieved Historical Defects → Diagnostic Agents → Root-Cause and Remediation Findings.

This is a retrieval-supported diagnostic workflow. A generative language model is not currently integrated.

### 6.4 Knowledge Base Growth Flow

Developer-Provided Resolved Bug → Required-Field Validation → Explicit Fix Confirmation → Duplicate ID Check → ChromaDB Insertion → Retrieval Verification.

## 7. Data Models

### 7.1 Bug Report Schema

The bug report schema represents a newly submitted software defect.

| Field | Description |
|---|---|
| bug_id | Unique identifier for the submitted bug |
| title | Short summary of the reported issue |
| description | Detailed explanation of the problem |
| category | Identified defect category |
| priority | Estimated priority of the bug |
| stack_trace | Technical execution trace |
| error_logs | Associated error messages and logs |
| file_path | Reference to an uploaded file, if applicable |
| status | Processing or diagnosis status |
| created_at | Submission timestamp |

### 7.2 Historical Defect Schema

The historical defect schema represents previously reported software issues stored in the knowledge base.

| Field | Description |
|---|---|
| chunk_id | Unique identifier for the stored record or text chunk |
| bug_id | Original historical bug identifier |
| project | Source project or dataset label |
| component | Software component associated with the defect |
| title | Historical bug title |
| content | Description and relevant defect information |
| chunk_type | Type of stored text content, where available |
| resolution | Recorded resolution, if available |
| source_url | Original issue reference, where available |

### 7.3 Vector Database Representation

Each indexed historical defect contains:

- Unique record identifier.
- Text document or chunk.
- Numerical embedding vector.
- Metadata describing the original defect.

The `all-MiniLM-L6-v2` ONNX embedding model generates 384-dimensional embeddings. ChromaDB stores the embeddings, documents and metadata for similarity-based retrieval.

The reusable semantic retrieval functionality is implemented in `src/semantic_retrieval.py`.

## 8. Technologies Used

| Component | Technology |
|---|---|
| Programming Language | Python |
| User Interface | Streamlit |
| Embedding Model | all-MiniLM-L6-v2 through ONNX |
| Vector Database | ChromaDB |
| Local Data Storage | SQLite |
| Data Processing | Pandas and Python libraries |
| Version Control | Git and GitHub |
| Backend API | FastAPI – proposed, not integrated |
| Orchestration Framework | LangChain – proposed, not integrated |
| LLM Integration | Google Gemini API – proposed, not integrated |

## 9. Implementation Status

The following components have been implemented in the current BugScope prototype:

- Bug submission and report processing.
- SQLite-based report persistence.
- Historical defect vector storage and semantic retrieval.
- ONNX-based embedding generation using `all-MiniLM-L6-v2`.
- Five-agent diagnosis workflow.
- Agent orchestration and structured findings display.
- Duplicate detection using similarity and component compatibility.
- Root-cause hypotheses and remediation recommendations.
- Defect Pattern Analytics.
- Knowledge Base Growth with validation and duplicate ID protection.

FastAPI, LangChain and Google Gemini API integration remain proposed components and are not part of the currently verified implementation.

## 10. Expected System Output

The platform provides:

- Bug category and priority.
- Analysis of stack traces and error logs.
- Potentially related historical defect reports.
- Root-cause hypotheses and supporting evidence.
- Duplicate or related issue classifications.
- Suggested debugging and remediation actions.
- Individual agent execution statuses.
- Structured diagnosis reports.
- Defect analytics and historical summaries.

### Knowledge Base Update and Feedback Loop

The platform includes a controlled process for improving the historical defect knowledge base.

1. A developer provides information about a resolved defect.
2. Required fields are validated.
3. The developer explicitly confirms that the fix has been verified.
4. The system checks whether the Bug ID already exists.
5. The approved record is inserted into ChromaDB.
6. Retrieval is used to verify the inserted record.
7. Future bug submissions can retrieve the record through semantic search.

The module relies on developer-provided confirmation. It does not independently execute or verify software fixes.

### LLM Integration

The architecture can be extended with a language model such as Google Gemini for natural-language explanation and generation.

However, Gemini API integration is not currently implemented. The existing diagnosis workflow uses rule-based processing, semantic retrieval and specialised agents.

## 11. Limitations

- Historical defect records may contain incomplete or inconsistent information.
- Semantic similarity does not prove that two reports describe identical defects.
- Duplicate detection thresholds require further evaluation using labelled data.
- Root-cause and recommendation confidence values are heuristic.
- Root-cause analysis covers selected patterns and may return insufficient evidence.
- Remediation recommendations require developer review and testing.
- Analytics depend on the completeness of submitted reports and historical metadata.
- The system does not automatically implement or verify software fixes.
- The platform does not currently integrate a generative language model.

## 12. Conclusion

BugScope implements a multi-agent architecture for software defect analysis, supported by semantic retrieval from a historical defect knowledge base.

The five agents work together to perform triage, log analysis, root-cause analysis, duplicate detection and remediation assistance.

ChromaDB and the `all-MiniLM-L6-v2` ONNX model support historical defect retrieval, while SQLite stores submitted reports and related diagnosis information.

Defect Analytics and Knowledge Base Growth extend the platform with defect-pattern analysis and controlled addition of resolved defect records.

BugScope provides an integrated developer-support workflow. Its findings and recommendations require human verification before any software correction is accepted.

Further evaluation using additional labelled real-world defect reports can help measure retrieval relevance and diagnostic performance.