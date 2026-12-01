
from math import sqrt

from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

try:
    from src.semantic_retrieval import (
        retrieve_related_defects,
        build_search_query
    )
    from src.storage import list_reports, get_report

except ModuleNotFoundError:
    from semantic_retrieval import (
        retrieve_related_defects,
        build_search_query
    )
    from storage import list_reports, get_report


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DUPLICATE_THRESHOLD = 0.80
RELATED_THRESHOLD = 0.50

DEFAULT_TOP_K = 5


# --------------------------------------------------
# TEXT UTILITIES
# --------------------------------------------------

def safe_text(value):
    """Convert values into clean searchable text."""

    if value is None:
        return ""

    text = str(value).strip()

    if text.lower() in {
        "none", "null", "nan", "unknown"
    }:
        return ""

    return text


def normalize_component(value):
    """
    Normalize component names for comparison.

    Unknown or unclassified values are treated
    as missing components, not valid matches.
    """

    value = safe_text(value).lower()

    normalized = "".join(
        character
        for character in value
        if character.isalnum()
    )

    unknown_values = {
        "",
        "unknown",
        "unclassified",
        "unknownunclassified",
        "notavailable",
        "na",
        "none",
        "null",
        "nan",
        "unassigned",
        "notassigned"
    }

    if normalized in unknown_values:
        return ""

    return normalized


def build_submission_document(report):
    """Build searchable text from a previous submission."""

    fields = [
        report.get("title"),
        report.get("description"),
        report.get("stack_trace"),
        report.get("error_logs"),
        report.get("affected_component"),
        report.get("severity"),
        report.get("priority")
    ]

    return "\n".join(
        safe_text(value)
        for value in fields
        if safe_text(value)
    )


def get_current_component(bug_report, triage_result=None):
    """Get the first valid known component."""

    triage_result = triage_result or {}
    bug_report = bug_report or {}

    possible_components = [
        triage_result.get("affected_component"),
        bug_report.get("affected_component"),
        bug_report.get("component")
    ]

    for component in possible_components:

        if normalize_component(component):
            return safe_text(component)

    return ""


# --------------------------------------------------
# COSINE SIMILARITY
# --------------------------------------------------

