"""
SQLAlchemy database models
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, JSON, Numeric
from datetime import datetime
from app.db.base import Base

# Import User model from app.models.user
from app.models.user import User, SubscriptionTier


class UploadedFile(Base):
    """Model for tracking uploaded PPT and PDF files"""
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(String, index=True, nullable=True)  # Foreign key to users table
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String, nullable=True)  # 'ppt', 'pptx', 'pdf'
    status = Column(String, default="processing")  # processing, completed, failed
    total_slides = Column(Integer, nullable=True)
    total_images = Column(Integer, nullable=True)
    total_text_length = Column(Integer, nullable=True)
    language = Column(String, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)


class LearningMagicDoc(Base):
    """Model for Learning Magic documents"""
    __tablename__ = "learning_magic_docs"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(String, unique=True, index=True, nullable=False)
    upload_id = Column(String, index=True, nullable=False)
    subject = Column(String, nullable=False)
    week_number = Column(Integer, default=1)
    student_level = Column(String, default="intermediate")
    language = Column(String, default="en")
    status = Column(String, default="generating")  # generating, completed, failed
    json_path = Column(String, nullable=True)
    md_path = Column(String, nullable=True)
    total_knowledge_points = Column(Integer, nullable=True)
    generation_time = Column(Integer, nullable=True)  # seconds
    generated_at = Column(DateTime, default=datetime.utcnow)
    error_message = Column(Text, nullable=True)


class ComprehensiveLearningDoc(Base):
    """Model for comprehensive learning documents"""
    __tablename__ = "comprehensive_learning_docs"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(String, unique=True, index=True, nullable=False)
    upload_id = Column(String, index=True, nullable=False)
    user_id = Column(String, index=True, nullable=True)  # Foreign key to users table
    subject = Column(String, nullable=False)
    week_number = Column(Integer, default=1)
    student_level = Column(String, default="intermediate")
    language = Column(String, default="en")
    status = Column(String, default="generating")  # generating, completed, failed
    json_path = Column(String, nullable=True)
    md_path = Column(String, nullable=True)
    total_pages = Column(Integer, nullable=True)
    coverage_percentage = Column(Integer, nullable=True)  # 0-100
    generation_time = Column(Integer, nullable=True)  # seconds
    generated_at = Column(DateTime, default=datetime.utcnow)
    error_message = Column(Text, nullable=True)

    # Progress tracking fields
    progress_percentage = Column(Integer, default=0)  # 0-100
    current_step = Column(String, nullable=True)  # Current processing step
    pages_processed = Column(Integer, default=0)  # Pages completed
    estimated_time_remaining = Column(Integer, nullable=True)  # seconds
    started_at = Column(DateTime, nullable=True)  # When generation started


class ChatHistory(Base):
    """Model for chat history"""
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(String, index=True, nullable=False)
    upload_id = Column(String, index=True, nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    sources = Column(Text, nullable=True)  # JSON string of sources
    confidence = Column(Integer, nullable=True)  # 0-100
    timestamp = Column(DateTime, default=datetime.utcnow)

    # NEW FIELDS for chatbot feature
    doc_id = Column(String, index=True, nullable=True)  # Link to magic learning doc
    page_number = Column(Integer, nullable=True)  # Page context
    highlighted_text = Column(Text, nullable=True)  # User's highlighted text
    teaching_style = Column(String, nullable=True)  # "socratic", "direct", "hybrid"
    confusion_level = Column(String, nullable=True)  # "low", "medium", "high"
    context_used = Column(JSON, nullable=True)  # Full context object
    follow_up_suggestions = Column(JSON, nullable=True)  # List of suggestions


class ChatSession(Base):
    """Model for chat session metadata"""
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(String, unique=True, index=True, nullable=False)
    upload_id = Column(String, index=True, nullable=False)
    doc_id = Column(String, index=True, nullable=True)
    user_id = Column(String, index=True, nullable=True)  # Foreign key to users table
    student_id = Column(String, index=True, nullable=True)  # Future: link to student

    created_at = Column(DateTime, default=datetime.utcnow)
    last_message_at = Column(DateTime, default=datetime.utcnow)
    total_messages = Column(Integer, default=0)

    # Teaching analytics
    current_teaching_style = Column(String, default="direct")
    confusion_trend = Column(String, nullable=True)  # "improving", "stable", "declining"
    topics_covered = Column(JSON, nullable=True)  # List of topics discussed

    # Session state
    is_active = Column(Boolean, default=True)
    session_metadata = Column(JSON, nullable=True)  # Flexible metadata storage


class KnowledgeGraph(Base):
    """Model for knowledge graphs/mind maps"""
    __tablename__ = "knowledge_graphs"

    id = Column(Integer, primary_key=True, index=True)
    graph_id = Column(String, unique=True, index=True, nullable=False)
    upload_id = Column(String, index=True, nullable=False)
    total_nodes = Column(Integer, nullable=True)
    total_edges = Column(Integer, nullable=True)
    graph_data = Column(Text, nullable=True)  # JSON string
    format = Column(String, default="d3")  # d3, cytoscape, vis
    created_at = Column(DateTime, default=datetime.utcnow)


# ============================================
# Payment System Models
# ============================================

class Order(Base):
    """Model for orders (both free trial and paid)"""
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(64), unique=True, index=True, nullable=False)
    order_code = Column(String(6), nullable=True, index=True)  # Short code for payment matching (e.g. A7X3)
    user_id = Column(String(64), index=True, nullable=False)
    upload_id = Column(String(64), index=True, nullable=True)  # Nullable for page-purchase orders

    # Pricing
    amount = Column(Numeric(10, 2), nullable=False, default=0.00)
    page_count = Column(Integer, nullable=False)
    is_free_trial = Column(Boolean, default=False)
    is_admin_free = Column(Boolean, default=False)

    # Payment
    payment_method = Column(String(20), nullable=True)  # wechat, alipay, free_trial, admin_free
    payment_status = Column(String(20), default='pending', index=True)
    # Status: pending, user_claimed_paid, verified, failed, refunded, expired

    # Manual verification
    user_claimed_paid_at = Column(DateTime, nullable=True)
    verified_by_admin = Column(Boolean, default=False)
    verified_at = Column(DateTime, nullable=True)
    admin_user_id = Column(String(64), nullable=True)
    admin_notes = Column(Text, nullable=True)

    # User transaction info
    user_transaction_note = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=True)

    # Generation tracking
    generation_started = Column(Boolean, default=False)
    generation_completed = Column(Boolean, default=False)
    doc_id = Column(String(64), nullable=True)


class UserFreeTrial(Base):
    """Model for tracking free trial usage"""
    __tablename__ = "user_free_trials"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(64), unique=True, index=True, nullable=False)
    trial_used = Column(Boolean, default=False)
    trial_order_id = Column(String(64), nullable=True)
    trial_upload_id = Column(String(64), nullable=True)
    trial_page_count = Column(Integer, nullable=True)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class PaymentMethod(Base):
    """Model for payment methods (QR codes)"""
    __tablename__ = "payment_methods"

    id = Column(Integer, primary_key=True, index=True)
    method_type = Column(String(20), nullable=False)  # wechat, alipay
    qr_code_image_url = Column(String(512), nullable=True)
    account_name = Column(String(128), nullable=True)
    account_info = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, index=True)
    display_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PaymentTransaction(Base):
    """Model for payment transaction log"""
    __tablename__ = "payment_transactions"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(64), index=True, nullable=False)
    transaction_id = Column(String(128), index=True, nullable=True)
    amount = Column(Numeric(10, 2), nullable=True)
    payment_method = Column(String(20), nullable=True)
    status = Column(String(20), nullable=True)

    # For future WeChat Pay API
    callback_data = Column(JSON, nullable=True)
    callback_signature = Column(String(128), nullable=True)
    callback_verified = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
