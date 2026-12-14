# PDF Support Implementation Plan - Action Steps

## Goal
Enable PDF file uploads with text extraction, image extraction, and OCR support.

## Architecture Overview

```
User uploads PDF → Upload API validates → Background processing
                                                ↓
                   PDF Processor extracts: 1) Text from pages
                                          2) Images from PDF  
                                          3) OCR on images
                                                ↓
                   Normalized output (same as PPT) → Store in DB → Vector DB indexing
                                                ↓
                   Chat/Q&A, Learning Magic, Search all work automatically
```

## Step-by-Step Implementation

### Step 1: Install Dependencies (5 min)
**Action:**
```bash
pip install pymupdf PyPDF2
```

**Why these libraries:**
- `pymupdf` (fitz) - Best performance, extracts text + images
- `PyPDF2` - Backup for basic text extraction
- `pdf2image` - NOT needed initially (requires poppler, complex setup)

**Test installation:**
```python
import fitz  # PyMuPDF
import PyPDF2
```

---

### Step 2: Create PDF Processor Service (30 min)

**File:** `backend/app/services/pdf_processor.py`

**Class structure:**
```python
class PDFProcessor:
    def __init__(self, ocr_service=None):
        """Initialize with optional OCR service"""
        
    def process_pdf(self, pdf_path: str) -> Dict:
        """
        Main entry point - returns normalized format
        
        Returns same structure as PPTProcessor:
        {
            'slides': [  # 'pages' normalized to 'slides'
                {
                    'slide_number': 1,
                    'title': 'Page 1',
                    'content': [...],
                    'images': [...]
                }
            ],
            'summary': {
                'total_slides': N,
                'total_images': M,
                'total_characters': X
            }
        }
        """
    
    def extract_text_from_page(self, page) -> str:
        """Extract native text from PDF page"""
    
    def extract_images_from_page(self, page, page_num) -> List:
        """Extract embedded images and OCR them"""
    
    def detect_language(self, text: str) -> str:
        """Simple language detection"""
```

**Key implementation details:**
- Use `fitz.open()` to open PDF
- Iterate through `doc.pages()`
- Use `page.get_text()` for text extraction
- Use `page.get_images()` for image extraction
- Run OCR on each extracted image
- Build content items list matching PPT format

---

### Step 3: Update Upload Endpoint (15 min)

**File:** `backend/app/api/endpoints/upload.py`

**Changes needed:**

**3.1. Update file validation (line ~96):**
```python
# OLD:
if not file.filename.endswith(('.ppt', '.pptx')):
    raise HTTPException(...)

# NEW:
if not file.filename.endswith(('.ppt', '.pptx', '.pdf')):
    raise HTTPException(
        status_code=400,
        detail="Invalid file type. Only .ppt, .pptx, and .pdf files are supported."
    )
```

**3.2. Update process_ppt_file function (line ~28):**
```python
def process_ppt_file(upload_id: str, file_path: str, filename: str):
    """Background task to process PPT or PDF file"""
    from app.db.base import SessionLocal
    from app.services.pdf_processor import PDFProcessor  # ADD THIS
    db = SessionLocal()
    
    try:
        # ... existing code ...
        
        # Initialize services
        ocr_service = OCRService()
        
        # NEW: Detect file type and use appropriate processor
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension == '.pdf':
            processor = PDFProcessor(ocr_service=ocr_service)
            result = processor.process_pdf(file_path)
        else:
            processor = PPTProcessor(ocr_service=ocr_service)
            result = processor.process_ppt(file_path)
        
        # Rest remains the same...
        upload_record.status = "completed"
        upload_record.total_slides = result['summary']['total_slides']
        ...
```

**3.3. Rename function (optional but cleaner):**
```python
# Rename process_ppt_file → process_uploaded_file
# Update all references
```

---

### Step 4: Update Database Schema (10 min)

**File:** `backend/app/db/models.py`

**Add file_type column to UploadedFile:**
```python
class UploadedFile(Base):
    __tablename__ = "uploaded_files"
    
    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(String, unique=True, index=True, nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String, nullable=True)  # 'ppt', 'pptx', 'pdf'  ← ADD THIS
    status = Column(String, default="processing")
    ...
```

**Update processing to store file type:**
```python
# In upload.py, when creating upload_record:
upload_record = UploadedFile(
    upload_id=upload_id,
    filename=file.filename,
    file_path=str(file_path),
    file_type=Path(file.filename).suffix[1:],  # 'pdf' or 'pptx'  ← ADD THIS
    status="processing",
    uploaded_at=datetime.utcnow()
)
```

**Recreate database:**
```bash
cd backend
rm data/university_agent.db
source venv/bin/activate
python -m app.db.init_db
```

---

### Step 5: Test Implementation (20 min)

**5.1. Test with simple text PDF:**
```bash
# Start server (in one terminal)
cd backend
source venv/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload

# Upload PDF (in another terminal)
curl -X POST "http://localhost:8001/api/upload/ppt" \
  -F "file=@test.pdf"
  
# Save the upload_id from response

# Check status
curl "http://localhost:8001/api/upload/{upload_id}/status"
```

**5.2. Verify data extracted correctly:**
- Check database: `sqlite3 data/university_agent.db`
- Query: `SELECT * FROM uploaded_files WHERE upload_id='...';`
- Verify: total_slides (pages), total_characters, file_type='pdf'

**5.3. Test chat functionality:**
```bash
curl -X POST "http://localhost:8001/api/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "upload_id": "your-upload-id",
    "question": "What is this document about?",
    "top_k": 3
  }'
```

**5.4. Expected results:**
- PDF processes successfully
- Text extracted from pages
- Images extracted and OCRed
- Chat returns relevant answers
- Sources cite page numbers

---

## Implementation Order

```
1. Install dependencies (5 min)
   ↓
2. Create PDFProcessor class (30 min)
   ↓
3. Update upload endpoint (15 min)
   ↓
4. Update database schema (10 min)
   ↓
5. Test with sample PDF (20 min)
   ↓
TOTAL: ~80 minutes (1.5 hours)
```

## Success Criteria

✅ User can upload PDF files via API  
✅ System extracts text from all pages  
✅ System extracts and OCRs images in PDF  
✅ Extracted content searchable via chat  
✅ No breaking changes to existing PPT functionality  
✅ Database stores file_type for tracking  

## Rollback Plan

If issues arise:
1. Revert upload.py changes (remove PDF support)
2. Keep PDFProcessor code (for future use)
3. Restore database schema (remove file_type column)

## Edge Cases to Handle

1. **Empty PDF** - Return error gracefully
2. **Password-protected PDF** - Return helpful error message
3. **Corrupted PDF** - Catch and log exception
4. **Huge PDF (1000+ pages)** - May timeout, add progress tracking later
5. **Scanned PDF (image-only)** - OCR will handle this

## Future Enhancements (Not in this phase)

- Support for Word documents (.docx)
- Support for images (.jpg, .png) 
- Batch upload (multiple files)
- Real-time progress updates via WebSocket
- PDF → PPT conversion
- Extract tables from PDF

---

## Ready to Implement?

1. Review this plan
2. Confirm approach
3. Start with Step 1: Install dependencies
4. Build PDFProcessor step by step
5. Test thoroughly

Let's build! 🚀
