import logging
import uuid
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from app.models.chat import ChatSession, ChatMessage
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate

logger = logging.getLogger(__name__)

class ChatService:
    def __init__(self):
        pass
    
    def create_chat_session(self, session_data: ChatSessionCreate, db: Session) -> ChatSession:
        """Create a new chat session"""
        try:
            # Generate unique session ID
            session_id = str(uuid.uuid4())
            
            session = ChatSession(
                session_id=session_id,
                workflow_id=session_data.workflow_id,
                user_id=session_data.user_id,
                extra_metadata=session_data.metadata
            )
            
            db.add(session)
            db.commit()
            db.refresh(session)
            
            logger.info(f"Created chat session: {session_id}")
            return session
            
        except Exception as e:
            logger.error(f"Error creating chat session: {e}")
            raise
    
    def get_chat_session(self, session_id: str, db: Session) -> Optional[ChatSession]:
        """Get a chat session by session ID"""
        try:
            return db.query(ChatSession).filter_by(session_id=session_id).first()
        except Exception as e:
            logger.error(f"Error getting chat session: {e}")
            raise
    
    def get_chat_session_by_id(self, session_db_id: int, db: Session) -> Optional[ChatSession]:
        """Get a chat session by database ID"""
        try:
            return db.query(ChatSession).filter_by(id=session_db_id).first()
        except Exception as e:
            logger.error(f"Error getting chat session by ID: {e}")
            raise
    
    def add_message(self, session_id: str, message_data: ChatMessageCreate, db: Session) -> ChatMessage:
        """Add a message to a chat session"""
        try:
            # Get the session
            session = self.get_chat_session(session_id, db)
            if not session:
                raise ValueError(f"Chat session {session_id} not found")
            
            # Create message
            message = ChatMessage(
                session_id=session.id,
                message_type=message_data.message_type,
                content=message_data.content
            )
            
            db.add(message)
            db.commit()
            db.refresh(message)
            
            # Update session timestamp
            session.updated_at = message.timestamp
            db.commit()
            
            logger.info(f"Added message to session {session_id}: {message.id}")
            return message
            
        except Exception as e:
            logger.error(f"Error adding message to session {session_id}: {e}")
            raise
    
    def get_session_messages(self, session_id: str, db: Session, 
                           limit: Optional[int] = None) -> List[ChatMessage]:
        """Get messages for a chat session"""
        try:
            session = self.get_chat_session(session_id, db)
            if not session:
                raise ValueError(f"Chat session {session_id} not found")
            
            query = db.query(ChatMessage).filter_by(session_id=session.id).order_by(ChatMessage.timestamp)
            
            if limit:
                query = query.limit(limit)
            
            return query.all()
            
        except Exception as e:
            logger.error(f"Error getting messages for session {session_id}: {e}")
            raise
    
    def get_session_messages_by_id(self, session_db_id: int, db: Session, 
                                 limit: Optional[int] = None) -> List[ChatMessage]:
        """Get messages for a chat session by database ID"""
        try:
            query = db.query(ChatMessage).filter_by(session_id=session_db_id).order_by(ChatMessage.timestamp)
            
            if limit:
                query = query.limit(limit)
            
            return query.all()
            
        except Exception as e:
            logger.error(f"Error getting messages for session ID {session_db_id}: {e}")
            raise
    
    def list_chat_sessions(self, db: Session, user_id: Optional[str] = None, 
                          workflow_id: Optional[int] = None, 
                          limit: Optional[int] = None) -> List[ChatSession]:
        """List chat sessions with optional filters"""
        try:
            query = db.query(ChatSession)
            
            if user_id:
                query = query.filter_by(user_id=user_id)
            
            if workflow_id:
                query = query.filter_by(workflow_id=workflow_id)
            
            query = query.order_by(ChatSession.updated_at.desc())
            
            if limit:
                query = query.limit(limit)
            
            return query.all()
            
        except Exception as e:
            logger.error(f"Error listing chat sessions: {e}")
            raise
    
    def delete_chat_session(self, session_id: str, db: Session):
        """Delete a chat session and all its messages"""
        try:
            session = self.get_chat_session(session_id, db)
            if not session:
                raise ValueError(f"Chat session {session_id} not found")
            
            # Delete all messages
            db.query(ChatMessage).filter_by(session_id=session.id).delete()
            
            # Delete session
            db.delete(session)
            db.commit()
            
            logger.info(f"Deleted chat session: {session_id}")
            
        except Exception as e:
            logger.error(f"Error deleting chat session {session_id}: {e}")
            raise
    
    def update_session_metadata(self, session_id: str, metadata: Dict[str, Any], db: Session) -> ChatSession:
        """Update metadata for a chat session"""
        try:
            session = self.get_chat_session(session_id, db)
            if not session:
                raise ValueError(f"Chat session {session_id} not found")
            
            # Update metadata
            if session.extra_metadata:
                session.extra_metadata.update(metadata)
            else:
                session.extra_metadata = metadata
            
            db.commit()
            db.refresh(session)
            
            logger.info(f"Updated metadata for session {session_id}")
            return session
            
        except Exception as e:
            logger.error(f"Error updating metadata for session {session_id}: {e}")
            raise
    
    def get_session_summary(self, session_id: str, db: Session) -> Dict[str, Any]:
        """Get a summary of a chat session"""
        try:
            session = self.get_chat_session(session_id, db)
            if not session:
                raise ValueError(f"Chat session {session_id} not found")
            
            # Get message count
            message_count = db.query(ChatMessage).filter_by(session_id=session.id).count()
            
            # Get first and last message
            first_message = db.query(ChatMessage).filter_by(session_id=session.id).order_by(ChatMessage.timestamp).first()
            last_message = db.query(ChatMessage).filter_by(session_id=session.id).order_by(ChatMessage.timestamp.desc()).first()
            
            return {
                "session_id": session.session_id,
                "workflow_id": session.workflow_id,
                "user_id": session.user_id,
                "created_at": session.created_at,
                "updated_at": session.updated_at,
                "message_count": message_count,
                "first_message_time": first_message.timestamp if first_message else None,
                "last_message_time": last_message.timestamp if last_message else None,
                "metadata": session.extra_metadata
            }
            
        except Exception as e:
            logger.error(f"Error getting session summary for {session_id}: {e}")
            raise
    
    def cleanup_old_sessions(self, db: Session, days_old: int = 30):
        """Clean up old chat sessions"""
        try:
            from datetime import datetime, timedelta
            
            cutoff_date = datetime.utcnow() - timedelta(days=days_old)
            
            # Find old sessions
            old_sessions = db.query(ChatSession).filter(
                ChatSession.updated_at < cutoff_date
            ).all()
            
            deleted_count = 0
            for session in old_sessions:
                try:
                    # Delete messages
                    db.query(ChatMessage).filter_by(session_id=session.id).delete()
                    # Delete session
                    db.delete(session)
                    deleted_count += 1
                except Exception as e:
                    logger.warning(f"Error deleting old session {session.session_id}: {e}")
                    continue
            
            db.commit()
            logger.info(f"Cleaned up {deleted_count} old chat sessions")
            
        except Exception as e:
            logger.error(f"Error cleaning up old sessions: {e}")
            raise
