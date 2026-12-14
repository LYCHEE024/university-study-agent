"""
Test OCR Service - Extract text from images
"""
import sys
from pathlib import Path
import json

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ocr_service import OCRService

print("=" * 70)
print("Testing OCR Service")
print("=" * 70)
print()

# Initialize OCR service
print("Initializing OCR service...")
ocr = OCRService()

# Check Tesseract installation
print("Checking Tesseract installation...")
if ocr.check_tesseract_installed():
    print("✅ Tesseract is installed and working")
else:
    print("❌ Tesseract not found. Please install it first.")
    sys.exit(1)

# Get available languages
print("\nAvailable languages:")
langs = ocr.get_available_languages()
for lang in langs:
    print(f"  - {lang}")

# Find test images
print("\n" + "=" * 70)
print("Looking for test images...")
print("=" * 70)

# Check if extracted images exist
image_dir = Path("~/Desktop/PF_Bonds_extracted_images").expanduser()
if not image_dir.exists():
    print(f"\n⚠️  No extracted images found at {image_dir}")
    print("Please run test_ppt_processor.py first to extract images.")

    # Try the other PPT file
    image_dir2 = Path("/Users/yuzhe/Desktop/sun/课件 2/extracted_images")
    if image_dir2.exists():
        image_dir = image_dir2
        print(f"Found images at: {image_dir}")
    else:
        print("\nNo test images available. Exiting.")
        sys.exit(1)

# Get all image files
image_files = list(image_dir.glob("*.png")) + list(image_dir.glob("*.jpg")) + list(image_dir.glob("*.jpeg"))

if not image_files:
    print(f"No images found in {image_dir}")
    sys.exit(1)

print(f"\nFound {len(image_files)} images")

# Test on first 3 images
test_images = image_files[:min(3, len(image_files))]

print("\n" + "=" * 70)
print(f"Testing OCR on {len(test_images)} images")
print("=" * 70)

results = []

for i, img_path in enumerate(test_images, 1):
    print(f"\n--- Image {i}: {img_path.name} ---")

    # Extract text with preprocessing
    result = ocr.extract_text(
        str(img_path),
        language='mixed',  # Support both English and Chinese
        preprocess=True,
        get_confidence=True
    )

    results.append({
        "filename": img_path.name,
        "text": result['text'],
        "confidence": result.get('confidence', 0),
        "word_count": result.get('word_count', 0)
    })

    print(f"Text extracted: {len(result['text'])} characters")
    if 'confidence' in result:
        print(f"Confidence: {result['confidence']:.1f}%")
    if 'word_count' in result:
        print(f"Words: {result['word_count']}")

    # Show preview of text
    text_preview = result['text'][:200].replace('\n', ' ')
    if len(result['text']) > 200:
        text_preview += "..."
    print(f"Preview: {text_preview}")

# Test batch extraction
print("\n" + "=" * 70)
print("Testing batch extraction on all images")
print("=" * 70)

batch_results = ocr.batch_extract(
    [str(p) for p in test_images],
    language='mixed',
    preprocess=True
)

print(f"\n✅ Batch extraction complete: {len(batch_results)} images processed")

# Calculate statistics
total_chars = sum(len(r['text']) for r in batch_results)
avg_confidence = sum(r.get('confidence', 0) for r in batch_results) / len(batch_results) if batch_results else 0

print(f"\nStatistics:")
print(f"  Total characters extracted: {total_chars}")
print(f"  Average confidence: {avg_confidence:.1f}%")
print(f"  Images with text: {sum(1 for r in batch_results if r['text'])}")

# Save results
output_file = Path("./ocr_test_results.json")
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(batch_results, f, indent=2, ensure_ascii=False)

print(f"\n💾 Results saved to: {output_file}")

# Show detailed result for first image
if batch_results:
    print("\n" + "=" * 70)
    print("Detailed result for first image:")
    print("=" * 70)
    print(f"File: {batch_results[0]['image_path']}")
    print(f"Confidence: {batch_results[0].get('confidence', 0):.1f}%")
    print(f"Text length: {len(batch_results[0]['text'])} characters")
    print("\nExtracted text:")
    print("-" * 70)
    print(batch_results[0]['text'])
    print("-" * 70)

print("\n✅ OCR testing complete!")
