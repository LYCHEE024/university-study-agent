"""
Pydantic response models for API
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class UploadResponse(BaseModel):
    """Response model for file upload"""
    upload_id: str = Field(..., description="Unique upload ID")
    filename: str = Field(..., description="Original filename")
    status: str = Field(..., description="Processing status")
    message: str = Field(..., description="Status message")
    
    class Config:
        json_schema_extra = {
            "example": {
                "upload_id": "123e4567-e89b-12d3-a456-426614174000",
                "filename": "Big_Data_2.pptx",
                "status": "completed",
                "message": "File uploaded and processed successfully"
            }
        }


class ProcessingStatusResponse(BaseModel):
    """Response model for processing status"""
    upload_id: str
    status: str
    progress: Optional[str] = None
    total_slides: Optional[int] = None
    total_images: Optional[int] = None
    total_text_length: Optional[int] = None
    language: Optional[str] = None
    error: Optional[str] = None


class LearningMagicResponse(BaseModel):
    """Response model for Learning Magic document"""
    doc_id: str
    upload_id: str
    status: str
    subject: str
    week_number: int
    student_level: str
    language: str
    phases: Optional[Dict[str, Any]] = None
    total_knowledge_points: Optional[int] = None
    generation_time: Optional[int] = None


class ChatResponse(BaseModel):
    """Response model for chat/Q&A"""
    question: str
    answer: str
    sources: List[str]
    confidence: Optional[float] = None

    class Config:
        json_schema_extra = {
            "example": {
                "question": "What is Google Flu Trend?",
                "answer": "Google Flu Trend was a service that predicted flu outbreaks using search query data...",
                "sources": ["Slide 3: Google Flu Trend", "Slide 6: Why GFT Failed"],
                "confidence": 0.95
            }
        }


class MindMapResponse(BaseModel):
    """Response model for mind map/knowledge graph"""
    graph_id: str
    upload_id: str
    total_nodes: int
    total_edges: int
    format: str
    graph_data: Optional[Dict[str, Any]] = None


class ComprehensiveLearningResponse(BaseModel):
    """Response model for comprehensive learning document"""
    doc_id: str
    upload_id: str
    status: str
    subject: str
    week_number: int
    student_level: str
    language: str
    content: Optional[str] = None  # Markdown content
    document: Optional[Dict[str, Any]] = None
    coverage_report: Optional[Dict[str, Any]] = None
    total_pages: Optional[int] = None
    coverage_percentage: Optional[float] = None
    generation_time: Optional[int] = None
    error_message: Optional[str] = None

    # Progress tracking fields
    progress_percentage: Optional[int] = 0
    current_step: Optional[str] = None
    pages_processed: Optional[int] = 0
    estimated_time_remaining: Optional[int] = None
    started_at: Optional[datetime] = None

    class Config:
        json_schema_extra = {
            "example": {
                "doc_id": "comp-123e4567-e89b-12d3-a456-426614174000",
                "status": "completed",
                "subject": "EF5050: Derivatives & Risk Management",
                "week_number": 4,
                "student_level": "intermediate",
                "language": "en",
                "total_pages": 78,
                "coverage_percentage": 100.0,
                "generation_time": 180
            }
        }


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str
    detail: Optional[str] = None
    status_code: int


class ChatMessageResponse(BaseModel):
    """Response model for chat message"""
    chat_id: str = Field(..., description="Chat session ID")
    message_id: str = Field(..., description="Unique message ID")
    response: str = Field(..., description="Chatbot's response")
    teaching_style: str = Field(..., description="Teaching style used")
    confusion_level: str = Field(..., description="Detected confusion level")
    sources: Dict[str, Any] = Field(..., description="Source information")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Response confidence")
    follow_up_suggestions: List[str] = Field(default_factory=list, description="Suggested follow-up questions")
    timestamp: datetime = Field(..., description="Response timestamp")
    page_balance: Optional[int] = Field(None, description="User's remaining page balance after this message")

    class Config:
        json_schema_extra = {
            "example": {
                "chat_id": "chat-123e4567-e89b-12d3-a456-426614174000",
                "message_id": "msg-456e7890-f12a-34b5-c678-901234567890",
                "response": "Great question! Erosion effect (侵蚀效应) refers to...",
                "teaching_style": "direct",
                "confusion_level": "high",
                "sources": {
                    "highlighted_page": 33,
                    "related_pages": [25, 32, 34],
                    "rag_sources": [
                        {"page": 25, "relevance": 0.89, "snippet": "..."}
                    ]
                },
                "confidence": 0.92,
                "follow_up_suggestions": [
                    "Would you like to see a numerical example?",
                    "Should we compare this to cannibalization?"
                ],
                "timestamp": "2026-01-20T10:30:00Z"
            }
        }


class ChatHistoryResponse(BaseModel):
    """Response model for chat history"""
    chat_id: str = Field(..., description="Chat session ID")
    total_messages: int = Field(..., description="Total number of messages")
    messages: List[Dict[str, Any]] = Field(..., description="List of messages")

    class Config:
        json_schema_extra = {
            "example": {
                "chat_id": "chat-123e4567-e89b-12d3-a456-426614174000",
                "total_messages": 12,
                "messages": [
                    {
                        "question": "What is NPV?",
                        "answer": "NPV stands for Net Present Value...",
                        "teaching_style": "direct",
                        "confusion_level": "high",
                        "timestamp": "2026-01-20T10:05:00Z"
                    }
                ]
            }
        }


class ChatSessionResponse(BaseModel):
    """Response model for chat session"""
    chat_id: str = Field(..., description="Chat session ID")
    upload_id: str = Field(..., description="Upload ID")
    doc_id: str = Field(..., description="Document ID")
    created_at: datetime = Field(..., description="Session creation time")
    last_message_at: datetime = Field(..., description="Last message time")
    total_messages: int = Field(..., description="Total messages in session")
    current_teaching_style: str = Field(..., description="Current teaching style")
    student_progress: Dict[str, Any] = Field(default_factory=dict, description="Student progress metrics")

    class Config:
        json_schema_extra = {
            "example": {
                "chat_id": "chat-123e4567-e89b-12d3-a456-426614174000",
                "upload_id": "ad612f2d-d206-4f62-9d23-4ebcb69dfb34",
                "doc_id": "bilingual-comp-ad612f2d",
                "created_at": "2026-01-20T10:00:00Z",
                "last_message_at": "2026-01-20T10:30:00Z",
                "total_messages": 12,
                "current_teaching_style": "socratic",
                "student_progress": {
                    "confusion_trend": "improving",
                    "topics_covered": ["NPV", "IRR", "Erosion Effect"],
                    "mastery_level": "intermediate"
                }
            }
        }

