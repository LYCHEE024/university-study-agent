# PDF Support Implementation Plan

## Current Limitation

The upload endpoint currently only accepts `.ppt` and `.pptx` files:

```python
# In app/api/endpoints/upload.py
if not file.filename.endswith(('.ppt', '.pptx')):
    raise HTTPException(
        status_code=400,
        detail="Invalid file type. Only .ppt and .pptx files are supported."
    )
```

## Goal

Enable the system to accept and process PDF files, extracting:
- Text content from each page
- Images embedded in the PDF
- OCR text from images within the PDF
- Maintain compatibility with existing PPT processing pipeline

## Implementation Plan

### Phase 1: Add PDF Processing Library (15 min)

**Install Dependencies:**
```bash
pip install PyPDF2 pdf2image pymupdf pillow
```

**Libraries:**
- `PyPDF2` - Basic PDF text extraction
- `pymupdf` (fitz) - Advanced PDF processing (text, images, metadata)
- `pdf2image` - Convert PDF pages to images for OCR
- `pillow` - Image processing (already installed)

### Phase 2: Create PDF Processor Service (30 min)

**File:** `app/services/pdf_processor.py`

**Features:**
- Extract text from each PDF page
- Extract embedded images
- Convert pages to images for OCR
- Maintain similar structure to PPT processor output

**Key Methods:**
```python
class PDFProcessor:
    def __init__(self, ocr_service=None):
        self.ocr_service = ocr_service
    
    def process_pdf(self, pdf_path: str) -> Dict:
        """
        Process PDF file and extract all content
        
        Returns:
        {
            'pages': [
                {
                    'page_number': 1,
                    'text': 'extracted text',
                    'images': [...],
                    'ocr_text': 'text from images'
                }
            ],
            'summary': {
                'total_pages': 10,
                'total_images': 5,
                'total_characters': 5000,
                'language': 'en'
            }
        }
        """
    
    def extract_text_from_page(self, page) -> str:
        """Extract text directly from PDF page"""
    
    def extract_images_from_page(self, page) -> List[Dict]:
        """Extract embedded images from page"""
    
    def page_to_image_for_ocr(self, page) -> Image:
        """Convert PDF page to image for OCR"""
```

### Phase 3: Update Upload Endpoint (20 min)

**Modify:** `app/api/endpoints/upload.py`

**Changes:**

1. **Update file validation:**
```python
# Accept both PPT and PDF files
if not file.filename.endswith(('.ppt', '.pptx', '.pdf')):
    raise HTTPException(
        status_code=400,
        detail="Invalid file type. Only .ppt, .pptx, and .pdf files are supported."
    )
```

2. **Update background processing function:**
```python
def process_uploaded_file(upload_id: str, file_path: str, filename: str):
    """Process uploaded file (PPT or PDF)"""
    
    # Determine file type
    file_extension = Path(filename).suffix.lower()
    
    # Initialize services
    ocr_service = OCRService()
    
    if file_extension in ['.ppt', '.pptx']:
        # Process as PowerPoint
        processor = PPTProcessor(ocr_service=ocr_service)
        result = processor.process_ppt(file_path)
        
    elif file_extension == '.pdf':
        # Process as PDF
        processor = PDFProcessor(ocr_service=ocr_service)
        result = processor.process_pdf(file_path)
    
    # Rest remains the same - update database with results
    ...
```

### Phase 4: Update Database Schema (10 min)

**Optional Enhancement:**

Add `file_type` column to `UploadedFile` model:

```python
# In app/db/models.py
class UploadedFile(Base):
    ...
    file_type = Column(String, nullable=True)  # 'ppt', 'pptx', 'pdf'
    ...
```

Run migration:
```bash
# For now, just recreate database
rm data/university_agent.db
python -m app.db.init_db
```

### Phase 5: Normalize Output Format (15 min)

**Goal:** Ensure PDF processor output matches PPT processor format

**Common Format:**
```python
{
    'slides': [  # or 'pages' - normalize to 'slides' for consistency
        {
            'slide_number': 1,  # page number for PDF
            'title': 'Page 1',
            'content': 'text content',
            'images': [
                {
                    'type': 'image',
                    'content': '[Image 1]',
                    'ocr_text': 'text from image'
                }
            ]
        }
    ],
    'summary': {
        'total_slides': 10,  # total pages for PDF
        'total_images': 5,
        'total_characters': 5000,
        'language': 'en'
    }
}
```

### Phase 6: Update Vector Database Integration (10 min)

**Ensure PDF content is indexed:**

The existing vector service should work with PDF content automatically since we're normalizing the output format. Each "page" becomes a "slide" in the vector database.

