import os
import logging
import fitz  # PyMuPDF
from typing import List, Dict, Any, Optional
from pathlib import Path
import hashlib
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentChunk
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.core.config import settings

logger = logging.getLogger(__name__)

class DocumentService:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store_service = VectorStoreService()
    
    def process_uploaded_file(self, file_path: str, original_filename: str, 
                            file_size: int, db: Session) -> Document:
        """Process an uploaded file and store it in the database"""
        try:
            # Create document record
            document = Document(
                filename=os.path.basename(file_path),
                original_filename=original_filename,
                file_path=file_path,
                file_size=file_size,
                file_type=self._get_file_type(original_filename),
                processing_status="processing"
            )
            
            db.add(document)
            db.commit()
            db.refresh(document)
            
            # Process the document content
            self._process_document_content(document, db)
            
            # Update status to completed
            document.processing_status = "completed"
            db.commit()
            
            logger.info(f"Document processed successfully: {document.id}")
            return document
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            if document:
                document.processing_status = "failed"
                db.commit()
            raise
    
    def _get_file_type(self, filename: str) -> str:
        """Get the file type from filename extension"""
        return Path(filename).suffix.lower()
    
    def _process_document_content(self, document: Document, db: Session):
        """Extract text and create chunks from document"""
        try:
            if document.file_type == '.pdf':
                text_chunks = self._extract_pdf_text(document.file_path)
            else:
                # For now, only support PDFs
                raise ValueError(f"Unsupported file type: {document.file_type}")
            
            # Create document chunks
            chunk_embeddings = []
            chunk_texts = []
            chunk_metadatas = []
            
            for i, chunk_text in enumerate(text_chunks):
                # Create chunk record
                chunk = DocumentChunk(
                    document_id=document.id,
                    chunk_index=i,
                    content=chunk_text,
                    chunk_size=len(chunk_text),
                    start_position=0,  # Simplified for now
                    end_position=len(chunk_text)
                )
                
                db.add(chunk)
                db.commit()
                db.refresh(chunk)
                
                # Prepare for embedding generation
                chunk_texts.append(chunk_text)
                chunk_metadatas.append({
                    "document_id": document.id,
                    "chunk_id": chunk.id,
                    "chunk_index": i,
                    "source": "upload"
                })
            
            # Generate embeddings for all chunks
            if chunk_texts:
                embeddings = self.embedding_service.generate_embeddings(chunk_texts)
                
                # Store embeddings in vector store
                collection_name = f"documents_{document.id}"
                self.vector_store_service.create_collection(collection_name)
                
                embedding_ids = self.vector_store_service.add_embeddings(
                    collection_name=collection_name,
                    embeddings=embeddings,
                    documents=chunk_texts,
                    metadatas=chunk_metadatas
                )
                
                # Update chunk records with embedding IDs
                for i, chunk in enumerate(db.query(DocumentChunk).filter_by(document_id=document.id).all()):
                    if i < len(embedding_ids):
                        chunk.embedding_id = embedding_ids[i]
                
                db.commit()
                
                logger.info(f"Created {len(chunk_texts)} chunks with embeddings for document {document.id}")
            
        except Exception as e:
            logger.error(f"Error processing document content: {e}")
            raise
    
    def _extract_pdf_text(self, file_path: str, chunk_size: int = 1000) -> List[str]:
        """Extract text from PDF and split into chunks with enhanced content analysis"""
        try:
            doc = fitz.open(file_path)
            full_text = ""
            page_texts = []
            
            # Extract text from all pages with metadata
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                page_text = page.get_text()
                page_texts.append(f"--- Page {page_num + 1} ---\n{page_text}")
                full_text += page_text + "\n"
            
            doc.close()
            
            # Add document metadata to the beginning
            metadata_text = f"Document: {os.path.basename(file_path)}\n"
            metadata_text += f"Total pages: {len(page_texts)}\n"
            metadata_text += f"Total characters: {len(full_text)}\n"
            metadata_text += "--- Content ---\n"
            
            full_text = metadata_text + full_text
            
            # Split text into chunks
            chunks = self._split_text_into_chunks(full_text, chunk_size)
            
            # Add summary chunk at the beginning
            summary_chunk = self._create_document_summary(full_text, page_texts)
            if summary_chunk:
                chunks.insert(0, summary_chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"Error extracting PDF text: {e}")
            raise
    
    def _split_text_into_chunks(self, text: str, chunk_size: int) -> List[str]:
        """Split text into chunks of specified size"""
        chunks = []
        words = text.split()
        current_chunk = []
        current_size = 0
        
        for word in words:
            word_size = len(word) + 1  # +1 for space
            
            if current_size + word_size > chunk_size and current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = [word]
                current_size = word_size
            else:
                current_chunk.append(word)
                current_size += word_size
        
        # Add the last chunk
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks
    
    def _create_document_summary(self, full_text: str, page_texts: List[str]) -> str:
        """Create a summary chunk with key information about the document"""
        try:
            import re
            
            summary_parts = []
            
            # Extract potential title (first line with significant text)
            lines = full_text.split('\n')
            for line in lines[:10]:  # Check first 10 lines
                line = line.strip()
                if len(line) > 10 and not line.startswith('---') and not line.startswith('Document:'):
                    summary_parts.append(f"Title: {line}")
                    break
            
            # Extract key statistics
            word_count = len(full_text.split())
            char_count = len(full_text)
            page_count = len(page_texts)
            
            summary_parts.append(f"Document Statistics: {word_count} words, {char_count} characters, {page_count} pages")
            
            # Extract potential headings (lines that are short and in caps or title case)
            headings = []
            for line in lines:
                line = line.strip()
                if (len(line) < 100 and 
                    len(line) > 5 and 
                    (line.isupper() or line.istitle()) and
                    not line.startswith('---') and
                    not line.startswith('Document:')):
                    headings.append(line)
                    if len(headings) >= 5:  # Limit to 5 headings
                        break
            
            if headings:
                summary_parts.append(f"Key Headings: {'; '.join(headings[:5])}")
            
            # Extract numbers and dates
            numbers = re.findall(r'\b\d+(?:\.\d+)?\b', full_text)
            if numbers:
                summary_parts.append(f"Contains numerical data: {len(numbers)} numbers found")
            
            # Extract potential key terms (capitalized words)
            words = re.findall(r'\b[A-Z][a-z]+\b', full_text)
            if words:
                # Count frequency and get most common
                from collections import Counter
                word_counts = Counter(words)
                common_words = [word for word, count in word_counts.most_common(10) if count > 1]
                if common_words:
                    summary_parts.append(f"Key Terms: {', '.join(common_words[:10])}")
            
            # Extract potential email addresses and URLs
            emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', full_text)
            urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', full_text)
            
            if emails:
                summary_parts.append(f"Contact Information: {len(emails)} email addresses found")
            if urls:
                summary_parts.append(f"Web Resources: {len(urls)} URLs found")
            
            # Create the summary
            summary = "=== DOCUMENT SUMMARY ===\n" + "\n".join(summary_parts) + "\n=== END SUMMARY ===\n"
            
            return summary
            
        except Exception as e:
            logger.error(f"Error creating document summary: {e}")
            return None
    
    def search_documents(self, query: str, document_ids: Optional[List[int]] = None, 
                        top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant document chunks based on query"""
        try:
            # Generate embedding for the query
            query_embedding = self.embedding_service.generate_single_embedding(query)
            
            results = []
            
            if document_ids:
                # Search in specific document collections
                for doc_id in document_ids:
                    collection_name = f"documents_{doc_id}"
                    try:
                        doc_results = self.vector_store_service.search(
                            collection_name=collection_name,
                            query_embedding=query_embedding,
                            n_results=top_k
                        )
                        results.extend(doc_results)
                    except Exception as e:
                        logger.warning(f"Error searching document {doc_id}: {e}")
                        continue
            else:
                # Search in all document collections
                collections = self.vector_store_service.list_collections()
                for collection_name in collections:
                    if collection_name.startswith("documents_"):
                        try:
                            doc_results = self.vector_store_service.search(
                                collection_name=collection_name,
                                query_embedding=query_embedding,
                                n_results=top_k
                            )
                            results.extend(doc_results)
                        except Exception as e:
                            logger.warning(f"Error searching collection {collection_name}: {e}")
                            continue
            
            # Sort results by distance (lower is better)
            results.sort(key=lambda x: x.get('distance', float('inf')))
            
            # Return top-k results
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"Error searching documents: {e}")
            raise
    
    def get_document_chunks(self, document_id: int, db: Session) -> List[DocumentChunk]:
        """Get all chunks for a specific document"""
        try:
            chunks = db.query(DocumentChunk).filter_by(document_id=document_id).order_by(DocumentChunk.chunk_index).all()
            return chunks
        except Exception as e:
            logger.error(f"Error getting document chunks: {e}")
            raise
    
    def delete_document(self, document_id: int, db: Session):
        """Delete a document and all its chunks"""
        try:
            # Get document
            document = db.query(Document).filter_by(id=document_id).first()
            if not document:
                raise ValueError(f"Document {document_id} not found")
            
            # Delete from vector store
            collection_name = f"documents_{document_id}"
            try:
                self.vector_store_service.delete_collection(collection_name)
            except Exception as e:
                logger.warning(f"Error deleting vector store collection: {e}")
            
            # Delete chunks and document from database
            db.query(DocumentChunk).filter_by(document_id=document_id).delete()
            db.delete(document)
            db.commit()
            
            # Delete file from filesystem
            try:
                if os.path.exists(document.file_path):
                    os.remove(document.file_path)
            except Exception as e:
                logger.warning(f"Error deleting file from filesystem: {e}")
            
            logger.info(f"Document {document_id} deleted successfully")
            
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            raise
    
    def get_document_info(self, document_id: int, db: Session) -> Dict[str, Any]:
        """Get information about a document"""
        try:
            document = db.query(Document).filter_by(id=document_id).first()
            if not document:
                raise ValueError(f"Document {document_id} not found")
            
            chunks = self.get_document_chunks(document_id, db)
            
            return {
                "id": document.id,
                "filename": document.filename,
                "original_filename": document.original_filename,
                "file_size": document.file_size,
                "file_type": document.file_type,
                "upload_date": document.upload_date,
                "processing_status": document.processing_status,
                "chunk_count": len(chunks),
                "total_text_length": sum(len(chunk.content) for chunk in chunks)
            }
            
        except Exception as e:
            logger.error(f"Error getting document info: {e}")
            raise
