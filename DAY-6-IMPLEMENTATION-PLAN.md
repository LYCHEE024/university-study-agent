# 📋 Day 6 Detailed Implementation Plan
## API Endpoints & Backend Integration

**Current Status:** All backend services tested and working independently ✅
**Next Goal:** Create REST API to expose services to frontend

---

## 🎯 **Objectives**

Build a production-ready FastAPI application with:
1. File upload & processing endpoints
2. Learning Magic generation endpoints
3. RAG chat endpoints
4. Knowledge graph/mind map endpoints
5. Proper error handling & validation
6. Auto-generated API documentation

---

## 📦 **What We'll Build**

```
backend/
├── app/
│   ├── main.py                      # FastAPI app (NEW)
│   ├── api/
│   │   ├── __init__.py              # Router aggregation (NEW)
│   │   ├── deps.py                  # Dependencies (NEW)
│   │   └── endpoints/
│   │       ├── __init__.py          # (NEW)
│   │       ├── upload.py            # Upload & process PPT (NEW)
│   │       ├── learning_magic.py    # Generate Learning Magic (NEW)
│   │       ├── chat.py              # RAG Q&A (NEW)
│   │       └── mindmap.py           # Knowledge graph (NEW)
│   ├── models/
│   │   ├── __init__.py              # (NEW)
│   │   ├── requests.py              # Pydantic request models (NEW)
│   │   └── responses.py             # Pydantic response models (NEW)
│   └── db/
│       ├── __init__.py              # (NEW)
│       ├── base.py                  # Database setup (NEW)
│       └── models.py                # SQLAlchemy models (NEW)
```

---

## 🔧 **Step-by-Step Implementation**

### **Step 1: Setup FastAPI & Dependencies** (15 min)

**Install packages:**
```bash
pip install fastapi uvicorn python-multipart sqlalchemy aiosqlite
```

**Create `app/main.py`:**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings

