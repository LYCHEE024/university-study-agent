import sys
sys.path.insert(0, '/Users/yuzhe/Desktop/university-study-agent/backend')

from generate_bilingual_version import generate_bilingual_comprehensive

# Test with the Lecture 4 PDF
generate_bilingual_comprehensive(
    upload_id="test-lecture4",
    subject=None,  # Auto-detect
    week_number=4
)
