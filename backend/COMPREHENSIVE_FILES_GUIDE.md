# COMPREHENSIVE LEARNING - File Usage Guide

## FILES TO KEEP (22 files)

### 📂 API Endpoints (2 files)
1. **comprehensive_learning.py** - Main API endpoint
   - POST /generate - Start comprehensive generation (background task)
   - GET /{doc_id} - Get generation status and result
   - Orchestrates entire pipeline

2. **upload.py** - File upload endpoint
   - POST /upload - Upload PPT/PDF files
   - Creates upload_id for tracking
   - Required before generating comprehensive docs

---

### 📂 Core Processing Services (14 files)

**Main Generation Pipeline:**

3. **comprehensive_generator_async.py** ⭐ MAIN GENERATOR (ASYNC + PARALLEL)
   - Generates page-by-page explanations with 10× speedup
   - Processes 10 pages in parallel using asyncio.gather()
   - Uses pedagogical prompts (we just fixed this!)
   - Handles chunking for large pages
   - Calls image_descriptor for visual content

4. **comprehensive_generator.py** - Sync fallback generator
   - Sequential page-by-page generation (slower)
   - Backup if async fails
   - Same logic as async version but no parallelism

5. **tranche_orchestrator.py** - Batch orchestrator
   - Splits document into 30-page tranches
   - Coordinates async batch processing
   - Manages prerequisites, summary, exam checklist
   - Progress tracking

**Content Filtering & Structuring:**

6. **content_classifier.py** ⭐ YOUR FILTER FOR REDUNDANT INFO!
   - Filters OUT metadata: instructor names, course codes, page numbers, university info, dates
   - Keeps ONLY academic content: definitions, theorems, formulas, examples, concepts
   - Saves tokens by not explaining irrelevant content
   - Used at line 68-74 in comprehensive_generator_async.py

7. **content_mapper.py** - Content structure mapper
   - Creates hierarchical map of all pages
   - Tracks titles, sections, blocks for 100% coverage
   - Feeds into coverage_verifier

8. **content_chunker.py** - Large page chunker
   - Splits pages with >90k tokens into chunks
   - Prevents LLM context overflow
   - Recombines chunk explanations

9. **coverage_verifier.py** - 100% coverage checker
   - Verifies all pages generated
   - Checks for missing content
   - Generates coverage report

**Document Processing:**

10. **ppt_processor.py** - PowerPoint processor
    - Extracts slides, text, images, formulas
    - Detects block types (heading, paragraph, bullet, etc.)
    - Returns processed_data dict

11. **pdf_processor.py** - PDF processor
    - Extracts PDF pages, text, images
    - OCR for scanned PDFs
    - Same output format as ppt_processor

12. **ocr_service.py** - OCR service
    - Extracts text from images using Tesseract/EasyOCR
    - Used by ppt_processor and pdf_processor
    - Handles image preprocessing

**AI Services:**

13. **deepseek_service.py** ⭐ LLM SERVICE
    - DeepSeek API client (async + sync)
    - generate_text_async() - For parallel page processing
    - generate_text_sync() - For image descriptions
    - Manages API calls, retries, rate limiting

14. **image_descriptor.py** ⭐ IMAGE DESCRIBER (WE JUST FIXED THIS!)
    - Generates detailed image descriptions for students
    - Now properly uses image_data (not just OCR)
    - Infers diagram types when OCR is empty
    - Pedagogical descriptions (like a teacher explaining)

15. **vector_service.py** - Vector embeddings
    - ChromaDB integration
    - Stores document chunks as vectors
    - Used by RAG service for context retrieval

16. **rag_service.py** - RAG (Retrieval Augmented Generation)
    - Retrieves relevant context for each page
    - Optional enhancement to comprehensive generation
    - Helps LLM understand document structure

---

### 📂 Core Infrastructure (6 files)

17. **app/main.py** - FastAPI application
    - Mounts all routers
    - CORS middleware
    - Startup/shutdown events

18. **app/db/models.py** - Database ORM models
    - UploadedFile - Tracks uploaded PPT/PDF
    - ComprehensiveLearningDoc - Tracks generation status
    - SQLAlchemy models