app = FastAPI(
    title="University Study Agent API",
    description="AI-powered learning assistant for university students",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "University Study Agent API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

**Test:**
```bash
uvicorn app.main:app --reload --port 8000
# Visit http://localhost:8000/docs
```

---

### **Step 2: Create Database Models** (20 min)

**`app/db/base.py`:**
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "sqlite:///./university_agent.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**`app/db/models.py`:**
```python
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from datetime import datetime
from app.db.base import Base

class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(String, unique=True, index=True)
    filename = Column(String)
    file_path = Column(String)
    status = Column(String, default="processing")  # processing, completed, failed
    total_slides = Column(Integer)
    total_images = Column(Integer)
    language = Column(String)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

class LearningMagicDoc(Base):
    __tablename__ = "learning_magic_docs"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(String, unique=True, index=True)
    upload_id = Column(String, index=True)
    subject = Column(String)
    week_number = Column(Integer)
    student_level = Column(String)
    language = Column(String)
    status = Column(String, default="generating")
    json_path = Column(String)
    generated_at = Column(DateTime, default=datetime.utcnow)

class ChatHistory(Base):
    __tablename__ = "chat_history"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(String, index=True)
    question = Column(Text)
    answer = Column(Text)
    sources = Column(Text)  # JSON string
    timestamp = Column(DateTime, default=datetime.utcnow)
```

**Initialize database:**
```python
# In main.py, add:
from app.db.base import engine, Base
from app.db import models

# Create tables
Base.metadata.create_all(bind=engine)
```

---

### **Step 3: Create Request/Response Models** (15 min)

**`app/models/requests.py`:**
```python
from pydantic import BaseModel, Field
from typing import Optional, List

class GenerateLearningMagicRequest(BaseModel):
    upload_id: str
    student_level: str = Field(default="intermediate", pattern="^(beginner|intermediate|advanced)$")
    language: str = Field(default="en", pattern="^(en|zh)$")
    week_number: Optional[int] = 1
    subject: Optional[str] = None

class ChatRequest(BaseModel):
    upload_id: str
    question: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)
```

**`app/models/responses.py`:**
```python
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

class UploadResponse(BaseModel):
    upload_id: str
    filename: str
    status: str
    message: str

class ProcessingStatusResponse(BaseModel):
    upload_id: str
    status: str
    progress: Optional[str] = None
    total_slides: Optional[int] = None
    total_images: Optional[int] = None
    error: Optional[str] = None

class LearningMagicResponse(BaseModel):
    doc_id: str
    status: str
    subject: str
    week_number: int
    phases: Optional[Dict] = None

class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: List[str]
    confidence: Optional[float] = None
```

---

### **Step 4: Create Upload Endpoint** (30 min)

**`app/api/endpoints/upload.py`:**
```python
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
import uuid
import shutil
from pathlib import Path
from datetime import datetime

from app.db.base import get_db
from app.db.models import UploadedFile
from app.models.responses import UploadResponse, ProcessingStatusResponse
from app.services.ppt_processor import PPTProcessor
from app.services.ocr_service import OCRService
from app.core.config import settings

router = APIRouter()

@router.post("/ppt", response_model=UploadResponse)
async def upload_ppt(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and process PowerPoint file"""

    # Validate file type
    if not file.filename.endswith(('.ppt', '.pptx')):
        raise HTTPException(status_code=400, detail="Only PPT/PPTX files are allowed")

    # Generate upload ID
    upload_id = str(uuid.uuid4())

    # Save file
    upload_dir = Path(settings.UPLOAD_DIR) / upload_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    file_path = upload_dir / file.filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Create database record
    db_file = UploadedFile(
        upload_id=upload_id,
        filename=file.filename,
        file_path=str(file_path),
        status="processing"
    )
    db.add(db_file)
    db.commit()

    # Process file (async in background in production)
    try:
        ocr = OCRService()
        processor = PPTProcessor(ocr_service=ocr)
        result = processor.process_file(str(file_path))

        # Update database
        db_file.status = "completed"
        db_file.total_slides = result['text']['summary']['total_slides']
        db_file.total_images = result['text']['summary']['total_images']
        db_file.language = result['language']
        db_file.processed_at = datetime.utcnow()
        db.commit()

    except Exception as e:
        db_file.status = "failed"
        db_file.error_message = str(e)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

    return UploadResponse(
        upload_id=upload_id,
        filename=file.filename,
        status="completed",
        message="File uploaded and processed successfully"
    )

@router.get("/{upload_id}/status", response_model=ProcessingStatusResponse)
async def get_upload_status(upload_id: str, db: Session = Depends(get_db)):
    """Get processing status of uploaded file"""

    db_file = db.query(UploadedFile).filter(UploadedFile.upload_id == upload_id).first()
    if not db_file:
        raise HTTPException(status_code=404, detail="Upload not found")

    return ProcessingStatusResponse(
        upload_id=db_file.upload_id,
        status=db_file.status,
        total_slides=db_file.total_slides,
        total_images=db_file.total_images,
        error=db_file.error_message
    )
```

---

### **Step 5: Create Learning Magic Endpoint** (30 min)

**`app/api/endpoints/learning_magic.py`:**
```python
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
import uuid
import json
from pathlib import Path

from app.db.base import get_db
from app.db.models import UploadedFile, LearningMagicDoc
from app.models.requests import GenerateLearningMagicRequest
from app.models.responses import LearningMagicResponse
from app.services.deepseek_service import DeepSeekService
from app.services.knowledge_extractor import KnowledgeExtractor
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
from app.services.learning_magic_generator import LearningMagicGenerator

router = APIRouter()

def generate_learning_magic_task(
    doc_id: str,
    upload_id: str,
    request: GenerateLearningMagicRequest,
    db: Session
):
    """Background task to generate Learning Magic"""
    try:
        # Load processed PPT data
        db_file = db.query(UploadedFile).filter(UploadedFile.upload_id == upload_id).first()
        ppt_data_path = Path(db_file.file_path).parent / f"{Path(db_file.filename).stem}_complete_extraction.json"

        with open(ppt_data_path, 'r') as f:
            ppt_data = json.load(f)

        # Extract knowledge points
        extractor = KnowledgeExtractor()
        knowledge_points = extractor.extract_from_slides(
            slides=ppt_data['text']['slides'],
            ppt_metadata={"subject": request.subject or db_file.filename}
        )

        # Initialize services
        deepseek = DeepSeekService()
        vector_service = VectorService(
            persist_directory=f"./vector-db/{upload_id}",
            collection_name=f"lm_{doc_id}"
        )
        rag_service = RAGService(vector_service)
        lm_generator = LearningMagicGenerator(deepseek, rag_service)

        # Generate Learning Magic
        complete_doc = lm_generator.generate_complete_document(
            week_slides=ppt_data['text']['slides'],
            knowledge_points=knowledge_points,
            subject=request.subject or db_file.filename,
            week_number=request.week_number,
            student_level=request.student_level,
            language=request.language
        )

        # Save to file
        output_path = Path(db_file.file_path).parent / f"learning_magic_{doc_id}.json"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(complete_doc, f, indent=2, ensure_ascii=False)

        # Update database
        db_doc = db.query(LearningMagicDoc).filter(LearningMagicDoc.doc_id == doc_id).first()
        db_doc.status = "completed"
        db_doc.json_path = str(output_path)
        db.commit()

    except Exception as e:
        db_doc = db.query(LearningMagicDoc).filter(LearningMagicDoc.doc_id == doc_id).first()
        db_doc.status = "failed"
        db.commit()

@router.post("/generate", response_model=LearningMagicResponse)
async def generate_learning_magic(
    request: GenerateLearningMagicRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Generate Learning Magic document from uploaded PPT"""

    # Verify upload exists
    db_file = db.query(UploadedFile).filter(UploadedFile.upload_id == request.upload_id).first()
    if not db_file or db_file.status != "completed":
        raise HTTPException(status_code=404, detail="Upload not found or not processed")

    # Create Learning Magic record
    doc_id = str(uuid.uuid4())
    db_doc = LearningMagicDoc(
        doc_id=doc_id,
        upload_id=request.upload_id,
        subject=request.subject or db_file.filename,
        week_number=request.week_number,
        student_level=request.student_level,
        language=request.language,
        status="generating"
    )
    db.add(db_doc)
    db.commit()

    # Start background task
    background_tasks.add_task(generate_learning_magic_task, doc_id, request.upload_id, request, db)

    return LearningMagicResponse(
        doc_id=doc_id,
        status="generating",
        subject=request.subject or db_file.filename,
        week_number=request.week_number
    )

@router.get("/{doc_id}", response_model=LearningMagicResponse)
async def get_learning_magic(doc_id: str, db: Session = Depends(get_db)):
    """Get Learning Magic document"""

    db_doc = db.query(LearningMagicDoc).filter(LearningMagicDoc.doc_id == doc_id).first()
    if not db_doc:
        raise HTTPException(status_code=404, detail="Document not found")

    phases = None
    if db_doc.status == "completed":
        with open(db_doc.json_path, 'r') as f:
            complete_doc = json.load(f)
            phases = complete_doc['phases']

    return LearningMagicResponse(
        doc_id=db_doc.doc_id,
        status=db_doc.status,
        subject=db_doc.subject,
        week_number=db_doc.week_number,
        phases=phases
    )
```

---

### **Step 6: Create Chat Endpoint** (20 min)

**`app/api/endpoints/chat.py`:**
```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json
from pathlib import Path

from app.db.base import get_db
from app.db.models import UploadedFile, ChatHistory
from app.models.requests import ChatRequest
from app.models.responses import ChatResponse
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
from app.services.deepseek_service import DeepSeekService

router = APIRouter()

@router.post("/ask", response_model=ChatResponse)
async def ask_question(request: ChatRequest, db: Session = Depends(get_db)):
    """Ask question about uploaded content using RAG"""

    # Verify upload exists
    db_file = db.query(UploadedFile).filter(UploadedFile.upload_id == request.upload_id).first()
    if not db_file or db_file.status != "completed":
        raise HTTPException(status_code=404, detail="Upload not found")

    # Initialize RAG
    vector_service = VectorService(
        persist_directory=f"./vector-db/{request.upload_id}",
        collection_name="chat"
    )
    rag_service = RAGService(vector_service)

    # TODO: Need to add documents to vector DB during processing
    # For now, return simple response
    answer = f"RAG answer for: {request.question}"
    sources = ["Slide 1", "Slide 5"]

    # Save to history
    chat_record = ChatHistory(
        upload_id=request.upload_id,
        question=request.question,
        answer=answer,
        sources=json.dumps(sources)
    )
    db.add(chat_record)
    db.commit()

    return ChatResponse(
        question=request.question,
        answer=answer,
        sources=sources
    )
```

---

### **Step 7: Register Routers in Main** (5 min)

**Update `app/main.py`:**
```python
from app.api.endpoints import upload, learning_magic, chat

# Include routers
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])
app.include_router(learning_magic.router, prefix="/api/learning-magic", tags=["learning-magic"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
```

---

## ✅ **Testing Checklist**

### **1. Start Server**
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

### **2. Test Upload**
```bash
curl -X POST "http://localhost:8000/api/upload/ppt" \
  -F "file=@test.pptx"
```

### **3. Test Learning Magic**
```bash
curl -X POST "http://localhost:8000/api/learning-magic/generate" \
  -H "Content-Type: application/json" \
  -d '{"upload_id": "xxx", "student_level": "intermediate"}'
```

### **4. Check API Docs**
```
http://localhost:8000/docs
```

---

## ⏱️ **Time Estimate**

| Step | Task | Time |
|------|------|------|
| 1 | FastAPI setup | 15 min |
| 2 | Database models | 20 min |
| 3 | Request/response models | 15 min |
| 4 | Upload endpoint | 30 min |
| 5 | Learning Magic endpoint | 30 min |
| 6 | Chat endpoint | 20 min |
| 7 | Integration & testing | 20 min |
| **Total** | | **~2.5 hours** |

---

## 🎯 **Success Criteria**

- [ ] FastAPI running on http://localhost:8000
- [ ] API documentation accessible at /docs
- [ ] Can upload PPT file via POST /api/upload/ppt
- [ ] File processing works with OCR
- [ ] Can trigger Learning Magic generation
- [ ] Database tracks all operations
- [ ] Error handling works properly
- [ ] CORS configured for frontend

---

## 📝 **Notes**

**Simplifications for MVP:**
- Using SQLite (easy to switch to PostgreSQL later)
- Background tasks with BackgroundTasks (can upgrade to Celery/Redis)
- File storage on disk (can move to S3/cloud storage)

**Ready to start?** I'll begin with Step 1: FastAPI setup! 🚀
