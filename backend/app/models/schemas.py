"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime


# Student Schemas
class StudentCreate(BaseModel):
    name: str
    email: EmailStr
    language_preference: str = "en"


class StudentResponse(BaseModel):
    id: str
    name: str
    email: str
    language_preference: str
    created_at: datetime

    class Config:
        from_attributes = True


# Subject Schemas
class SubjectCreate(BaseModel):
    name: str
    code: Optional[str] = None
    semester: Optional[str] = None


class SubjectResponse(BaseModel):
    id: str
    student_id: str
    name: str
    code: Optional[str]
    semester: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# Week Schemas
class WeekCreate(BaseModel):
    subject_id: str
    week_number: int
    title: Optional[str] = None


class WeekResponse(BaseModel):
    id: str
    subject_id: str
    week_number: int
    title: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# Knowledge Point Schemas
class KnowledgePointCreate(BaseModel):
    week_id: str
    title: str
    content: Optional[str] = None
    difficulty_level: str = "beginner"


class KnowledgePointResponse(BaseModel):
    id: str
    week_id: str
    title: str
    content: Optional[str]
    difficulty_level: str
    status: str
    learning_magic_doc: Optional[str]

    class Config:
        from_attributes = True


# Question Schemas
class QuestionCreate(BaseModel):
    knowledge_point_id: str
    question_type: str
    question_text: str
    options: Optional[List[str]] = None
    correct_answer: str
    explanation: Optional[str] = None
    difficulty: str = "medium"


class QuestionResponse(BaseModel):
    id: str
    question_type: str
    question_text: str
    options: Optional[List[str]]
    difficulty: str

    class Config:
        from_attributes = True


# Chat Schemas
class ChatRequest(BaseModel):
    student_id: str
    message: str
    highlighted_text: Optional[List[str]] = []
    current_context: Optional[Dict[str, Any]] = {}


class ChatResponse(BaseModel):
    response: str
    context_used: Optional[Dict[str, Any]] = {}


# Upload Schemas
class UploadResponse(BaseModel):
    file_id: str
    filename: str
    week_id: str
    status: str
    message: str


# Learning Magic Schemas
class LearningMagicRequest(BaseModel):
    knowledge_point_id: str
    include_questions: bool = True


class LearningMagicResponse(BaseModel):
    knowledge_point_id: str
    title: str
    content: str
    example_questions: List[QuestionResponse]
    analogy_questions: List[QuestionResponse]
    reflection_prompts: List[str]


# Mind Map Schemas
class MindMapNode(BaseModel):
    id: str
    label: str
    week: int
    difficulty: str


class MindMapEdge(BaseModel):
    source: str
    target: str
    relationship: str


class MindMapResponse(BaseModel):
    nodes: List[MindMapNode]
    edges: List[MindMapEdge]


# Progress Schemas
class ProgressResponse(BaseModel):
    subject_id: str
    total_weeks: int
    completed_weeks: int
    total_knowledge_points: int
    completed_knowledge_points: int
    average_quiz_score: float
    time_spent_minutes: int


# Question Attempt Schemas
class QuestionAttemptCreate(BaseModel):
    student_id: str
    question_id: str
    student_answer: str


class QuestionAttemptResponse(BaseModel):
    id: str
    is_correct: bool
    score: float
    explanation: str

    class Config:
        from_attributes = True
