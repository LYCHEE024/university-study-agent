"""
Database models for University Study Agent
"""
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base
import uuid


def generate_uuid():
    return str(uuid.uuid4())


class Student(Base):
    __tablename__ = "students"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)
    language_preference = Column(String, default="en")  # en, zh
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    subjects = relationship("Subject", back_populates="student", cascade="all, delete-orphan")
    interactions = relationship("Interaction", back_populates="student", cascade="all, delete-orphan")


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(String, primary_key=True, default=generate_uuid)
    student_id = Column(String, ForeignKey("students.id"), nullable=False)
    name = Column(String, nullable=False)
    code = Column(String)  # e.g., CS101
    semester = Column(String)  # e.g., Fall 2024
    knowledge_graph = Column(JSON)  # Store graph structure
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    student = relationship("Student", back_populates="subjects")
    weeks = relationship("Week", back_populates="subject", cascade="all, delete-orphan")


class Week(Base):
    __tablename__ = "weeks"

    id = Column(String, primary_key=True, default=generate_uuid)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False)
    week_number = Column(Integer, nullable=False)
    title = Column(String)
    ppt_files = Column(JSON)  # List of file IDs
    status = Column(String, default="pending")  # pending, in_progress, completed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    subject = relationship("Subject", back_populates="weeks")
    knowledge_points = relationship("KnowledgePoint", back_populates="week", cascade="all, delete-orphan")


class KnowledgePoint(Base):
    __tablename__ = "knowledge_points"

    id = Column(String, primary_key=True, default=generate_uuid)
    week_id = Column(String, ForeignKey("weeks.id"), nullable=False)
    title = Column(String, nullable=False)
    content = Column(Text)
    slide_reference = Column(String)  # Reference to original slide
    difficulty_level = Column(String, default="beginner")  # beginner, intermediate, advanced
    order = Column(Integer)  # Order in learning sequence
    connections = Column(JSON)  # List of connected KP IDs
    learning_magic_doc = Column(Text)  # Generated learning content
    status = Column(String, default="pending")  # pending, in_progress, completed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    week = relationship("Week", back_populates="knowledge_points")
    questions = relationship("Question", back_populates="knowledge_point", cascade="all, delete-orphan")


class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True, default=generate_uuid)
    knowledge_point_id = Column(String, ForeignKey("knowledge_points.id"), nullable=False)
    question_type = Column(String)  # example, analogy, multiple_choice, short_answer
    question_text = Column(Text, nullable=False)
    options = Column(JSON)  # For multiple choice
    correct_answer = Column(Text)
    explanation = Column(Text)
    difficulty = Column(String, default="medium")  # easy, medium, hard, very_hard
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    knowledge_point = relationship("KnowledgePoint", back_populates="questions")
    attempts = relationship("QuestionAttempt", back_populates="question", cascade="all, delete-orphan")


class QuestionAttempt(Base):
    __tablename__ = "question_attempts"

    id = Column(String, primary_key=True, default=generate_uuid)
    student_id = Column(String, ForeignKey("students.id"), nullable=False)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)
    student_answer = Column(Text)
    is_correct = Column(Boolean)
    score = Column(Float)
    attempt_number = Column(Integer, default=1)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    question = relationship("Question", back_populates="attempts")


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(String, primary_key=True, default=generate_uuid)
    student_id = Column(String, ForeignKey("students.id"), nullable=False)
    interaction_type = Column(String)  # chat, highlight, voice, question_answer
    content = Column(JSON)  # Store interaction details
    context = Column(JSON)  # Store relevant context
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    student = relationship("Student", back_populates="interactions")


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(String, primary_key=True, default=generate_uuid)
    subject_id = Column(String, ForeignKey("subjects.id"), nullable=False)
    title = Column(String, nullable=False)
    assignment_type = Column(String)  # personal, group
    description = Column(Text)
    requirements = Column(JSON)
    todo_list = Column(JSON)  # Generated step-by-step guide
    due_date = Column(DateTime(timezone=True))
    status = Column(String, default="pending")  # pending, in_progress, completed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class PPTFile(Base):
    __tablename__ = "ppt_files"

    id = Column(String, primary_key=True, default=generate_uuid)
    week_id = Column(String, ForeignKey("weeks.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer)
    language = Column(String, default="en")  # en, zh
    processed = Column(Boolean, default=False)
    extracted_text = Column(Text)
    extracted_images = Column(JSON)  # List of image data
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    processed_at = Column(DateTime(timezone=True))
