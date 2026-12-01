# Milestone 3 – Agent Implementation and Validation

## 1. Overview

Milestone 3 extends the BugScope Intelligent Bug Diagnosis Platform with three additional agents:

1. Root Cause Agent
2. Duplicate Detection Agent
3. Remediation Agent

These agents work with the existing Triage Agent and Log Analysis Agent through the Agent Orchestrator.

The system uses semantic retrieval over a historical defect knowledge base to support root-cause analysis and duplicate detection.

## 2. Implementation Details

### 2.1 Semantic Retrieval

- Implemented in `src/semantic_retrieval.py`.
- Uses ChromaDB for persistent vector storage.
- Uses the `all-MiniLM-L6-v2` ONNX embedding model.
- Indexed 63 historical defect records.
- Uses cosine distance for semantic search.
- Converts cosine distance into a similarity score for ranking.

Similarity scores are ranking indicators and are not calibrated probabilities.

### 2.2 Root Cause Agent

Implemented in `src/root_cause_agent.py`.

Responsibilities:
- Uses triage and log-analysis findings.
- Retrieves related historical defects.
- Identifies possible null-reference and network-related failures.
- Generates root-cause hypotheses.
- Provides confidence indicators and supporting evidence.
- Reports insufficient evidence when no reasonable hypothesis is available.

Confidence scores are heuristic indicators, not calibrated probabilities.

### 2.3 Duplicate Detection Agent

Implemented in `src/duplicate_detection_agent.py`.

Responsibilities:
- Searches historical defects and previous BugScope submissions.
- Ranks matching reports using semantic similarity.
- Classifies issues as Duplicate, Related, New Issue, or Insufficient Evidence.
- Provides matching bug IDs, similarity scores and available historical details.

Initial similarity thresholds:
- Duplicate: 0.80 and above.
- Related: 0.50 to below 0.80.
- New Issue: below 0.50.

These are initial configurable thresholds and require further evaluation against labelled test data.

### 2.4 Remediation Agent

Implemented in `src/remediation_agent.py`.

Responsibilities:
- Uses root-cause, triage, log-analysis and duplicate-detection findings.
- Generates actionable investigation and remediation recommendations.
- Uses historical FIXED records when relevant.
- Separates historical evidence from general best-practice recommendations.
- Includes validation steps and an investigation checklist.

The agent does not claim that a suggested action is a confirmed fix unless supported by relevant historical evidence.

## 3. Agent Orchestration

Implemented in `src/agent_orchestrator.py`.

The orchestrator executes five agents:

1. Triage Agent
2. Log Analysis Agent
3. Root Cause Agent
4. Duplicate Detection Agent
5. Remediation Agent

It collects their structured outputs and records individual agent execution statuses.

## 4. Validation Performed

### 4.1 Python Compilation

The following files were checked:

- `src/root_cause_agent.py`
- `src/duplicate_detection_agent.py`
- `src/remediation_agent.py`
- `src/agent_orchestrator.py`

### 4.2 Integration Test

A sample login failure containing a NullPointerException was passed through the orchestrator.

Observed findings included:

- High severity and P2 priority.
- Authentication component identification.
- NullPointerException detection.
- Failure-point identification.
- A null-reference root-cause hypothesis.
- Historical defect retrieval.
- Duplicate detection against previous submissions.
- Null-validation investigation recommendations.

All five agents completed execution in the tested scenario.

### 4.3 JSON Serialization

The integrated orchestrator output was passed to Python's `json.dumps()`.

Result: PASSED.

This verifies that the tested integrated output can be serialized as JSON.

## 5. Limitations

- The historical knowledge base contains a relatively small set of 63 records.
- Some records are illustrative examples rather than independently verified production defects.
- Similarity scores do not prove that two issues have the same root cause.
- Duplicate classification thresholds have not yet been calibrated using a labelled evaluation dataset.
- Root-cause confidence scores are heuristic.
- Root-cause hypotheses currently cover selected error patterns rather than every possible failure type.
- Remediation recommendations provide investigation guidance and do not automatically generate or apply code patches.
- Historical resolution records are not all confirmed code fixes; only relevant FIXED records are considered as historical fixes.

## 6. Conclusion

The three Milestone 3 agents have been implemented and integrated with the existing triage and log-analysis agents. The tested orchestration scenario completed successfully, and its structured output passed JSON serialization.

Further validation and structured findings display are the next development steps.