19. **app/db/base.py** - Database connection
    - SessionLocal factory
    - get_db() dependency
    - Database session management

20. **app/models/requests.py** - Request schemas
    - GenerateComprehensiveRequest
    - Pydantic validation

21. **app/models/responses.py** - Response schemas
    - ComprehensiveLearningResponse
    - Structured API responses

22. **app/core/config.py** - Configuration
    - Environment variables
    - API keys, database URL, etc.

---

## FILES TO DELETE (9 files - Unused Features)

### ❌ Unused API Endpoints (5 files)

1. **chat.py** - Chat with documents (unused feature)
2. **exam.py** - Exam question generation (unused feature)  
3. **learning.py** - Learning Magic (different feature, uses knowledge_extractor)
4. **mindmap.py** - Mind map generation (unused feature)
5. **student.py** - Student profile management (unused feature)

### ❌ Unused Services (4 files)

6. **chat_service.py** - Chat service (only used by chat.py)
7. **knowledge_extractor.py** - Extracts knowledge points (only used by learning.py, NOT comprehensive)
8. **knowledge_graph_service.py** - Knowledge graph (only used by mindmap.py)
9. **learning_magic_generator.py** - Learning Magic generator (different feature)

---

## COMPREHENSIVE LEARNING PIPELINE FLOW

```
1. User uploads PPT/PDF → upload.py
   ↓
2. File stored, upload_id created
   ↓
3. User requests comprehensive generation → comprehensive_learning.py
   ↓
4. Background task starts:
   
   a) PPT/PDF Processing:
      - ppt_processor.py OR pdf_processor.py
      - Extracts pages, text, images, formulas
      - OCR on images (ocr_service.py)
   
   b) Content Mapping:
      - content_mapper.py creates hierarchical structure
   
   c) Tranche-Based Generation (tranche_orchestrator.py):
      - Splits into 30-page tranches
      
      For each tranche:
        - Process 10 pages in parallel (max_concurrent=10)
        
        For each page:
          ① Filter content (content_classifier.py) ← YOUR FILTER!
             - Remove metadata (instructor, course code, etc.)
             - Keep academic content only
          
          ② Check if chunking needed (content_chunker.py)
             - If page >90k tokens, split into chunks
          
          ③ Generate explanation (comprehensive_generator_async.py)
             - Build pedagogical prompt
             - Call DeepSeek async (deepseek_service.py)
             - Process all chunks in parallel if needed
          
          ④ Describe images (image_descriptor.py)
             - For each image block
             - Generate detailed description
             - Use context clues if no OCR
   
   d) Generate Prerequisites (async)
   
   e) Generate Summary (async)
   
   f) Generate Exam Checklist (sync)
   
   g) Verify Coverage (coverage_verifier.py)
      - Check all pages generated
      - Calculate coverage percentage
   
   h) Save Results:
      - JSON: {doc_id}.json
      - Markdown: {doc_id}.md
      - Coverage: {doc_id}_coverage.json
   
   i) Update Database:
      - Status: completed
      - Total pages, coverage %, generation time

5. User retrieves result → GET /comprehensive-learning/{doc_id}
```

---

## KEY COMPONENTS SUMMARY

| Component | Purpose | Critical? |
|-----------|---------|-----------|
| comprehensive_generator_async.py | ⭐ Main generator (10× faster) | YES |
| content_classifier.py | ⭐ Filters metadata/redundant info | YES |
| image_descriptor.py | ⭐ Describes images pedagogically | YES |
| deepseek_service.py | ⭐ LLM API client | YES |
| tranche_orchestrator.py | Batch processing orchestrator | YES |
| ppt_processor.py | PowerPoint extraction | YES |
| pdf_processor.py | PDF extraction | YES |
| content_chunker.py | Handles large pages | YES |
| coverage_verifier.py | Ensures 100% coverage | YES |
| content_mapper.py | Maps document structure | YES |
| vector_service.py | RAG embeddings | Optional |
| rag_service.py | RAG retrieval | Optional |
