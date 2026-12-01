
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

from knowledge_base import load_defects


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "chroma_db"

COLLECTION_NAME = "bug_knowledge_base"


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def safe_text(value):
    if value is None:
        return ""

    if isinstance(value, (dict, list)):
        return str(value)

    return str(value).strip()


def build_document(record):
    fields = [
        ("Title", record.get("title")),
        ("Description", record.get("description")),
        ("Content", record.get("content")),
        ("Comments", record.get("comments")),
        ("Component", record.get("component")),
        ("Project", record.get("project")),
        ("Resolution", record.get("resolution")),
    ]

    sections = []

    for label, value in fields:
        text = safe_text(value)

        if text:
            sections.append(f"{label}: {text}")

    return "\n".join(sections)


def build_metadata(record, index):
    fields = [
        "bug_id",
        "title",
        "project",
        "component",
        "severity",
        "priority",
        "status",
        "resolution",
        "source",
        "source_url",
        "issue_type",
        "chunk_type",
        "created_at",
        "updated_at",
    ]

    metadata = {}

    for field in fields:
        value = safe_text(record.get(field))

        if value:
            metadata[field] = value

    if "bug_id" not in metadata:
        metadata["bug_id"] = f"unknown-{index}"

    return metadata


# --------------------------------------------------
# LOAD HISTORICAL DEFECTS
# --------------------------------------------------

print("Loading historical bug records...")

records = load_defects()

print("Total records:", len(records))

if not records:
    raise ValueError("No historical bug records found.")


# --------------------------------------------------
# PREPARE DOCUMENTS AND METADATA
# --------------------------------------------------

documents = []
metadatas = []
ids = []

for index, record in enumerate(records):

    document = build_document(record)

    if not document.strip():
        print(f"Skipping empty record at index {index}")
        continue

    metadata = build_metadata(record, index)

    record_id = (
        safe_text(record.get("chunk_id"))
        or safe_text(record.get("bug_id"))
        or f"bug-{index}"
    )

    documents.append(document)
    metadatas.append(metadata)
    ids.append(f"{record_id}-{index}")


if not documents:
    raise ValueError("No valid documents available.")


print("Valid documents:", len(documents))


# --------------------------------------------------
# INITIALIZE ONNX EMBEDDING FUNCTION
# --------------------------------------------------

print("\nLoading ChromaDB ONNX embedding function...")

embedding_function = DefaultEmbeddingFunction()

print("ONNX embedding function ready.")


# --------------------------------------------------
# INITIALIZE CHROMADB
# --------------------------------------------------

client = chromadb.PersistentClient(
    path=str(DB_PATH)
)


# --------------------------------------------------
# REBUILD COLLECTION
# --------------------------------------------------

print("\nRebuilding historical defect collection...")

try:
    client.delete_collection(COLLECTION_NAME)
    print("Previous collection deleted.")
except Exception:
    print("No previous collection found.")


collection = client.create_collection(
    name=COLLECTION_NAME,
    embedding_function=embedding_function,
    metadata={
        "description": "Historical software bug knowledge base",
        "hnsw:space": "cosine"
    }
)


# --------------------------------------------------
# ADD DOCUMENTS
# --------------------------------------------------

print("\nAdding records to ChromaDB...")

collection.add(
    ids=ids,
    documents=documents,
    metadatas=metadatas
)


# --------------------------------------------------
# VERIFY DATABASE
# --------------------------------------------------

print("\nVECTOR DATABASE CREATED SUCCESSFULLY!")

print("Collection:", collection.name)
print("Total indexed records:", collection.count())
print("Distance metric:", collection.metadata.get("hnsw:space"))
print("Embedding model: all-MiniLM-L6-v2 (ONNX)")
print("Database location:", DB_PATH)
