# 📅 Day 6 Plan: API Endpoints & Backend Integration

## ✅ **What We've Completed So Far:**

- ✅ **Day 1-2:** Project setup, PPT processing pipeline
- ✅ **Day 3:** Vector database (ChromaDB) & RAG system
- ✅ **Day 4:** Knowledge extraction & knowledge graph
- ✅ **Day 5:** DeepSeek LLM integration & Learning Magic generation
- ✅ **Bonus:** OCR integration for extracting text from images

**Current Status:** Backend services are fully built and tested independently!

---

## 🎯 **Day 6 Goal: API Endpoints & Backend Integration**

**Objective:** Create RESTful API endpoints to expose all our backend services, enabling the frontend to interact with the system.

---

## 📦 **Day 6 Deliverables**

### 1. **FastAPI Application Setup**
Create the main API application structure:
```
backend/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py          # Dependency injection
│   │   └── endpoints/
│   │       ├── __init__.py
│   │       ├── upload.py    # File upload endpoints
│   │       ├── learning_magic.py  # Learning Magic endpoints
│   │       ├── knowledge_graph.py # Mind map endpoints
│   │       ├── chat.py      # RAG chat endpoints
│   │       └── search.py    # Search endpoints
```

### 2. **Core API Endpoints**

#### **A. Upload & Processing** (`/api/upload/`)
```python
POST /api/upload/ppt
    - Upload PowerPoint file
    - Extract text & images with OCR
    - Store in vector database
    - Return upload_id and processing status

GET /api/upload/{upload_id}/status
    - Check processing status
    - Return progress information

GET /api/upload/{upload_id}/summary
    - Get extraction summary
    - Return slides count, images, text length
```

#### **B. Learning Magic** (`/api/learning-magic/`)
```python
POST /api/learning-magic/generate
    - Generate Learning Magic document from uploaded PPT
    - Parameters: upload_id, student_level, language
    - Return document_id

GET /api/learning-magic/{document_id}
    - Retrieve complete 5-phase document
    - Return all phases with metadata

GET /api/learning-magic/{document_id}/phase/{phase_number}
    - Get specific phase (1-5)
    - Return phase content

POST /api/learning-magic/{document_id}/feedback
    - Submit user feedback on generated content
```

#### **C. Knowledge Graph / Mind Map** (`/api/mindmap/`)
```python
GET /api/mindmap/{upload_id}
    - Generate mind map from uploaded content
    - Return knowledge graph in D3.js/Cytoscape format

GET /api/mindmap/{upload_id}/learning-path
    - Get personalized learning path
    - Parameters: difficulty (beginner/intermediate/advanced)
    - Return ordered list of knowledge points

GET /api/mindmap/{upload_id}/related/{concept_id}
    - Find related concepts
    - Return connected knowledge points
```

#### **D. RAG Chat** (`/api/chat/`)
```python
POST /api/chat/ask
    - Ask questions about uploaded content
    - Uses RAG for context-aware answers
    - Parameters: upload_id, question, history
    - Return answer with sources

GET /api/chat/{upload_id}/history
    - Get chat history for a document

POST /api/chat/{upload_id}/clear
    - Clear chat history
```

#### **E. Search** (`/api/search/`)
```python
POST /api/search/semantic
    - Semantic search across all documents
    - Parameters: query, top_k, filters
    - Return relevant slides/knowledge points

GET /api/search/documents
    - List all uploaded documents
    - Return metadata, upload dates, status
```

### 3. **Database Models**
Create database schema for:
- Uploaded files metadata
- Processing status tracking
- Learning Magic documents
- Chat history
- User feedback

### 4. **Background Tasks**
Implement async processing for:
- PPT extraction (long-running)
- Learning Magic generation (2-5 minutes)
- Knowledge graph building
- Vector database indexing

### 5. **Error Handling & Validation**
- Request validation with Pydantic models
- Error responses with proper HTTP status codes
- Rate limiting for API calls
- File size/type validation

### 6. **API Documentation**
- Auto-generated OpenAPI/Swagger docs
- Example requests/responses
- Integration guides

---

## 🔧 **Technical Stack**

```python
# Core Framework
FastAPI==0.104.1           # Modern async web framework
uvicorn==0.24.0            # ASGI server
python-multipart==0.0.6    # File upload support

# Database
sqlalchemy==2.0.23         # ORM for metadata storage
alembic==1.12.1            # Database migrations

# Background Tasks
celery==5.3.4              # Task queue (optional)
redis==5.0.1               # Task broker

# Already installed
pydantic==2.5.0            # Data validation
httpx==0.25.1              # HTTP client
```

