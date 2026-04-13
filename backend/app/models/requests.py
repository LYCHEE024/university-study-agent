"""
Pydantic request models for API validation
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class GenerateLearningMagicRequest(BaseModel):
    """Request model for generating Learning Magic document"""
    upload_id: str = Field(..., description="ID of uploaded PPT file")
    student_level: str = Field(
        default="intermediate",
        pattern="^(beginner|intermediate|advanced)$",
        description="Student proficiency level"
    )
    language: str = Field(
        default="en",
        pattern="^(en|zh)$",
        description="Output language"
    )
    week_number: Optional[int] = Field(default=1, ge=1, le=52, description="Week number")
    subject: Optional[str] = Field(default=None, description="Subject name")

    class Config:
        json_schema_extra = {
            "example": {
                "upload_id": "123e4567-e89b-12d3-a456-426614174000",
                "student_level": "intermediate",
                "language": "en",
                "week_number": 4,
                "subject": "Big Data Applications in Finance"
            }
        }


class ChatRequest(BaseModel):
    """Request model for RAG chat"""
    upload_id: str = Field(..., description="ID of uploaded PPT file")
    question: str = Field(..., min_length=1, max_length=1000, description="Question to ask")
    top_k: int = Field(default=3, ge=1, le=10, description="Number of relevant contexts to retrieve")
    
    class Config:
        json_schema_extra = {
            "example": {
                "upload_id": "123e4567-e89b-12d3-a456-426614174000",
                "question": "What is Google Flu Trend and why did it fail?",
                "top_k": 3
            }
        }


class GenerateMindMapRequest(BaseModel):
    """Request model for generating mind map/knowledge graph"""
    upload_id: str = Field(..., description="ID of uploaded PPT file")
    format: str = Field(
        default="d3",
        pattern="^(d3|cytoscape|vis)$",
        description="Output format for visualization"
    )
    difficulty_filter: Optional[str] = Field(
        default=None,
        pattern="^(beginner|intermediate|advanced)$",
        description="Filter by difficulty level"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "upload_id": "123e4567-e89b-12d3-a456-426614174000",
                "format": "d3",
                "difficulty_filter": "intermediate"
            }
        }


class GenerateComprehensiveRequest(BaseModel):
    """Request model for generating comprehensive learning document"""
    upload_id: str = Field(..., description="ID of uploaded PPT/PDF file")
    student_level: str = Field(
        default="intermediate",
        pattern="^(beginner|intermediate|advanced)$",
        description="Student proficiency level"
    )
    language: str = Field(
        default="en",
        pattern="^(en|zh)$",
        description="Output language"
    )
    week_number: Optional[int] = Field(default=1, ge=1, le=52, description="Week number")
    subject: Optional[str] = Field(default=None, description="Subject name")

    class Config:
        json_schema_extra = {
            "example": {
                "upload_id": "123e4567-e89b-12d3-a456-426614174000",
                "student_level": "intermediate",
                "language": "en",
                "week_number": 4,
                "subject": "EF5050: Derivatives & Risk Management"
            }
        }


class ChatMessageRequest(BaseModel):
    """Request model for sending a chat message"""
    chat_id: str = Field(..., description="Chat session ID")
    upload_id: str = Field(..., description="ID of uploaded file")
    doc_id: str = Field(..., description="Magic learning document ID")
    message: str = Field(..., min_length=1, max_length=2000, description="User's question")
    highlighted_text: Optional[str] = Field(None, max_length=5000, description="Text highlighted by user")
    page_number: Optional[int] = Field(None, ge=1, description="Page number context")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional context")

    class Config:
        json_schema_extra = {
            "example": {
                "chat_id": "chat-123e4567-e89b-12d3-a456-426614174000",
                "upload_id": "ad612f2d-d206-4f62-9d23-4ebcb69dfb34",
                "doc_id": "bilingual-comp-ad612f2d",
                "message": "What does 侵蚀效应 mean in this context?",
                "highlighted_text": "侵蚀效应 (Erosion Effect) 是指新产品的销售可能蚕食公司现有产品的市场份额",
                "page_number": 33,
                "context": {
                    "current_section": "Capital Budgeting",
                    "case_study": "Sour Cactus Tequila"
                }
            }
        }


class ChatSessionCreateRequest(BaseModel):
    """Request model for creating a new chat session"""
    upload_id: str = Field(..., description="ID of uploaded file")
    doc_id: str = Field(..., description="Magic learning document ID")
    student_id: Optional[str] = Field(None, description="Student ID (optional)")

    class Config:
        json_schema_extra = {
            "example": {
                "upload_id": "ad612f2d-d206-4f62-9d23-4ebcb69dfb34",
                "doc_id": "bilingual-comp-ad612f2d",
                "student_id": "student-123"
            }
        }