### Phase 7: Test PDF Upload (15 min)

**Test Cases:**

1. **Text-only PDF:**
   - Upload a simple text PDF
   - Verify text extraction
   - Test chat/search functionality

2. **PDF with images:**
   - Upload PDF with embedded images
   - Verify image extraction
   - Verify OCR on images

3. **Scanned PDF (image-based):**
   - Upload scanned document
   - Verify full-page OCR works
   - Check text extraction quality

4. **Large PDF:**
   - Upload 100+ page PDF
   - Monitor processing time
   - Verify memory usage

**Test Commands:**
```bash
# Upload PDF
curl -X POST "http://localhost:8001/api/upload/ppt" \
  -F "file=@test_document.pdf"

# Check status
curl "http://localhost:8001/api/upload/{upload_id}/status"

# Test chat
curl -X POST "http://localhost:8001/api/chat/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "upload_id": "your-upload-id",
    "question": "What is this document about?",
    "top_k": 3
  }'
```

## Implementation Timeline

| Phase | Task | Time | Total |
|-------|------|------|-------|
| 1 | Install PDF libraries | 15 min | 15 min |
| 2 | Create PDF processor service | 30 min | 45 min |
| 3 | Update upload endpoint | 20 min | 65 min |
| 4 | Update database schema | 10 min | 75 min |
| 5 | Normalize output format | 15 min | 90 min |
| 6 | Update vector DB integration | 10 min | 100 min |
| 7 | Testing and debugging | 15 min | 115 min |

**Total Estimated Time:** ~2 hours

## Technical Decisions

### PDF Library Choice: PyMuPDF (fitz)

**Why PyMuPDF:**
- ✅ Fast and efficient
- ✅ Extracts text with layout preservation
- ✅ Extracts images directly
- ✅ Good page-to-image conversion
- ✅ Handles complex PDFs well
- ✅ Active development

**Alternative Considered:**
- PyPDF2 - Good but limited features
- pdfplumber - Good for tables but slower

### OCR Strategy for PDFs

**Three-level approach:**

1. **Direct text extraction** (fast, accurate for text PDFs)
   - Use PyMuPDF to extract native text
   
2. **Embedded image OCR** (for diagrams, screenshots)
   - Extract images from PDF
   - Run OCR on each image
   
3. **Full-page OCR** (for scanned documents)
   - Convert entire page to image
   - Run OCR if text extraction yields < 50 characters

### Performance Considerations

**For large PDFs:**
- Process pages in chunks
- Add progress tracking
- Consider async processing for 50+ pages
- Cache extracted data

**Memory optimization:**
- Don't load entire PDF into memory
- Process page by page
- Release resources after each page

## API Changes

### Updated Endpoint Documentation

**POST /api/upload/ppt** → Rename conceptually to "documents"

```yaml
summary: Upload and process a document
description: |
  Upload PowerPoint or PDF files for processing.
  - Extracts text from all pages/slides
  - Extracts and OCRs images
  - Stores in vector database for search
  
Supported formats:
  - .ppt, .pptx (PowerPoint)
  - .pdf (Portable Document Format)
  
Processing:
  - Runs in background
  - Check status via /api/upload/{id}/status
```

## Backward Compatibility

✅ **No breaking changes** - existing PPT upload functionality remains unchanged
✅ **Same API interface** - PDF files use same endpoints
✅ **Same response format** - normalized output structure
✅ **Existing clients work** - no API contract changes

## Future Enhancements

**Phase 8 (Future):**
- Add support for Word documents (.doc, .docx)
- Add support for images (.jpg, .png) - single-page OCR
- Add support for plain text (.txt, .md)
- Add batch upload (multiple files at once)
- Add document conversion (PDF → PPT, etc.)

## Security Considerations

**File validation:**
- Verify file is actually a PDF (check magic bytes)
- Set maximum file size limit (e.g., 50 MB)
- Sanitize filenames
- Scan for malicious PDFs

**Code to add:**
```python
# Validate PDF file
import magic

def validate_pdf(file_path: str) -> bool:
    """Verify file is actually a PDF"""
    mime = magic.from_file(file_path, mime=True)
    return mime == 'application/pdf'

# Check file size
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

if file.size > MAX_FILE_SIZE:
    raise HTTPException(
        status_code=413,
        detail="File too large. Maximum size is 50 MB."
    )
```

## Next Steps

1. **Confirm plan** with user
2. **Install dependencies**
3. **Implement PDF processor**
4. **Update upload endpoint**
5. **Test with sample PDFs**
6. **Deploy and monitor**

---

**Ready to implement?** Let me know and I'll start building the PDF processor!
