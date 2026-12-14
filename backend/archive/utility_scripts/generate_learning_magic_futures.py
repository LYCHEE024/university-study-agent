"""
Generate Learning Magic for Futures Markets Presentation
"""
import sys
from pathlib import Path
import json
from datetime import datetime

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.deepseek_service import DeepSeekService
from app.services.knowledge_extractor import KnowledgeExtractor
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
from app.services.learning_magic_generator import LearningMagicGenerator
from app.services.ppt_processor import PPTProcessor
from app.services.ocr_service import OCRService

print("=" * 80)
print("GENERATING LEARNING MAGIC FOR FUTURES MARKETS")
print("=" * 80)
print()

# PPT file path
ppt_file = "/Users/yuzhe/Desktop/new/Lecture2-FuturesMarkets.pptx"
ppt_path = Path(ppt_file)

if not ppt_path.exists():
    print(f"❌ File not found: {ppt_file}")
    sys.exit(1)

print(f"📄 Processing PPT: {ppt_path.name}")
print()

# Step 1: Process PPT and Extract Text
print("=" * 80)
print("Step 1: Processing PPT and Extracting Text")
print("=" * 80)
print()

ocr_service = OCRService()
ppt_processor = PPTProcessor(ocr_service=ocr_service)

print(f"Extracting text and images from {ppt_path.name}...")
try:
    result = ppt_processor.process_ppt(str(ppt_path))
    slides = result['slides']
    print(f"✅ Extracted {len(slides)} slides")
    print(f"   Total images: {result['summary']['total_images']}")
    print(f"   Total characters: {result['summary']['total_characters']}")
    print()
except Exception as e:
    print(f"❌ Error processing PPT: {str(e)}")
    sys.exit(1)

# Step 2: Extract Knowledge Points
print("=" * 80)
print("Step 2: Extracting Knowledge Points")
print("=" * 80)
print()

extractor = KnowledgeExtractor()

print(f"Extracting knowledge points from {len(slides)} slides...")

knowledge_points = extractor.extract_from_slides(
    slides=slides,
    ppt_metadata={
        "subject": "Finance - Derivatives",
        "week": "Week 2",
        "topic": "Futures Markets and Contracts"
    }
)

print(f"✅ Extracted {len(knowledge_points)} knowledge points")
print()

# Show statistics
stats = extractor.extract_summary_statistics(knowledge_points)
print(f"Knowledge Point Distribution:")
print(f"  Types: {stats['by_type']}")
print(f"  Difficulty: {stats['by_difficulty']}")
print()

# Show sample knowledge points
print("Sample Knowledge Points:")
for i, kp in enumerate(knowledge_points[:5], 1):
    print(f"\n{i}. Type: {kp['type']} | Difficulty: {kp['difficulty']}")
    preview = kp['content'][:100].replace('\n', ' ')
    print(f"   Content: {preview}{'...' if len(kp['content']) > 100 else ''}")

print()

# Step 3: Initialize Services
print("=" * 80)
print("Step 3: Initializing Services")
print("=" * 80)
print()

print("📦 Initializing DeepSeek service...")
deepseek = DeepSeekService()

print("📦 Initializing Vector service...")
vector_service = VectorService(
    persist_directory="./vector-db/futures_markets",
    collection_name="futures_markets_learning_magic"
)

print("📦 Initializing RAG service...")
rag_service = RAGService(vector_service)

print("📦 Initializing Learning Magic generator...")
lm_generator = LearningMagicGenerator(
    deepseek_service=deepseek,
    rag_service=rag_service
)

print("✅ All services initialized")
print()

# Step 4: Generate Complete Learning Magic Document
print("=" * 80)
print("Step 4: Generating Complete Learning Magic Document")
print("=" * 80)
print()

print("⚠️  This will generate all 5 phases and may take 3-5 minutes.")
print("   Each phase calls the DeepSeek API separately.")
print()

user_input = input("Continue with Learning Magic generation? (y/n): ")

if user_input.lower() != 'y':
    print("\nGeneration cancelled.")
    sys.exit(0)

print("\n🔨 Generating complete Learning Magic document...")
print()

start_time = datetime.now()

