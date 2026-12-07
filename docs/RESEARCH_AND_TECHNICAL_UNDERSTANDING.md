# M1.1 – Research and Technical Understanding

**Project:** Creation of Intelligent Bug Diagnosis Platform with Fix Recommendation Assistance

## 1. Purpose of this Research

The purpose of this study is to understand how software bugs are reported and investigated, and how information retrieval and language-processing techniques can help developers find related defects and possible fixes.

BugScope accepts a bug report, analyses the available information, searches previously reported defects and presents findings that can help developers investigate the problem.

The platform is designed to support developer investigation. Its findings are not a substitute for manual debugging, code review, reproduction or testing.

## 2. Software Defect Analysis Workflow

A software defect is an error or problem in a software application that causes it to behave incorrectly or unexpectedly.

A typical defect-analysis workflow contains these stages:

1. **Bug reporting:** A user or tester reports the problem with a title, description, steps to reproduce it, expected behaviour and actual behaviour.
2. **Initial review and triage:** The report is checked, categorised and assigned a priority so the team can decide how urgently it should be handled.
3. **Log and evidence analysis:** Developers examine stack traces, error messages, logs, screenshots and reproduction steps.
4. **Duplicate checking:** The team checks whether the same or a closely related issue has already been reported.
5. **Investigation and root-cause analysis:** Developers inspect the code, environment and related reports to identify the likely cause.
6. **Fix and verification:** A correction is made and tested to confirm that the issue is resolved.
7. **Closure and documentation:** The report is updated with the resolution and relevant information for future reference.

### How This Applies to BugScope

BugScope supports the early investigation stages. It collects bug details, performs initial triage, analyses logs, retrieves potentially related historical reports, identifies possible root causes and suggests remediation actions.

The platform uses five coordinated agents:

- Triage Agent
- Log Analysis Agent
- Root Cause Analysis Agent
- Duplicate Detection Agent
- Remediation Agent

The final decision, implementation of fixes and verification remain with the developer.

## 3. Retrieval-Augmented Generation (RAG)

Retrieval-Augmented Generation, commonly called RAG, combines an information-retrieval step with a language-generation step.

A normal language model generates an answer using information learned during training and the prompt supplied by the user. In a RAG system, the application first searches an external knowledge source for relevant information. The retrieved information is then supplied to the language model as context for generating an answer.

### Basic RAG Workflow

1. Prepare a collection of reference documents.
2. Divide long documents into smaller, meaningful chunks.
3. Convert the chunks into embeddings.
4. Store the embeddings and their metadata in a searchable index or vector database.
5. Convert a new user query into an embedding.
6. Retrieve the most relevant chunks.
7. Provide the query and retrieved context to the language model.
8. Generate an answer grounded in the retrieved information.

### How Retrieval Applies to BugScope

When a developer submits a new bug report, BugScope searches its historical defect knowledge base for potentially related reports.

The retrieved records can provide context about similar symptoms, error messages, components and previously recorded resolutions.

The Root Cause, Duplicate Detection and Remediation Agents use the available diagnostic findings and retrieved historical information to produce structured results.

**Implementation distinction:** BugScope implements semantic retrieval and retrieval-supported agent analysis. It does not currently use a connected generative language model such as Gemini to generate responses. Therefore, the platform should not be described as a fully generative RAG system.

RAG does not guarantee that an answer is correct. Retrieved information may be incomplete or unrelated, so supporting records should be reviewed and suggestions verified by developers.

**Research reference:** Lewis et al. introduced RAG as an approach combining a pre-trained generator with retrieved external knowledge. See the reference list.

## 4. Semantic Similarity and Embeddings

Two bug reports may describe the same underlying problem using different words. A simple keyword search may fail to connect them.

For example:

- Report A: "Application crashes when the user signs in."
- Report B: "Login causes the program to terminate unexpectedly."

The wording is different, but the meaning is similar.

Semantic similarity is the process of estimating how close two pieces of text are in meaning.

An embedding is a numerical representation of text. An embedding model converts a sentence or document into a list of numbers (a vector). Texts with related meanings may have vectors that are close to one another in the embedding space.

A common similarity measure is cosine similarity. It compares the direction of two vectors. A higher score generally indicates greater similarity for models designed for this task.

The score should not automatically be treated as a probability or as proof that two bugs are duplicates.

### Implementation in BugScope

BugScope uses the `all-MiniLM-L6-v2` embedding model through an ONNX-based implementation.

The embedding model converts historical defect text and new bug-report queries into numerical vectors. These vectors are stored and searched using ChromaDB.

The retrieval module uses cosine-based similarity to identify potentially relevant historical records.

The retrieved results are ranked using similarity scores. Duplicate Detection also considers component compatibility and configured classification thresholds.

Similarity scores and agent confidence values are indicators used by the system. They are not calibrated probabilities.

## 5. Vector Search and Vector Databases

A vector database stores vector representations together with information about the original records. It provides a way to search for vectors that are close to a query vector.

For this project, a historical bug record can contain:

- Bug or issue ID
- Title
- Description
- Stack trace or error details
- Comments, where available
- Resolution information
- Source project
- URL or source reference
- Embedding for the relevant text

When a new report is submitted, its embedding can be compared with stored embeddings. The system retrieves potentially relevant records and uses their available information during diagnosis.

### Implementation in BugScope

