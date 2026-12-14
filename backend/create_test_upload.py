import sys
sys.path.insert(0, '/Users/yuzhe/Desktop/university-study-agent/backend')

from app.db.base import SessionLocal
from app.db.models import UploadedFile
from datetime import datetime

db = SessionLocal()

# Create upload record
upload = UploadedFile(
    upload_id="test-lecture4",
    filename="Lecture 4.pdf",
    file_path="data/uploads/test-lecture4.pdf",
    file_type="pdf",
    status="completed",
    uploaded_at=datetime.utcnow(),
    processed_at=datetime.utcnow()
)

db.add(upload)
db.commit()
db.close()

print("✅ Upload record created")
