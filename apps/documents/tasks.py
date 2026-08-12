import logging
from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_document(self, document_id: str):
    from .models import Document, DocumentChunk
    from .processors import DocumentProcessor
    from apps.embeddings.service import EmbeddingService

    try:
        doc = Document.objects.get(id=document_id)
        doc.status = Document.Status.PROCESSING
        doc.save(update_fields=["status"])

        processor = DocumentProcessor()
        result = processor.extract_text(doc.file.path, doc.file_type)
        chunks = processor.chunk_text(result["pages"])

        # Save chunks
        chunk_objects = []
        for chunk in chunks:
            chunk_objects.append(DocumentChunk(
                document=doc,
                chunk_index=chunk["index"],
                content=chunk["content"],
                page_number=chunk["page_number"],
            ))
        DocumentChunk.objects.bulk_create(chunk_objects)

        # Generate and store embeddings
        embedding_service = EmbeddingService()
        embedding_service.index_document_chunks(doc, chunk_objects)

        doc.status = Document.Status.COMPLETED
        doc.page_count = result["page_count"]
        doc.chunk_count = len(chunks)
        doc.processed_at = timezone.now()
        doc.save(update_fields=["status", "page_count", "chunk_count", "processed_at"])

        logger.info(f"Document processed: {doc.title} ({len(chunks)} chunks)")

    except Exception as exc:
        logger.exception(f"Document processing failed: {document_id}")
        try:
            doc = Document.objects.get(id=document_id)
            doc.status = Document.Status.FAILED
            doc.error_message = str(exc)
            doc.save(update_fields=["status", "error_message"])
        except Exception:
            pass
        if hasattr(self, 'retry'):
            raise self.retry(exc=exc, countdown=60)
