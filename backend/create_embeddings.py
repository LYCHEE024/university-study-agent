"""Create vector embeddings for an existing document"""
import json
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService

# Initialize services
vector_service = VectorService()
rag_service = RAGService(vector_service)

# Document to process
DOC_ID = "bilingual-comp-45a6bac2"
UPLOAD_ID = "45a6bac2-f964-4d05-b688-b77d8486700c"
JSON_PATH = f"data/comprehensive_learning/{DOC_ID}.json"

print(f"Creating embeddings for {DOC_ID}...")

# Load document
with open(JSON_PATH, 'r', encoding='utf-8') as f:
    doc_data = json.load(f)

print(f"Loaded document with {len(doc_data.get('pages', []))} pages")

# Create embeddings for each page
for page in doc_data.get('pages', []):
    page_num = page.get('page_number')
    content = page.get('content', '')

    if content:
        print(f"Processing page {page_num}...")
        # Add to vector database
        vector_service.add_slide(
            slide_id=f"{DOC_ID}_page_{page_num}",
            text=content,
            metadata={
                "doc_id": DOC_ID,
                "upload_id": UPLOAD_ID,
                "page_number": page_num,
                "slide_number": page_num
            }
        )

print(f"✅ Successfully created embeddings for {DOC_ID}")
