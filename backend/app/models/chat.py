from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(255), unique=True, nullable=False)
    workflow_id = Column(Integer, ForeignKey("workflows.id"), nullable=True)
    user_id = Column(String(255), nullable=True)  # For future user authentication
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    extra_metadata = Column("metadata", JSON, nullable=True)  # Additional session metadata

    # Note: avoid defining any attribute or property named `metadata` on mapped classes
    
    # Relationships
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

class ChatMessage(Base):
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    message_type = Column(String(100), nullable=False)  # user, system, assistant
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    extra_metadata = Column("metadata", JSON, nullable=True)  # Additional message metadata like workflow execution details

    # Note: avoid defining any attribute or property named `metadata` on mapped classes
    
    # Relationships
    session = relationship("ChatSession", back_populates="messages")
