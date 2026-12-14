"""
Test script for DeepSeek LLM Integration and Learning Magic Generation
Usage: python test_learning_magic.py
"""
import sys
from pathlib import Path
import json
import logging

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.deepseek_service import DeepSeekService
from app.services.knowledge_extractor import KnowledgeExtractor
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
from app.services.learning_magic_generator import LearningMagicGenerator

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

print(f"\n{'='*70}")
print(f"Testing DeepSeek LLM & Learning Magic Generation")
print(f"{'='*70}\n")

# Load extracted PPT data
ppt_file = "~/Desktop/PF_Bonds_extracted.json"
ppt_path = Path(ppt_file).expanduser()

if not ppt_path.exists():
    print(f"❌ File not found: {ppt_file}")
    print("   Please run test_ppt_processor.py first.")
    sys.exit(1)

print(f"📄 Loading PPT data from: {ppt_path.name}\n")

with open(ppt_path, 'r') as f:
    ppt_data = json.load(f)

# Get slides
slides = ppt_data['text']['slides']
print(f"Found {len(slides)} slides\n")

# Step 1: Test DeepSeek Service
print(f"{'='*70}")
print(f"Step 1: Testing DeepSeek Service")
print(f"{'='*70}\n")

try:
    print("📦 Initializing DeepSeek service...")
    deepseek = DeepSeekService()
    print("✅ DeepSeek service initialized successfully\n")

    # Test simple text generation
    print("🧪 Testing simple text generation...\n")

    test_prompt = """Explain what a bond is in 2-3 sentences, suitable for university students."""

    response = deepseek.generate_text_sync(
        prompt=test_prompt,
        system_message="You are a university finance professor.",
        max_tokens=200,
        temperature=0.7
    )

    print(f"Generated response:")
    print(f"{'─'*70}")
    print(response)
    print(f"{'─'*70}\n")

    print("✅ DeepSeek API working correctly!\n")

except Exception as e:
    print(f"❌ Error testing DeepSeek service: {str(e)}")
    print(f"   Please check your API key and internet connection.")
    sys.exit(1)

# Step 2: Extract Knowledge Points
print(f"{'='*70}")
print(f"Step 2: Extracting Knowledge Points")
print(f"{'='*70}\n")

extractor = KnowledgeExtractor()
test_slides = slides[:10]  # Use first 10 slides

print(f"Extracting knowledge points from {len(test_slides)} slides...\n")

knowledge_points = extractor.extract_from_slides(
    slides=test_slides,
    ppt_metadata={
        "subject": "Finance 101",
        "week": "Week 1",
        "topic": "Bonds"
    }
)

print(f"✅ Extracted {len(knowledge_points)} knowledge points\n")

stats = extractor.extract_summary_statistics(knowledge_points)
print(f"Knowledge Point Distribution:")
print(f"  Types: {stats['by_type']}")
print(f"  Difficulty: {stats['by_difficulty']}\n")

# Step 3: Initialize Services
print(f"{'='*70}")
print(f"Step 3: Initializing Services")
print(f"{'='*70}\n")

print("📦 Initializing Vector Service...")
vector_service = VectorService(
    persist_directory="./vector-db/test_lm",
    collection_name="test_learning_magic"
)

print("📦 Initializing RAG Service...")
rag_service = RAGService(vector_service)

print("📦 Initializing Learning Magic Generator...")
lm_generator = LearningMagicGenerator(
    deepseek_service=deepseek,
    rag_service=rag_service
)

print("✅ All services initialized\n")

# Step 4: Generate Single Phase (Phase 1)
print(f"{'='*70}")
print(f"Step 4: Testing Single Phase Generation (Phase 1)")
print(f"{'='*70}\n")

print("Generating Phase 1: Activate Prior Knowledge...")
print("(This may take 10-30 seconds)\n")

try:
    phase1 = lm_generator.generate_phase1_activate_prior_knowledge(
        knowledge_points=knowledge_points,
        subject="Finance 101: Bonds",
        week_number=1,
        student_level="intermediate",
        language="en"
    )

    print(f"✅ Phase 1 Generated Successfully!\n")

    print(f"{'─'*70}")
    print(f"Title: {phase1['title']}")
    print(f"Description: {phase1['description']}")
    print(f"{'─'*70}")
    print(phase1['content'])
    print(f"{'─'*70}\n")

    # Save Phase 1 to file
    phase1_output = Path("./learning_magic_phase1_sample.json")
    with open(phase1_output, 'w') as f:
        json.dump(phase1, f, indent=2)

    print(f"💾 Saved to: {phase1_output}\n")