---

## 📝 **Implementation Steps**

### **Step 1: Setup FastAPI Application** (30 min)
```python
# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.endpoints import upload, learning_magic, chat

app = FastAPI(
    title="University Study Agent API",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])
app.include_router(learning_magic.router, prefix="/api/learning-magic", tags=["learning-magic"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
```

### **Step 2: Create Upload Endpoint** (1 hour)
Handle file uploads, process with OCR, store in vector DB

### **Step 3: Create Learning Magic Endpoints** (1 hour)
Expose Learning Magic generation and retrieval

### **Step 4: Create Chat Endpoint** (45 min)
RAG-powered Q&A system

### **Step 5: Create Mind Map Endpoint** (45 min)
Return knowledge graph data for visualization

### **Step 6: Testing & Documentation** (30 min)
Test all endpoints, generate API docs

---

## ✅ **Success Criteria for Day 6**

- [ ] FastAPI application running on `http://localhost:8000`
- [ ] All core endpoints implemented and working
- [ ] File upload with OCR processing functional
- [ ] Learning Magic generation via API
- [ ] RAG chat responding to questions
- [ ] Mind map data export working
- [ ] API documentation at `/docs`
- [ ] CORS configured for frontend access
- [ ] Error handling implemented
- [ ] Background task processing working

---

## 🧪 **Testing Strategy**

### **Manual Testing:**
```bash
# Start server
uvicorn app.main:app --reload

# Test upload
curl -X POST "http://localhost:8000/api/upload/ppt" \
  -F "file=@test.pptx"

# Test Learning Magic
curl -X POST "http://localhost:8000/api/learning-magic/generate" \
  -H "Content-Type: application/json" \
  -d '{"upload_id": "xxx", "student_level": "intermediate"}'

# Test chat
curl -X POST "http://localhost:8000/api/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{"upload_id": "xxx", "question": "What is a bond?"}'
```

### **Automated Testing:**
```python
# tests/test_api.py
import pytest
from fastapi.testclient import TestClient

def test_upload_ppt():
    response = client.post("/api/upload/ppt", files={"file": ppt_file})
    assert response.status_code == 200
    assert "upload_id" in response.json()

def test_generate_learning_magic():
    response = client.post("/api/learning-magic/generate", json={...})
    assert response.status_code == 200
```

---

## 📊 **Expected Timeline**

| Task | Time | Priority |
|------|------|----------|
| FastAPI setup | 30 min | High |
| Upload endpoints | 1 hour | High |
| Learning Magic endpoints | 1 hour | High |
| Chat endpoints | 45 min | High |
| Mind map endpoints | 45 min | Medium |
| Error handling | 30 min | High |
| Testing | 30 min | High |
| Documentation | 15 min | Medium |
| **Total** | **~5 hours** | |

---

## 🔄 **After Day 6:**

Once API endpoints are ready, we move to **frontend development**:

**Day 7:** Frontend Setup (Next.js)
- Initialize Next.js project
- Setup Tailwind CSS
- Create basic page structure
- Connect to API endpoints

**Day 8:** Interactive Learning Interface
- Upload interface
- Learning Magic display
- Chat interface
- Real-time updates

**Day 9:** Mind Map Visualization
- Knowledge graph visualization
- Interactive exploration
- Learning path display

**Day 10:** Testing & Deployment
- End-to-end testing
- Docker setup
- Deployment configuration

---

## 💡 **Quick Start for Day 6**

```bash
# 1. Install FastAPI dependencies
pip install fastapi uvicorn python-multipart sqlalchemy

# 2. Create main.py
# (Code provided in Step 1 above)

# 3. Run development server
uvicorn app.main:app --reload --port 8000

# 4. Open API docs
# http://localhost:8000/docs
```

---

## 🎯 **Key Integration Points**

Day 6 connects everything we've built:

```
Frontend (Days 7-9)
    ↓
API Endpoints (Day 6) ← YOU ARE HERE
    ↓
Backend Services:
    ├─ PPT Processor + OCR (Days 2 + Bonus)
    ├─ Vector DB + RAG (Day 3)
    ├─ Knowledge Graph (Day 4)
    └─ Learning Magic + LLM (Day 5)
```

---

**Ready to start Day 6?** We'll create a production-ready REST API that brings all our services together! 🚀
