
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "chroma_db"

COLLECTION_NAME = "bug_knowledge_base"

# Number of historical defects returned by default.
DEFAULT_TOP_K = 5


# --------------------------------------------------
# INITIALIZE CHROMADB
# --------------------------------------------------

def get_collection():
    """
    Connect to the existing historical defect collection.
    """

    client = chromadb.PersistentClient(
        path=str(DB_PATH)
    )

    embedding_function = DefaultEmbeddingFunction()

    try:
        collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_function
        )

    except Exception as exc:
        raise RuntimeError(
            "Historical defect collection is unavailable. "
            "Run src/build_vector_db.py first."
        ) from exc

    return collection


# --------------------------------------------------
# BUILD SEARCH QUERY
# --------------------------------------------------

def build_search_query(bug_report, triage=None, log_analysis=None):
    """
    Combine report details and M2 agent findings
    into one semantic search query.
    """

    fields = []

    report_fields = [
        "title",
        "description",
        "stack_trace",
        "error_logs",
        "affected_component",
        "component",
    ]

    for field in report_fields:
        value = bug_report.get(field)

        if value:
            fields.append(str(value))

    if triage:
        for field in [
            "severity",
            "priority",
            "affected_component",
            "reasoning",
        ]:
            value = triage.get(field)

            if value:
                fields.append(str(value))

    if log_analysis:
        for field in [
            "exception_type",
            "error_message",
            "failure_point",
            "code_path",
        ]:
            value = log_analysis.get(field)

            if value:
                fields.append(str(value))

    return "\n".join(fields).strip()


# --------------------------------------------------
# SEMANTIC SEARCH
# --------------------------------------------------

def search_historical_defects(
    query,
    top_k=DEFAULT_TOP_K
):
    """
    Search historical defects using ChromaDB
    cosine distance.

    Similarity = 1 - cosine distance.

    Similarity is a ranking score, not a probability.
    """

    if not query or not str(query).strip():
        return []

    if top_k < 1:
        return []

    collection = get_collection()

    if collection.count() == 0:
        return []

    results = collection.query(
        query_texts=[str(query)],
        n_results=min(top_k, collection.count()),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    matches = []

    ids = results.get("ids", [[]])[0]
    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for index, record_id in enumerate(ids):

        metadata = metadatas[index] or {}
        distance = float(distances[index])

        # Chroma cosine distance = 1 - cosine similarity.
        similarity = max(
            0.0,
            min(1.0, 1.0 - distance)
        )

        matches.append({
            "record_id": record_id,
            "bug_id": metadata.get("bug_id"),
            "title": metadata.get("title"),
            "project": metadata.get("project"),
            "component": metadata.get("component"),
            "severity": metadata.get("severity"),
            "priority": metadata.get("priority"),
            "status": metadata.get("status"),
            "resolution": metadata.get("resolution"),
            "source": metadata.get("source"),
            "source_url": metadata.get("source_url"),
            "document": documents[index],
            "cosine_distance": round(distance, 4),
            "similarity": round(similarity, 4),
            "evidence_type": "historical_defect"
        })

    return matches


# --------------------------------------------------
# SEARCH FROM A BUG REPORT
# --------------------------------------------------

def retrieve_related_defects(
    bug_report,
    triage=None,
    log_analysis=None,
    top_k=DEFAULT_TOP_K
):
    """
    Build a query from the current report and
    retrieve related historical defects.
    """

    query = build_search_query(
        bug_report,
        triage,
        log_analysis
    )

    return search_historical_defects(
        query=query,
        top_k=top_k
    )


# --------------------------------------------------
# QUICK MODULE TEST
# --------------------------------------------------

if __name__ == "__main__":

    sample_report = {
        "title": "Application crashes during login",
        "description": (
            "Authentication fails because "
            "the user object is null."
        ),
        "stack_trace": (
            "java.lang.NullPointerException "
            "at LoginService.authenticate"
        ),
        "error_logs": "Login authentication failure."
    }

    matches = retrieve_related_defects(
        sample_report,
        top_k=5
    )

    print("\nSEMANTIC RETRIEVAL TEST")
    print("=" * 60)

    for index, match in enumerate(matches, start=1):

        print(f"\nRank: {index}")
        print("Bug ID:", match["bug_id"])
        print("Title:", match["title"])
        print("Component:", match["component"])
        print("Similarity:", match["similarity"])
        print("Resolution:", match["resolution"])
        print("Source:", match["source"])
        print("URL:", match["source_url"])
