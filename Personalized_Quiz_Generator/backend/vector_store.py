import json
from pathlib import Path
import chromadb
from chromadb.utils import embedding_functions

# Path definitions
DB_DIR = Path("dataset/chroma_db")
CHUNKS_FILE = Path("dataset/document_chunks.json")
COLLECTION_NAME = "data_science_book"

# Initialize local embedding function (sentence-transformers)
EMBEDDING_FUNC = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

def get_chroma_client():
    """Returns a persistent ChromaDB client."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(DB_DIR))

# Expose global instances so api.py can import them directly
client = get_chroma_client()
embedding_func = EMBEDDING_FUNC


def populate_vector_store(chunks: list):
    """Dynamically stores in-memory chunks into ChromaDB."""
    global client
    try:
        client.delete_collection(name=COLLECTION_NAME)
        print(f"Existing collection '{COLLECTION_NAME}' cleared.")
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME, embedding_function=EMBEDDING_FUNC
    )

    ids = []
    documents = []
    metadatas = []

    for c in chunks:
        ids.append(f"chunk_{c['chunk_id']}")
        documents.append(c["text"])
        metadatas.append(
            {
                "chunk_id": c["chunk_id"],
                "page_start": c["page_start"],
                "page_end": c["page_end"],
                "word_count": c["word_count"],
            }
        )

    print(f"Generating embeddings and indexing {len(chunks)} chunks...")
    batch_size = 50
    for i in range(0, len(ids), batch_size):
        end_idx = min(i + batch_size, len(ids))
        collection.add(
            ids=ids[i:end_idx],
            documents=documents[i:end_idx],
            metadatas=metadatas[i:end_idx],
        )
        print(f"Indexed chunks {i+1} to {end_idx}...")

    print(f"\nVector store successfully updated with {collection.count()} items.")
    return collection


def build_vector_store():
    """Loads document chunks from file, computes embeddings, and stores them in ChromaDB."""
    if not CHUNKS_FILE.exists():
        raise FileNotFoundError(
            f"Chunks file not found at {CHUNKS_FILE}. Run text_splitter.py first."
        )

    print(f"Loading chunks from '{CHUNKS_FILE}'...")
    with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
        chunks = json.load(f)

    return populate_vector_store(chunks)


def search_relevant_chunks(query: str, top_k: int = 3):
    """Retrieves top_k most relevant chunks for a topic query."""
    collection = client.get_collection(
        name=COLLECTION_NAME, embedding_function=EMBEDDING_FUNC
    )

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    retrieved = []
    for idx, (doc, meta, dist) in enumerate(zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ), start=1):
        retrieved.append(
    {
        "chunk_id": meta.get("chunk_id", f"chunk_{idx}"),
        "pages": f"Pages {meta.get('page_start', '?')} to {meta.get('page_end', '?')}",
        "similarity_score": round(1 - dist, 4),
        "text": doc,
    }
)
    return retrieved


if __name__ == "__main__":
    # 1. Build and index
    build_vector_store()

    # 2. Test search with a sample quiz topic
    test_query = "Decision Trees entropy and information gain"
    print(f"\n--- Testing Query: '{test_query}' ---")
    matches = search_relevant_chunks(test_query, top_k=2)

    for i, match in enumerate(matches, start=1):
        print(f"\nMatch #{i}: {match['pages']} (Score: {match['similarity_score']})")
        print(f"Snippet: {match['text'][:250]}...")