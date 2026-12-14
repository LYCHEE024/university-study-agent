"""
Comprehensive PPT Text & Diagram Extraction with OCR
Extracts all text, images, and OCR text from diagrams
"""
import sys
from pathlib import Path
import json
from datetime import datetime

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ppt_processor import PPTProcessor
from app.services.ocr_service import OCRService

print("=" * 80)
print("COMPREHENSIVE PPT TEXT & DIAGRAM EXTRACTION")
print("=" * 80)
print()

# Get PPT file
ppt_file = "/Users/yuzhe/Desktop/sun/Finc7054/4. Big Data (2).pptx"
ppt_path = Path(ppt_file)

if not ppt_path.exists():
    print(f"❌ File not found: {ppt_file}")
    sys.exit(1)

print(f"📄 File: {ppt_path.name}")
print(f"📊 Size: {ppt_path.stat().st_size / 1024:.2f} KB")
print()

# Initialize services
print("🔧 Initializing OCR service...")
ocr_service = OCRService()

print("🔧 Initializing PPT processor with OCR...")
processor = PPTProcessor(ocr_service=ocr_service)

print()
print("=" * 80)
print("PROCESSING PPT WITH OCR")
print("=" * 80)
print()

# Process the PPT file
print("🔄 Extracting text and images...")
start_time = datetime.now()

result = processor.process_file(str(ppt_path), extract_images=True)

end_time = datetime.now()
processing_time = (end_time - start_time).total_seconds()

print(f"✅ Processing complete in {processing_time:.2f} seconds")
print()

# Display summary
print("=" * 80)
print("EXTRACTION SUMMARY")
print("=" * 80)
print()

text_data = result['text']
print(f"📄 Total Slides: {text_data['summary']['total_slides']}")
print(f"📝 Total Text Length: {text_data['summary']['total_text_length']} characters")
print(f"🖼️  Total Images: {text_data['summary']['total_images']}")
print(f"📋 Slides with Titles: {text_data['summary']['slides_with_titles']}")
print(f"📝 Slides with Notes: {text_data['summary']['slides_with_notes']}")
print(f"🌐 Language: {result['language']}")
print()

# Count OCR results
total_ocr_chars = 0
images_with_ocr = 0
ocr_details = []

for slide in text_data['slides']:
    for item in slide['content']:
        if item['type'] == 'image' and item.get('ocr_text'):
            images_with_ocr += 1
            total_ocr_chars += len(item['ocr_text'])
            ocr_details.append({
                'slide': slide['slide_number'],
                'slide_title': slide['title'],
                'ocr_text': item['ocr_text'],
                'text_length': len(item['ocr_text'])
            })

print(f"🔍 OCR Results:")
print(f"   Images processed: {text_data['summary']['total_images']}")
print(f"   Images with text: {images_with_ocr}")
print(f"   Total OCR text: {total_ocr_chars} characters")
print()

# Show detailed results for each slide
print("=" * 80)
print("DETAILED SLIDE-BY-SLIDE EXTRACTION")
print("=" * 80)
print()

for slide in text_data['slides'][:10]:  # Show first 10 slides in detail
    print(f"\n{'─' * 80}")
    print(f"Slide {slide['slide_number']}: {slide['title']}")
    print(f"{'─' * 80}")

    # Show text content
    text_items = [item for item in slide['content'] if item['type'] == 'text']
    if text_items:
        print(f"\n📝 Text Content ({len(text_items)} items):")
        for i, item in enumerate(text_items[:3], 1):  # Show first 3 text items
            preview = item['content'][:150].replace('\n', ' ')
            print(f"   {i}. {preview}{'...' if len(item['content']) > 150 else ''}")
        if len(text_items) > 3:
            print(f"   ... and {len(text_items) - 3} more text items")

    # Show image content
    image_items = [item for item in slide['content'] if item['type'] == 'image']
    if image_items:
        print(f"\n🖼️  Images ({len(image_items)} images):")
        for i, item in enumerate(image_items, 1):
            ocr_text = item.get('ocr_text', '')
            if ocr_text:
                preview = ocr_text[:100].replace('\n', ' ')
                print(f"   {i}. [Image with OCR text]: {preview}{'...' if len(ocr_text) > 100 else ''}")
                print(f"      ({len(ocr_text)} characters extracted)")
            else:
                print(f"   {i}. [Image - no text detected]")

    # Show table content
    table_items = [item for item in slide['content'] if item['type'] == 'table']
    if table_items:
        print(f"\n📊 Tables ({len(table_items)} tables):")
        for i, item in enumerate(table_items, 1):
            preview = item['content'][:100].replace('\n', ' | ')
            print(f"   {i}. {preview}...")