try:
    complete_doc = lm_generator.generate_complete_document(
        week_slides=slides,
        knowledge_points=knowledge_points,
        subject="Futures Markets and Contracts",
        week_number=2,
        student_level="intermediate",
        language="en"
    )

    end_time = datetime.now()
    generation_time = (end_time - start_time).total_seconds()

    print(f"\n✅ Complete Learning Magic document generated in {generation_time:.1f} seconds!")
    print()

    # Display summary
    print("=" * 80)
    print("LEARNING MAGIC DOCUMENT SUMMARY")
    print("=" * 80)
    print()
    print(f"Subject: {complete_doc['subject']}")
    print(f"Week: {complete_doc['week_number']}")
    print(f"Student Level: {complete_doc['student_level']}")
    print(f"Language: {complete_doc['language']}")
    print(f"Generated At: {complete_doc['generated_at']}")
    print()
    print(f"Metadata:")
    print(f"  Total Knowledge Points: {complete_doc['metadata']['total_knowledge_points']}")
    print(f"  Total Slides: {complete_doc['metadata']['total_slides']}")
    print(f"  Difficulty Distribution: {complete_doc['metadata']['difficulty_distribution']}")
    print()
    print(f"Phases Generated:")
    for phase_key, phase_data in complete_doc['phases'].items():
        print(f"  ✅ {phase_data['title']}")
        print(f"     {phase_data['description']}")
    print()

    # Save complete document
    output_dir = Path("/Users/yuzhe/Desktop/new")
    json_output = output_dir / "Futures_Markets_Learning_Magic.json"

    with open(json_output, 'w', encoding='utf-8') as f:
        json.dump(complete_doc, f, indent=2, ensure_ascii=False)

    print(f"💾 Complete document saved to:")
    print(f"   {json_output}")
    print()

    # Save as markdown for readability
    md_output = output_dir / "Futures_Markets_Learning_Magic.md"

    with open(md_output, 'w', encoding='utf-8') as f:
        f.write(f"# Learning Magic: {complete_doc['subject']} - Week {complete_doc['week_number']}\n\n")
        f.write(f"**Student Level:** {complete_doc['student_level']}\n")
        f.write(f"**Generated:** {complete_doc['generated_at']}\n")
        f.write(f"**Generation Time:** {generation_time:.1f} seconds\n\n")
        f.write("---\n\n")

        for phase_key, phase_data in complete_doc['phases'].items():
            f.write(f"## {phase_data['title']}\n\n")
            f.write(f"*{phase_data['description']}*\n\n")
            f.write(f"{phase_data['content']}\n\n")
            f.write("---\n\n")

    print(f"📄 Markdown version saved to:")
    print(f"   {md_output}")
    print()

    # Display preview of each phase
    print("=" * 80)
    print("LEARNING MAGIC PREVIEW")
    print("=" * 80)
    print()

    for phase_key, phase_data in complete_doc['phases'].items():
        print(f"\n{'─' * 80}")
        print(f"{phase_data['title']}")
        print(f"{'─' * 80}")

        # Show first 500 characters
        preview = phase_data['content'][:500].replace('\n\n', '\n')
        print(preview)
        if len(phase_data['content']) > 500:
            print("\n... (see full content in saved files)")
        print()

    # Statistics
    print("=" * 80)
    print("GENERATION STATISTICS")
    print("=" * 80)
    print()
    print(f"⏱️  Total Generation Time: {generation_time:.1f} seconds")
    print(f"📄 Knowledge Points Processed: {len(knowledge_points)}")
    print(f"📝 Slides Analyzed: {len(slides)}")
    print(f"📊 Total Phases: 5")

    total_content_length = sum(len(p['content']) for p in complete_doc['phases'].values())
    print(f"📏 Total Content Length: {total_content_length} characters")
    print(f"💰 Estimated API Cost: ~$0.002-0.003 USD")
    print()

    print("✅ Learning Magic generation complete!")
    print()
    print("You can now use this document for:")
    print("  • Student self-study materials")
    print("  • Pre-class preparation")
    print("  • Post-class review")
    print("  • Exam preparation")
    print("  • Personalized learning paths")
    print()

except Exception as e:
    print(f"\n❌ Error generating Learning Magic: {str(e)}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
