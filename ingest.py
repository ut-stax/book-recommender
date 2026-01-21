import pandas as pd
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
import os


from config import (
    EMBEDDING_MODEL,
    CHROMA_DB_DIR,
    COLLECTION_NAME
)

BATCH_SIZE = 500
DATASET_PATH = "data/books_clean.csv"

# 1️⃣ Validate and load dataset from local path
print(f"Loading dataset from {DATASET_PATH}...")

if not os.path.exists(DATASET_PATH):
    raise FileNotFoundError(f"Dataset file not found at {DATASET_PATH}")

df = pd.read_csv(DATASET_PATH)

if df.empty:
    raise ValueError("Dataset is empty. Check books_clean.csv")

# Safety cleaning
df = df.dropna(subset=["description"])

print(f"Total books after cleaning: {len(df)}")

# 3️⃣ Load embedding model
print("Loading embedding model...")
model = SentenceTransformer(EMBEDDING_MODEL)

# 4️⃣ Setup ChromaDB
print("Setting up ChromaDB...")
client = chromadb.Client(
    Settings(
        persist_directory=CHROMA_DB_DIR,
        anonymized_telemetry=False
    )
)

collection = client.get_or_create_collection(
    name=COLLECTION_NAME
)

# 5️⃣ Prepare documents
documents = []
metadatas = []
ids = []

print("Preparing documents for embedding...")

for idx, row in df.iterrows():
    text = f"""
    Title: {row.get('title', '')}
    Authors: {row.get('authors', '')}
    Categories: {row.get('categories', '')}
    Description: {row.get('description', '')}
    """

    documents.append(text.strip())

    metadatas.append({
        "title": row.get("title", ""),
        "authors": row.get("authors", ""),
        "categories": row.get("categories", ""),
        "rating": row.get("average_rating", "")
    })

    ids.append(str(idx))

# 6️⃣ Generate embeddings & store
print("Generating embeddings and saving to ChromaDB...")
embeddings = model.encode(documents, show_progress_bar=True)

print("Storing embeddings in ChromaDB (batched)...")

for i in range(0, len(documents), BATCH_SIZE):
    collection.add(
        documents=documents[i:i + BATCH_SIZE],
        embeddings=embeddings[i:i + BATCH_SIZE].tolist(),
        metadatas=metadatas[i:i + BATCH_SIZE],
        ids=ids[i:i + BATCH_SIZE]
    )

# Persist the database to disk
print("Persisting database to disk...")
client.persist()

print("✅ Ingestion complete. Vector database is ready.")