if len(text_data['slides']) > 10:
    print(f"\n... and {len(text_data['slides']) - 10} more slides")

# Show OCR-rich slides
if ocr_details:
    print("\n" + "=" * 80)
    print("DIAGRAMS WITH EXTRACTED TEXT (OCR)")
    print("=" * 80)
    print()

    for detail in ocr_details[:5]:  # Show first 5 OCR results
        print(f"\n{'─' * 80}")
        print(f"Slide {detail['slide']}: {detail['slide_title']}")
        print(f"{'─' * 80}")
        print(f"OCR Extracted Text ({detail['text_length']} characters):")
        print()
        print(detail['ocr_text'])
        print()

    if len(ocr_details) > 5:
        print(f"... and {len(ocr_details) - 5} more images with OCR text")

# Save complete results
output_file = ppt_path.parent / f"{ppt_path.stem}_complete_extraction.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(result, f, indent=2, ensure_ascii=False)

print("\n" + "=" * 80)
print("SAVED RESULTS")
print("=" * 80)
print()
print(f"💾 Complete extraction saved to:")
print(f"   {output_file}")
print()

# Create a readable text summary
text_output = ppt_path.parent / f"{ppt_path.stem}_readable_summary.txt"
with open(text_output, 'w', encoding='utf-8') as f:
    f.write("=" * 80 + "\n")
    f.write(f"PPT TEXT EXTRACTION: {ppt_path.name}\n")
    f.write("=" * 80 + "\n\n")

    for slide in text_data['slides']:
        f.write(f"\n{'=' * 80}\n")
        f.write(f"SLIDE {slide['slide_number']}: {slide['title']}\n")
        f.write(f"{'=' * 80}\n\n")

        # Write all text content
        for item in slide['content']:
            if item['type'] == 'text':
                f.write(item['content'] + "\n\n")
            elif item['type'] == 'image' and item.get('ocr_text'):
                f.write(f"[IMAGE WITH TEXT]:\n{item['ocr_text']}\n\n")
            elif item['type'] == 'table':
                f.write(f"[TABLE]:\n{item['content']}\n\n")

        if slide['notes']:
            f.write(f"\nNOTES:\n{slide['notes']}\n")

print(f"📄 Readable text summary saved to:")
print(f"   {text_output}")
print()

# Statistics
print("=" * 80)
print("EXTRACTION STATISTICS")
print("=" * 80)
print()
print(f"⏱️  Processing Time: {processing_time:.2f} seconds")
print(f"📄 Slides: {len(text_data['slides'])}")
print(f"📝 Text Items: {sum(len([i for i in s['content'] if i['type'] == 'text']) for s in text_data['slides'])}")
print(f"🖼️  Images: {text_data['summary']['total_images']}")
print(f"📊 Tables: {sum(len([i for i in s['content'] if i['type'] == 'table']) for s in text_data['slides'])}")
total_images = text_data['summary']['total_images']
ocr_rate = (100 * images_with_ocr / total_images) if total_images > 0 else 0
print(f"🔍 OCR Success Rate: {images_with_ocr}/{total_images} images ({ocr_rate:.1f}%)")
print(f"📏 Total Characters: {text_data['summary']['total_text_length'] + total_ocr_chars}")
print()

print("✅ Complete extraction finished!")
print()
print("You can now use this data for:")
print("  • Knowledge point extraction")
print("  • Vector database indexing")
print("  • Learning Magic generation")
print("  • RAG-enhanced Q&A")
print()
