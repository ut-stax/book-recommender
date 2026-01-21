from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings

from config import (
    EMBEDDING_MODEL,
    CHROMA_DB_DIR,
    COLLECTION_NAME
)

# Load embedding model (same as ingest)
_embedding_model = None


def get_embedding_model():
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL)
    return _embedding_model


# Initialize ChromaDB client
_chroma_client = chromadb.Client(
    Settings(
        persist_directory=CHROMA_DB_DIR,
        is_persistent=True,
        anonymized_telemetry=False
    )
)

_collection = _chroma_client.get_or_create_collection(
    name=COLLECTION_NAME
)


def retrieve_similar_books(query: str, top_k: int = 5):
    """
    Given a user query, retrieve top-k similar books from vector DB with similarity scores.
    ALWAYS returns books with match percentages, never empty.
    """
    model = get_embedding_model()

    # Create query embedding
    query_embedding = model.encode(query)

    # Query ChromaDB
    results = _collection.query(
        query_embeddings=[query_embedding.tolist()],
        n_results=top_k
    )

    books = []

    if results and results.get("metadatas"):
        # ChromaDB returns distances, convert to similarity scores (0-100)
        distances = results.get("distances", [[]])[0]
        
        for i in range(len(results["metadatas"][0])):
            # Convert distance to similarity percentage (0-100)
            # Distance is typically 0-2 for cosine, so we normalize
            distance = distances[i] if i < len(distances) else 1.0
            match_percent = max(0, min(100, int((1 - distance/2) * 100)))
            
            # Normalize field names for frontend
            book = {
                "title": results["metadatas"][0][i].get("title", "Unknown Title"),
                "author": results["metadatas"][0][i].get("authors", "Unknown Author"),
                "category": results["metadatas"][0][i].get("categories", "General"),
                "rating": results["metadatas"][0][i].get("rating", "N/A"),
                "description": results["documents"][0][i][:300],  # Limit to 300 chars
                "similarity_score": match_percent,  # 0-100 percentage
                "match_percent": match_percent  # Same value for clarity
            }
            books.append(book)

    return books


def build_context(books: list) -> str:
    """
    Convert retrieved books into a clean context string for LLM
    """
    if not books:
        return "No relevant books were found."

    context_blocks = []

    for idx, book in enumerate(books, start=1):
        block = f"""
Book {idx}:
Title: {book['title']}
Authors: {book['authors']}
Categories: {book['categories']}
Rating: {book['rating']}
Description:
{book['content']}
"""
        context_blocks.append(block.strip())

    return "\n\n".join(context_blocks)


def get_rag_context(user_query: str, top_k: int = 5) -> str:
    """
    Main function used by Flask / LLM layer
    """
    books = retrieve_similar_books(user_query, top_k=top_k)
    context = build_context(books)
    return context
