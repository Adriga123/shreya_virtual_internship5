
from datetime import datetime, timezone

from src.semantic_retrieval import get_collection


# --------------------------------------------------
# VALIDATION
# --------------------------------------------------

REQUIRED_FIELDS = [
    "bug_id",
    "title",
    "description",
    "component",
    "error_info",
    "root_cause",
    "resolution_details",
]


def validate_resolved_bug(bug):
    """
    Validate a resolved bug before adding it
    to the historical knowledge base.
    """

    if not isinstance(bug, dict):
        return False, "Bug details must be provided as a dictionary."

    missing_fields = []

    for field in REQUIRED_FIELDS:
        value = bug.get(field)

        if value is None or not str(value).strip():
            missing_fields.append(field)

    if missing_fields:
        return (
            False,
            "Missing required fields: " + ", ".join(missing_fields)
        )

    confirmed_fix = bug.get("confirmed_fix")

    if confirmed_fix is not True:
        return (
            False,
            "The fix must be explicitly confirmed before indexing."
        )

    return True, "Validation successful."


# --------------------------------------------------
# BUILD DOCUMENT
# --------------------------------------------------

def build_resolved_bug_document(bug):
    """
    Convert the resolved bug details into
    searchable document text.
    """

    fields = [
        ("Bug ID", bug.get("bug_id")),
        ("Title", bug.get("title")),
        ("Description", bug.get("description")),
        ("Component", bug.get("component")),
        ("Error Information", bug.get("error_info")),
        ("Root Cause", bug.get("root_cause")),
        ("Resolution Details", bug.get("resolution_details")),
    ]

    sections = []

    for label, value in fields:
        if value is not None and str(value).strip():
            sections.append(f"{label}: {str(value).strip()}")

    return "\n".join(sections)


# --------------------------------------------------
# BUILD METADATA
# --------------------------------------------------

def build_resolved_bug_metadata(bug):
    """
    Prepare metadata for ChromaDB.
    ChromaDB metadata values must be supported
    scalar types.
    """

    metadata = {
        "bug_id": str(bug["bug_id"]).strip(),
        "title": str(bug["title"]).strip(),
        "component": str(bug["component"]).strip(),
        "root_cause": str(bug["root_cause"]).strip(),
        "resolution": "FIXED",
        "resolution_details": str(
            bug["resolution_details"]
        ).strip(),
        "status": "RESOLVED",
        "source": "user_verified_resolution",
        "confirmed_fix": "true",
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    for field in ["severity", "priority", "project"]:
        value = bug.get(field)

        if value is not None and str(value).strip():
            metadata[field] = str(value).strip()

    return metadata


# --------------------------------------------------
# DUPLICATE CHECK
# --------------------------------------------------

def check_existing_bug(bug_id):
    """
    Check whether this bug ID already exists
    in the historical knowledge base.
    """

    collection = get_collection()

    existing = collection.get(
        where={"bug_id": str(bug_id).strip()},
        include=["metadatas"]
    )

    return len(existing.get("ids") or []) > 0


# --------------------------------------------------
# ADD CONFIRMED RESOLVED BUG
# --------------------------------------------------

def add_confirmed_resolved_bug(bug):
    """
    Validate and add a confirmed resolved bug
    to the existing ChromaDB collection.

    Existing records are never deleted or overwritten.
    """

    # 1. Validate required details.
    valid, message = validate_resolved_bug(bug)

    if not valid:
        return {
            "success": False,
            "message": message,
        }

    bug_id = str(bug["bug_id"]).strip()

    # 2. Connect to existing collection.
    collection = get_collection()

    # 3. Prevent duplicate bug IDs.
    if check_existing_bug(bug_id):
        return {
            "success": False,
            "message": (
                f"Bug ID '{bug_id}' already exists "
                "in the knowledge base."
            ),
        }

    # 4. Prepare document and metadata.
    document = build_resolved_bug_document(bug)
    metadata = build_resolved_bug_metadata(bug)

    record_id = f"resolved-{bug_id}"

    # 5. Prevent ChromaDB record ID collisions.
    existing_record = collection.get(
        ids=[record_id],
        include=["metadatas"]
    )

    if existing_record.get("ids"):
        return {
            "success": False,
            "message": (
                f"Record ID '{record_id}' already exists. "
                "No changes were made."
            ),
        }

    # 6. Add the new record.
    # ChromaDB uses the collection's existing
    # DefaultEmbeddingFunction automatically.
    collection.add(
        ids=[record_id],
        documents=[document],
        metadatas=[metadata]
    )

    # 7. Verify insertion.
    verification = collection.get(
        ids=[record_id],
        include=["documents", "metadatas"]
    )

    if not verification.get("ids"):
        return {
            "success": False,
            "message": (
                "Insertion could not be verified."
            ),
        }

    return {
        "success": True,
        "message": (
            f"Bug '{bug_id}' successfully added "
            "to the historical knowledge base."
        ),
        "record_id": record_id,
        "total_records": collection.count(),
    }
