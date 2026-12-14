"""
Test script for PPT Processor
Usage: python test_ppt_processor.py path/to/your/file.pptx
"""
import sys
from pathlib import Path
import json

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.ppt_processor import PPTProcessor
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


def test_ppt_processor(file_path: str):
    """
    Test PPT processor with a given file

    Args:
        file_path: Path to PPT file
    """
    print(f"\n{'='*60}")
    print(f"Testing PPT Processor")
    print(f"{'='*60}\n")

    # Check file exists
    path = Path(file_path)
    if not path.exists():
        print(f"❌ File not found: {file_path}")
        return

    if path.suffix.lower() not in ['.ppt', '.pptx']:
        print(f"❌ Invalid file type: {path.suffix}")
        print("   Expected: .ppt or .pptx")
        return

    print(f"📄 File: {path.name}")
    print(f"📊 Size: {path.stat().st_size / 1024:.2f} KB\n")

    # Initialize processor
    processor = PPTProcessor()

    try:
        # Process file
        print("🔄 Processing PPT file...\n")
        result = processor.process_file(str(path), extract_images=True)

        # Display results
        print(f"{'='*60}")
        print("📊 PROCESSING RESULTS")
        print(f"{'='*60}\n")

        # Summary
        summary = result['text']['summary']
        print(f"✅ Status: {result['status']}")
        print(f"🌐 Language: {result['language']}")
        print(f"📄 Total Slides: {summary['total_slides']}")
        print(f"📝 Total Text Length: {summary['total_text_length']} characters")
        print(f"🖼️  Total Images: {summary['total_images']}")
        print(f"📋 Slides with Titles: {summary['slides_with_titles']}")
        print(f"📝 Slides with Notes: {summary['slides_with_notes']}")

        # Example questions found
        questions = result.get('example_questions', [])
        if questions:
            print(f"\n❓ Found {len(questions)} potential example questions:")
            for i, q in enumerate(questions[:5], 1):  # Show first 5
                print(f"\n   {i}. Slide {q['slide_number']}: {q['context']}")
                print(f"      {q['question_text'][:100]}...")

        # Slide details
        print(f"\n{'='*60}")
        print("📋 SLIDE DETAILS")
        print(f"{'='*60}\n")

        for slide in result['text']['slides'][:3]:  # Show first 3 slides
            print(f"Slide {slide['slide_number']}: {slide['title'] or '(No title)'}")
            print(f"  Content items: {len(slide['content'])}")
            print(f"  Images: {slide['image_count']}")
            print(f"  Has notes: {'Yes' if slide['notes'] else 'No'}")

            if slide['content']:
                print(f"  First content item:")
                first_item = slide['content'][0]
                preview = first_item['content'][:80]
                print(f"    Type: {first_item['type']}")
                print(f"    Preview: {preview}...")
            print()

        if len(result['text']['slides']) > 3:
            print(f"... and {len(result['text']['slides']) - 3} more slides\n")

        # Images extracted
        images = result.get('images', [])
        if images:
            print(f"{'='*60}")
            print(f"🖼️  EXTRACTED IMAGES ({len(images)})")
            print(f"{'='*60}\n")

            for img in images[:5]:  # Show first 5
                print(f"  {img['filename']}")
                print(f"    Slide: {img['slide_number']}")
                print(f"    Format: {img['format']}")
                print(f"    Size: {img['size'] / 1024:.2f} KB")
                print(f"    Path: {img['path']}\n")

            if len(images) > 5:
                print(f"  ... and {len(images) - 5} more images\n")

        # Save detailed output
        output_file = path.parent / f"{path.stem}_extracted.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"{'='*60}")
        print(f"💾 Detailed results saved to: {output_file}")
        print(f"{'='*60}\n")

        print("✅ Processing completed successfully!\n")

    except Exception as e:
        print(f"\n❌ Error processing file:")
        print(f"   {str(e)}\n")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("\n📚 PPT Processor Test Script")
        print("\nUsage:")
        print("  python test_ppt_processor.py path/to/your/file.pptx")
        print("\nExample:")
        print("  python test_ppt_processor.py ~/Desktop/lecture1.pptx")
        print()
    else:
        test_ppt_processor(sys.argv[1])
