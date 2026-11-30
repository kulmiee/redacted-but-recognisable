# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Local vector store: embed passages with a small model and search them with Chroma.

Everything here runs on the laptop. Nothing in this file talks to the cloud.
"""
import chromadb
from sentence_transformers import SentenceTransformer

import config
from src.rag.pdf_reader import load_person_passages


class PassageStore:
    def __init__(self, path=config.CHROMA_DIR, collection="passages"):
        # CPU on purpose: on the Apple GPU the embedder shares memory with the Mode 4 Ollama model. On 2026-11-15
        # that ran out ("Insufficient Memory"), the search returned wrong passages and the run did not stop.
        self.embedder = SentenceTransformer(config.EMBEDDING_MODEL, device="cpu")
        self.client = chromadb.PersistentClient(path=str(path))
        self.collection = self.client.get_or_create_collection(collection, metadata={"hnsw:space": "cosine"})

    def embed(self, texts):
        return self.embedder.encode(texts, normalize_embeddings=True).tolist()

    def add_person(self, person_id):
        """Index all of one person's passages (safe to call twice: upsert replaces)."""
        passages = load_person_passages(person_id)
        self.collection.upsert(
            ids=[p["id"] for p in passages],
            documents=[p["text"] for p in passages],
            embeddings=self.embed([p["text"] for p in passages]),
            metadatas=[{"person_id": p["person_id"], "document": p["document"]} for p in passages],
        )
        return len(passages)

    def search(self, person_id, question, k=config.TOP_K):
        """Top-k passages for this question, searching ONLY this person's documents."""
        result = self.collection.query(query_embeddings=self.embed([question]), n_results=k,
                                       where={"person_id": person_id})
        return [{"id": i, "text": t, "document": m["document"], "distance": round(d, 3)}
                for i, t, m, d in zip(result["ids"][0], result["documents"][0],
                                      result["metadatas"][0], result["distances"][0])]
