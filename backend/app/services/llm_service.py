import logging
import re
from typing import Optional, Dict, Any, List
from app.core.config import settings

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.model_name = "local-text-analyzer"
        self.device = "cpu"
        self._initialize_analyzer()
    
    def _initialize_analyzer(self):
        """Initialize the local text analyzer"""
        try:
            logger.info("Initializing local text analyzer")
            # This is a rule-based text analyzer that doesn't require model downloads
            self.analyzer = "ready"
            logger.info("Local text analyzer initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize text analyzer: {e}")
            self.analyzer = None
    
    def generate_text(self, prompt: str, max_length: int = 150, 
                     temperature: float = 0.7, top_p: float = 0.9,
                     do_sample: bool = True) -> str:
        """Generate text based on a prompt using local analysis"""
        try:
            if not self.analyzer:
                return "I'm sorry, the text analyzer is not available right now."
            
            # Analyze the prompt and generate a contextual response
            response = self._analyze_and_respond(prompt)
            return response
            
        except Exception as e:
            logger.error(f"Error generating text: {e}")
            return "I'm sorry, I encountered an error while processing your request."
    
    def _analyze_and_respond(self, prompt: str) -> str:
        """Analyze the prompt and generate an appropriate response"""
        try:
            prompt_lower = prompt.lower()
            
            # PDF and document analysis
            if any(word in prompt_lower for word in ["pdf", "document", "file", "content"]):
                return self._analyze_document_query(prompt)
            
            # Greeting responses
            elif any(word in prompt_lower for word in ["hello", "hi", "hey", "good morning", "good afternoon"]):
                return "Hello! I'm here to help you analyze documents and answer questions about their content. How can I assist you today?"
            
            # Question about "what" - likely asking for information
            elif prompt_lower.startswith("what") or "what is" in prompt_lower:
                return self._analyze_what_question(prompt)
            
            # General questions
            else:
                return f"Based on your question '{prompt}', I can help you understand document content. Please upload a document and ask specific questions about it."
                
        except Exception as e:
            logger.error(f"Error analyzing prompt: {e}")
            return "I understand your question, but I need more context to provide a helpful response."
    
    def _analyze_document_query(self, prompt: str) -> str:
        """Analyze queries about documents"""
        prompt_lower = prompt.lower()
        
        if "consists" in prompt_lower or "contains" in prompt_lower:
            return "To analyze what a document consists of, I need to examine its content. Please ensure your document is uploaded and processed, then I can provide detailed information about its structure, topics, and key elements."
        
        elif "about" in prompt_lower:
            return "I can help you understand what your document is about by analyzing its content, identifying key topics, themes, and important information. Please make sure your document is uploaded and indexed."
        
        elif "summary" in prompt_lower:
            return "I can provide a comprehensive summary of your document, including its main topics, key points, and important details. Please ensure your document is properly uploaded and processed."
        
        else:
            return "I can help you analyze your document content. Please upload a document and ask specific questions about what you'd like to know."
    
    def _analyze_what_question(self, prompt: str) -> str:
        """Analyze 'what' questions"""
        prompt_lower = prompt.lower()
        
        if "pdf" in prompt_lower:
            return "A PDF document can contain various types of content including text, images, tables, and formatting. To tell you specifically what your PDF contains, I need to analyze its actual content."
        
        elif "document" in prompt_lower:
            return "Documents can contain text, data, images, and other information. To provide specific details about your document, I need to examine its content."
        
        else:
            return "I can help you understand what something is or contains. Please provide more context or upload a document for analysis."
    
    def generate_response(self, query: str, context: Optional[str] = None,
                         system_prompt: Optional[str] = None) -> str:
        """Generate a response for a query with optional context"""
        try:
            # If we have context, provide more detailed analysis
            if context:
                return self._analyze_with_context(query, context)
            else:
                return self._analyze_and_respond(query)
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return "I'm sorry, I encountered an error while processing your request."
    
    def _analyze_with_context(self, query: str, context: str) -> str:
        """Analyze query with provided context"""
        try:
            query_lower = query.lower()
            context_lower = context.lower()
            
            # Extract key information from context
            analysis_parts = []
            
            # Look for document summary
            if "=== DOCUMENT SUMMARY ===" in context:
                summary_match = re.search(r'=== DOCUMENT SUMMARY ===(.*?)=== END SUMMARY ===', context, re.DOTALL)
                if summary_match:
                    summary = summary_match.group(1).strip()
                    analysis_parts.append(f"Document Summary:\n{summary}")
            
            # Look for titles
            title_match = re.search(r'Title:\s*([^\n]+)', context)
            if title_match:
                title = title_match.group(1).strip()
                analysis_parts.append(f"Document Title: {title}")
            
            # Look for key terms
            terms_match = re.search(r'Key Terms:\s*([^\n]+)', context)
            if terms_match:
                terms = terms_match.group(1).strip()
                analysis_parts.append(f"Key Terms: {terms}")
            
            # Look for headings
            headings_match = re.search(r'Key Headings:\s*([^\n]+)', context)
            if headings_match:
                headings = headings_match.group(1).strip()
                analysis_parts.append(f"Main Headings: {headings}")
            
            # Look for statistics
            stats_match = re.search(r'Document Statistics:\s*([^\n]+)', context)
            if stats_match:
                stats = stats_match.group(1).strip()
                analysis_parts.append(f"Document Statistics: {stats}")
            
            # Generate response based on query
            if "consists" in query_lower or "contains" in query_lower:
                if analysis_parts:
                    return f"Based on the document analysis:\n\n" + "\n\n".join(analysis_parts)
                else:
                    return f"Based on the document content: {context[:300]}..."
            
            elif "about" in query_lower:
                if title_match:
                    return f"This document is about: {title_match.group(1).strip()}\n\nAdditional details: {context[:200]}..."
                else:
                    return f"Based on the document content: {context[:300]}..."
            
            else:
                if analysis_parts:
                    return f"Here's what I found in the document:\n\n" + "\n\n".join(analysis_parts)
                else:
                    return f"Based on the document content: {context[:300]}..."
            
        except Exception as e:
            logger.error(f"Error analyzing with context: {e}")
            return f"Based on the provided context: {context[:200]}..."
    
    def generate_chat_response(self, messages: List[Dict[str, str]], 
                             max_length: int = 200) -> str:
        """Generate a response for a chat conversation"""
        try:
            if not messages:
                return "Hello! How can I help you today?"
            
            # Get the last message
            last_message = messages[-1]
            query = last_message.get('content', '')
            
            return self._analyze_and_respond(query)
            
        except Exception as e:
            logger.error(f"Error generating chat response: {e}")
            return "I'm sorry, I encountered an error while processing your request."
    
    def web_search(self, query: str, num_results: int = 3) -> List[Dict[str, str]]:
        """Perform local analysis instead of web search"""
        try:
            logger.info(f"Local analysis requested for query: {query}")
            
            return [
                {
                    "title": f"Local Analysis for: {query}",
                    "snippet": f"This is a local analysis result for the query: {query}. The system is processing this locally without external API calls.",
                    "url": "local://analysis"
                }
            ]
            
        except Exception as e:
            logger.error(f"Error performing local analysis: {e}")
            return []
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        try:
            return {
                "model_name": self.model_name,
                "model_type": "local-text-analyzer",
                "device": self.device,
                "status": "ready" if self.analyzer else "not_ready",
                "description": "Rule-based text analyzer for document content analysis"
            }
        except Exception as e:
            logger.error(f"Error getting model info: {e}")
            return {}
    
    def health_check(self) -> bool:
        """Check if the analyzer is ready"""
        try:
            return self.analyzer is not None
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False