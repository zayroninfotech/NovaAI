import logging
from typing import List, Dict, Any
from django.conf import settings

logger = logging.getLogger(__name__)

_embedding_function = None
_chroma_client = None
_collection = None


def get_embedding_function():
    global _embedding_function
    if _embedding_function is None:
        # Use Ollama embeddings (nomic-embed-text) — no GPU/HuggingFace needed
        from langchain_ollama import OllamaEmbeddings
        _embedding_function = OllamaEmbeddings(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.EMBEDDING_MODEL,  # nomic-embed-text
        )
    return _embedding_function


def get_chroma_collection():
    global _chroma_client, _collection
    if _collection is None:
        import chromadb
        _chroma_client = chromadb.PersistentClient(path=str(settings.CHROMA_PERSIST_DIR))
        _collection = _chroma_client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


class EmbeddingService:
    def index_document_chunks(self, document, chunks) -> None:
        collection = get_chroma_collection()
        ef = get_embedding_function()

        texts = [c.content for c in chunks]
        ids = [str(c.id) for c in chunks]
        metadatas = [
            {
                "document_id": str(document.id),
                "document_title": document.title,
                "page_number": c.page_number,
                "chunk_index": c.chunk_index,
                "file_type": document.file_type,
                "uploaded_by": str(document.uploaded_by.id),
            }
            for c in chunks
        ]

        batch_size = 100
        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i + batch_size]
            batch_ids = ids[i:i + batch_size]
            batch_meta = metadatas[i:i + batch_size]
            embeddings = ef.embed_documents(batch_texts)
            collection.add(
                ids=batch_ids,
                embeddings=embeddings,
                documents=batch_texts,
                metadatas=batch_meta,
            )

        # Store embedding IDs back on chunks
        from apps.documents.models import DocumentChunk
        for chunk in chunks:
            chunk.embedding_id = str(chunk.id)
        DocumentChunk.objects.bulk_update(chunks, ["embedding_id"])
        logger.info(f"Indexed {len(chunks)} chunks for document: {document.title}")

    def search(self, query: str, n_results: int = 5,
               filter_metadata: Dict = None) -> List[Dict[str, Any]]:
        collection = get_chroma_collection()
        ef = get_embedding_function()
        query_embedding = ef.embed_query(query)

        where = filter_metadata if filter_metadata else None
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        return [
            {
                "content": doc,
                "metadata": meta,
                "score": 1 - dist,
            }
            for doc, meta, dist in zip(documents, metadatas, distances)
        ]

    def delete_document_chunks(self, document_id: str) -> None:
        collection = get_chroma_collection()
        collection.delete(where={"document_id": document_id})
        logger.info(f"Deleted embeddings for document: {document_id}")