def calculate_cosine_similarity(vector_a, vector_b):
    """Calculate cosine similarity between two vectors."""

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    norm_a = sqrt(sum(a * a for a in vector_a))
    norm_b = sqrt(sum(b * b for b in vector_b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return float(max(
        0.0,
        min(1.0, dot_product / (norm_a * norm_b))
    ))


# --------------------------------------------------
# SEARCH PREVIOUS BUGSCOPE SUBMISSIONS
# --------------------------------------------------

def search_previous_submissions(
    query,
    top_k=DEFAULT_TOP_K,
    exclude_bug_id=None
):
    """
    Search previous SQLite submissions using
    the same ONNX embedding model as ChromaDB.

    Identical report documents are grouped so repeated
    submissions do not appear as independent candidates.
    """

    if not query or not query.strip():
        return []

    reports = list_reports(limit=1000)

    previous_reports = []
    documents = []

    seen_documents = {}

    for report_summary in reports:

        bug_id = safe_text(
            report_summary.get("bug_id")
        )

        if not bug_id:
            continue

        if exclude_bug_id and bug_id == exclude_bug_id:
            continue

        report = get_report(bug_id)

        if not report:
            continue

        document = build_submission_document(report)

        if not document:
            continue

        document_key = " ".join(
            document.lower().split()
        )

        if document_key in seen_documents:

            existing_index = seen_documents[document_key]

            previous_reports[existing_index][
                "duplicate_submission_count"
            ] += 1

            continue

        report["duplicate_submission_count"] = 1

        seen_documents[document_key] = len(previous_reports)

        previous_reports.append(report)
        documents.append(document)

    if not documents:
        return []

    embedding_function = DefaultEmbeddingFunction()

    query_embedding = embedding_function([query])[0]

    document_embeddings = embedding_function(documents)

    matches = []

    for report, document, embedding in zip(
        previous_reports,
        documents,
        document_embeddings
    ):

        similarity = calculate_cosine_similarity(
            query_embedding,
            embedding
        )

        matches.append({
            "bug_id": report.get("bug_id"),
            "title": report.get("title"),
            "description": report.get("description"),
            "component": report.get("affected_component"),
            "severity": report.get("severity"),
            "priority": report.get("priority"),
            "source": "BugScope Previous Submission",
            "source_type": "previous_submission",
            "resolution": None,
            "similarity": float(round(similarity, 4)),
            "duplicate_submission_count": report.get(
                "duplicate_submission_count", 1
            ),
            "document": document
        })

    matches.sort(
        key=lambda item: item["similarity"],
        reverse=True
    )

    return matches[:top_k]


# --------------------------------------------------
# COMPONENT COMPATIBILITY
# --------------------------------------------------

def check_component_compatibility(
    current_component,
    candidate_component
):
    """
    Check whether both reports have the same known component.

    Missing or unclassified components are not considered
    evidence of a component match.
    """

    current = normalize_component(current_component)
    candidate = normalize_component(candidate_component)

    if not current or not candidate:
        return False

    return current == candidate


# --------------------------------------------------
# RANK MATCHES
# --------------------------------------------------

def rank_matches_by_component(
    matches,
    current_component
):
    """
    Rank component-compatible matches first.

    Within each group, higher semantic similarity
    receives a higher rank.
    """

    for match in matches:

        match["component_match"] = (
            check_component_compatibility(
                current_component,
                match.get("component")
            )
        )

    matches.sort(
        key=lambda item: (
            item["component_match"],
            float(item.get("similarity", 0.0))
        ),
        reverse=True
    )

    return matches


# --------------------------------------------------
# CLASSIFY DUPLICATE STATUS
# --------------------------------------------------

def classify_duplicate_status(
    matches,
    current_component=None
):
    """
    Classify bugs using semantic similarity
    and known component compatibility.

    Duplicate requires:
    - Similarity >= DUPLICATE_THRESHOLD.
    - Both components are known.
    - Components match.

    Unknown components are never treated as matches.
    """

    if not matches:

        return (
            "Insufficient Evidence",
            "No comparable historical defects or previous "
            "submissions were available."
        )

    current = normalize_component(current_component)

    compatible_matches = []
    incompatible_matches = []

    for match in matches:

        candidate = normalize_component(
            match.get("component")
        )

        component_match = (
            bool(current)
            and bool(candidate)
            and current == candidate
        )

        match["component_match"] = component_match

        if component_match:
            compatible_matches.append(match)

        else:
            incompatible_matches.append(match)

    # --------------------------------------
    # 1. Check matching known components
    # --------------------------------------

    if compatible_matches:

        best_match = max(
            compatible_matches,
            key=lambda item: float(
                item.get("similarity", 0.0)
            )
        )

        best_score = float(
            best_match.get("similarity", 0.0)
        )

        if best_score >= DUPLICATE_THRESHOLD:

            return (
                "Duplicate",
                "A highly similar bug with a matching known "
                "component was found. Manual verification "
                "is required before confirming duplication."
            )

        if best_score >= RELATED_THRESHOLD:

            return (
                "Related",
                "A potentially related bug with a matching "
                "known component was found, but duplication "
                "is not established."
            )

    # --------------------------------------
    # 2. Check mismatched or unknown components
    # --------------------------------------

    if incompatible_matches:

        best_match = max(
            incompatible_matches,
            key=lambda item: float(
                item.get("similarity", 0.0)
            )
        )

        best_score = float(
            best_match.get("similarity", 0.0)
        )

        if best_score >= DUPLICATE_THRESHOLD:

            return (
                "Related",
                "A highly similar candidate was found, but "
                "component compatibility could not be "
                "established. It cannot be confirmed as a duplicate."
            )

        if best_score >= RELATED_THRESHOLD:

            candidate_component = normalize_component(
                best_match.get("component")
            )

            if not current:

                explanation = (
                    "A potentially related bug was found, "
                    "but the current report does not have a "
                    "known component. Component compatibility "
                    "cannot be established."
                )

            elif not candidate_component:

                explanation = (
                    "A potentially related bug was found, "
                    "but the candidate does not have a known "
                    "component. Component compatibility "
                    "cannot be established."
                )

            else:

                explanation = (
                    "A potentially related bug was found, "
                    "but its component does not match the "
                    "current report."
                )

            return (
                "Related",
                explanation
            )

    # --------------------------------------
    # 3. No sufficiently similar candidate
    # --------------------------------------

    return (
        "New Issue",
        "No sufficiently similar and component-compatible "
        "existing bug was found using the configured thresholds."
    )


# --------------------------------------------------
# DUPLICATE DETECTION AGENT
# --------------------------------------------------

def run_duplicate_detection_agent(
    bug_report,
    triage_result=None,
    log_analysis_result=None,
    exclude_bug_id=None,
    top_k=DEFAULT_TOP_K
):
    """
    Compare a current bug report against:

    1. Historical defects in ChromaDB.
    2. Previous BugScope submissions in SQLite.

    Return component-aware ranked matches and
    a structured classification.
    """

    result = {
        "agent": "Duplicate Detection Agent",
        "status": "Completed",
        "duplicate_status": "Insufficient Evidence",
        "explanation": "",
        "matches": [],
        "thresholds": {
            "duplicate": DUPLICATE_THRESHOLD,
            "related": RELATED_THRESHOLD
        },
        "limitations": [
            "Similarity scores are ranking indicators, "
            "not probabilities.",

            "A high similarity score does not independently "
            "confirm that two bugs are duplicates.",

            "Duplicate classification requires matching "
            "known components and sufficient semantic similarity.",

            "Missing or differently named components may prevent "
            "automatic duplicate confirmation.",

            "Identical previous submissions are grouped, but "
            "separate submissions may still describe the same issue.",

            "Component matching uses normalized text and does not "
            "identify synonyms or hierarchical component relationships."
        ]
    }

    try:

        triage_result = triage_result or {}
        log_analysis_result = log_analysis_result or {}
        bug_report = bug_report or {}

        current_component = get_current_component(
            bug_report,
            triage_result
        )

        query = build_search_query(
            bug_report,
            triage_result,
            log_analysis_result
        )

        if not query:

            result["status"] = "Insufficient Evidence"

            result["explanation"] = (
                "The current bug report does not contain "
                "enough information for semantic comparison."
            )

            return result

        # --------------------------------------
        # 1. Search historical defect database
        # --------------------------------------

        historical_matches = retrieve_related_defects(
            bug_report=bug_report,
            triage=triage_result,
            log_analysis=log_analysis_result,
            top_k=top_k
        )

        for match in historical_matches:

            result["matches"].append({
                "bug_id": match.get("bug_id"),
                "title": match.get("title"),
                "component": match.get("component"),
                "severity": match.get("severity"),
                "priority": match.get("priority"),
                "resolution": match.get("resolution"),
                "source": match.get("source"),
                "source_url": match.get("source_url"),
                "source_type": "historical_defect",
                "similarity": float(
                    match.get("similarity", 0.0)
                ),
                "cosine_distance": (
                    float(match["cosine_distance"])
                    if match.get("cosine_distance") is not None
                    else None
                ),
                "evidence": match.get("document"),
                "duplicate_submission_count": 1
            })

        # --------------------------------------
        # 2. Search previous SQLite submissions
        # --------------------------------------

        previous_matches = search_previous_submissions(
            query=query,
            top_k=top_k,
            exclude_bug_id=exclude_bug_id
        )

        for match in previous_matches:

            result["matches"].append({
                "bug_id": match.get("bug_id"),
                "title": match.get("title"),
                "component": match.get("component"),
                "severity": match.get("severity"),
                "priority": match.get("priority"),
                "resolution": match.get("resolution"),
                "source": match.get("source"),
                "source_url": None,
                "source_type": "previous_submission",
                "similarity": float(
                    match.get("similarity", 0.0)
                ),
                "cosine_distance": None,
                "evidence": match.get("document"),
                "duplicate_submission_count": match.get(
                    "duplicate_submission_count", 1
                )
            })

        # --------------------------------------
        # 3. Rank matches by component, then similarity
        # --------------------------------------

        ranked_matches = rank_matches_by_component(
            result["matches"],
            current_component
        )

        result["matches"] = ranked_matches[:top_k]

        # --------------------------------------
        # 4. Classify using similarity and component
        # --------------------------------------

        (
            result["duplicate_status"],
            result["explanation"]
        ) = classify_duplicate_status(
            result["matches"],
            current_component=current_component
        )

        if not result["matches"]:
            result["status"] = "Insufficient Evidence"

    except Exception as exc:

        result["status"] = "Failed"

        result["duplicate_status"] = "Insufficient Evidence"

        result["explanation"] = (
            "Duplicate detection could not be completed."
        )

        result["error"] = str(exc)

    return result


# --------------------------------------------------
# QUICK TEST
# --------------------------------------------------

if __name__ == "__main__":

    sample_report = {
        "title": "Application crashes during login",
        "description": (
            "Application crashes after submitting "
            "login credentials because the user object "
            "is null."
        ),
        "stack_trace": (
            "java.lang.NullPointerException "
            "at LoginService.authenticate"
        ),
        "error_logs": (
            "NullPointerException: user object is null."
        )
    }

    sample_triage = {
        "severity": "High",
        "priority": "P2",
        "affected_component": "Authentication"
    }

    sample_log_analysis = {
        "exception_type": "NullPointerException",
        "error_message": "User object is null.",
        "failure_point": "LoginService.authenticate",
        "code_path": "LoginService"
    }

    diagnosis = run_duplicate_detection_agent(
        bug_report=sample_report,
        triage_result=sample_triage,
        log_analysis_result=sample_log_analysis
    )

    print("\nDUPLICATE DETECTION AGENT TEST")
    print("=" * 60)

    print("Status:", diagnosis["status"])

    print(
        "Classification:",
        diagnosis["duplicate_status"]
    )

    print("Explanation:", diagnosis["explanation"])

    print("\nRanked Matches:")

    for index, match in enumerate(
        diagnosis["matches"],
        start=1
    ):

        print(f"\nRank: {index}")
        print("Bug ID:", match["bug_id"])
        print("Title:", match["title"])
        print("Component:", match["component"])
        print("Component Match:", match["component_match"])
        print("Source:", match["source"])
        print("Similarity:", match["similarity"])
        print("Resolution:", match["resolution"])
        print(
            "Repeated Submissions:",
            match["duplicate_submission_count"]
        )

    print("\nThresholds:", diagnosis["thresholds"])

    print("\nLimitations:")

    for limitation in diagnosis["limitations"]:
        print("-", limitation)