BugScope uses **ChromaDB** as its persistent vector database.

The `bug_knowledge_base` collection stores historical defect records, embeddings and associated metadata.

The implementation uses:

- ChromaDB for vector storage and retrieval.
- `all-MiniLM-L6-v2` through ONNX for embedding generation.
- Cosine-based similarity for retrieving related records.
- Metadata such as bug IDs and component information to support result interpretation.

The reusable retrieval functionality is implemented in `src/semantic_retrieval.py`.

The original historical collection contained 63 records. The collection currently contains 64 records after the addition of the `BUG-TEST-001` test record through Knowledge Base Growth.

The test record should not be interpreted as an independently verified production defect or fix.

## 6. Historical Bug-Report Sources and Preparation

Historical defect reports are useful because they contain examples of software problems, discussions and resolutions.

The project uses a historical defect knowledge base containing records associated with Mozilla, Apache, Eclipse and illustrative sample entries.

Potential external sources for additional historical records include:

- **Mozilla:** Bugzilla provides a REST API that can be used to access bug records from supported Bugzilla installations.
- **Apache:** Apache projects use issue-tracking systems, including Jira for many projects. Relevant issues can be examined for titles, descriptions, comments, status and resolution, subject to the source's access and usage conditions.
- **Eclipse:** Eclipse project issue trackers provide historical issue information that can be studied for defect descriptions, discussions and resolutions. The available fields and access method depend on the tracker used by the project.

### Data Preparation Process

A suitable historical defect preparation process includes:

1. Select relevant projects and define which issue fields are needed.
2. Collect records using the source's permitted API or export facility.
3. Keep the original issue ID and source reference so each record can be traced.
4. Remove empty, irrelevant or unusable records.
5. Standardise field names and text formats.
6. Separate long reports into meaningful sections, such as descriptions, stack traces, discussions and resolutions.
7. Generate embeddings for the prepared records.
8. Store the vectors and metadata in the vector database.
9. Test retrieval with sample bug reports and manually check whether the returned records are relevant.

The project should record the source and collection date for each dataset. Public availability does not automatically mean that every record can be copied or redistributed without restrictions; source terms and project policies should be checked.

The historical dataset includes illustrative sample records. Source labels and metadata should not be treated as proof that every record was independently downloaded or verified from the corresponding external issue tracker.

## 7. Technology Choices and Implementation Status

The following table describes the technologies considered for the project and their current implementation status.

| Area | Technology | Purpose and status |
|---|---|---|
| Programming language | Python | Implemented; application logic and agent processing |
| User interface | Streamlit | Implemented; bug submission and results display |
| Backend / API | FastAPI | Proposed; not part of the current verified implementation |
| Data processing | Pandas and Python text-processing libraries | Used for data handling and processing |
| Embedding model | all-MiniLM-L6-v2 ONNX | Implemented; generates text embeddings |
| Vector database | ChromaDB | Implemented; stores embeddings and retrieves similar historical defects |
| RAG framework | LangChain | Proposed; not currently integrated |
| Language model | Google Gemini API | Proposed; not currently integrated |
| Submission database | SQLite | Implemented; stores submitted reports and diagnosis information |
| Version control | Git and GitHub | Used for source-code version control and repository hosting |

### Implementation Note

The current BugScope prototype uses Streamlit, SQLite and ChromaDB. It uses the `all-MiniLM-L6-v2` ONNX embedding model for semantic retrieval.

The application includes rule-based triage and log analysis, root-cause analysis, duplicate detection and remediation agents. These agents are coordinated through the agent orchestrator.

Additional implemented functionality includes:

- Structured diagnostic findings in the Streamlit interface.
- Defect Pattern Analytics.
- Knowledge Base Growth with required-field validation, explicit fix confirmation and duplicate Bug ID prevention.
- Historical defect retrieval and similarity-based matching.

FastAPI, LangChain and Gemini API integration are not part of the currently verified implementation.

## 8. Summary

This research identifies the main ideas and technologies used in the BugScope platform:

- Defect analysis provides the workflow for reviewing and resolving software problems.
- Semantic embeddings help identify reports that describe related problems using different wording.
- ChromaDB provides persistent vector storage and similarity-based historical defect retrieval.
- The `all-MiniLM-L6-v2` ONNX model generates embeddings for semantic search.
- Historical defect records provide supporting context for root-cause analysis, duplicate detection and remediation recommendations.
- A coordinated multi-agent workflow organises the different stages of bug diagnosis.
- SQLite stores submitted reports and related processing information.
- Defect Analytics and Knowledge Base Growth extend the platform with reporting and controlled addition of resolved defect records.

BugScope has implemented the main retrieval and multi-agent diagnosis workflow. Further work can include collecting and validating additional real-world defect records, evaluating retrieval relevance with labelled test data, improving component matching and measuring diagnostic performance across a wider range of defects.

The platform's suggestions should support developer investigation rather than replace developer verification.

## References

1. Lewis, P. et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* NeurIPS 2020. https://arxiv.org/abs/2005.11401
2. Sentence Transformers documentation. *Semantic Textual Similarity.* https://sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html
3. Sentence Transformers documentation. *Usage.* https://sbert.net/docs/sentence_transformer/usage/usage.html
4. Mozilla Wiki. *Bugzilla: REST API.* https://wiki.mozilla.org/Bugzilla:REST_API