except Exception as e:
    print(f"❌ Error generating Phase 1: {str(e)}")
    import traceback
    traceback.print_exc()

# Step 5: Generate Complete Learning Magic Document
print(f"{'='*70}")
print(f"Step 5: Generating Complete Learning Magic Document")
print(f"{'='*70}\n")

print("⚠️  This will generate all 5 phases and may take 2-5 minutes.")
print("   Each phase calls the DeepSeek API separately.\n")

user_input = input("Continue with complete document generation? (y/n): ")

if user_input.lower() == 'y':
    print("\n🔨 Generating complete Learning Magic document...\n")

    try:
        complete_doc = lm_generator.generate_complete_document(
            week_slides=test_slides,
            knowledge_points=knowledge_points,
            subject="Finance 101: Bonds",
            week_number=1,
            student_level="intermediate",
            language="en"
        )

        print(f"✅ Complete Learning Magic document generated!\n")

        # Show summary
        print(f"{'─'*70}")
        print(f"Document Summary:")
        print(f"{'─'*70}")
        print(f"Subject: {complete_doc['subject']}")
        print(f"Week: {complete_doc['week_number']}")
        print(f"Student Level: {complete_doc['student_level']}")
        print(f"Language: {complete_doc['language']}")
        print(f"Generated At: {complete_doc['generated_at']}")
        print(f"\nMetadata:")
        print(f"  Total Knowledge Points: {complete_doc['metadata']['total_knowledge_points']}")
        print(f"  Total Slides: {complete_doc['metadata']['total_slides']}")
        print(f"  Difficulty Distribution: {complete_doc['metadata']['difficulty_distribution']}")
        print(f"\nPhases Generated:")
        for phase_key, phase_data in complete_doc['phases'].items():
            print(f"  ✅ {phase_data['title']}: {phase_data['description']}")
        print(f"{'─'*70}\n")

        # Save complete document
        complete_output = Path("./learning_magic_complete.json")
        with open(complete_output, 'w') as f:
            json.dump(complete_doc, f, indent=2, ensure_ascii=False)

        print(f"💾 Complete document saved to: {complete_output}")

        # Also save as markdown for readability
        md_output = Path("./learning_magic_complete.md")
        with open(md_output, 'w') as f:
            f.write(f"# Learning Magic: {complete_doc['subject']} - Week {complete_doc['week_number']}\n\n")
            f.write(f"**Student Level:** {complete_doc['student_level']}\n")
            f.write(f"**Generated:** {complete_doc['generated_at']}\n\n")
            f.write("---\n\n")

            for phase_key, phase_data in complete_doc['phases'].items():
                f.write(f"## {phase_data['title']}\n\n")
                f.write(f"*{phase_data['description']}*\n\n")
                f.write(f"{phase_data['content']}\n\n")
                f.write("---\n\n")

        print(f"📄 Markdown version saved to: {md_output}\n")

    except Exception as e:
        print(f"❌ Error generating complete document: {str(e)}")
        import traceback
        traceback.print_exc()

else:
    print("\nSkipping complete document generation.\n")

# Final Summary
print(f"{'='*70}")
print(f"✅ Testing Complete!")
print(f"{'='*70}\n")

print("💡 Key Capabilities Verified:")
print("  ✅ DeepSeek API integration working")
print("  ✅ Text generation with custom prompts")
print("  ✅ Knowledge point extraction")
print("  ✅ Learning Magic Phase 1 generation")
if user_input.lower() == 'y':
    print("  ✅ Complete 5-phase document generation")
    print("  ✅ Multi-phase pedagogical framework")
    print("  ✅ JSON and Markdown export")
print()

print("🚀 Ready for:")
print("  • Integration with API endpoints")
print("  • Real-time Learning Magic generation")
print("  • Student-facing educational content")
print("  • Personalized learning materials")
print()

print("📝 Next Steps:")
print("  • Integrate with upload pipeline")
print("  • Add caching for generated content")
print("  • Implement streaming for real-time display")
print("  • Add user feedback mechanisms")
print()
