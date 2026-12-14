"""
Quick test for individual Learning Magic phases
"""
import sys
from pathlib import Path
import json

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.deepseek_service import DeepSeekService
from app.services.knowledge_extractor import KnowledgeExtractor
from app.services.vector_service import VectorService
from app.services.rag_service import RAGService
from app.services.learning_magic_generator import LearningMagicGenerator

print("=" * 70)
print("Testing Individual Learning Magic Phases")
print("=" * 70)
print()

# Load PPT data
ppt_file = "~/Desktop/PF_Bonds_extracted.json"
ppt_path = Path(ppt_file).expanduser()

with open(ppt_path, 'r') as f:
    ppt_data = json.load(f)

slides = ppt_data['text']['slides'][:10]  # Use first 10 slides

# Extract knowledge points
print("Extracting knowledge points...")
extractor = KnowledgeExtractor()
knowledge_points = extractor.extract_from_slides(
    slides=slides,
    ppt_metadata={"subject": "Finance 101", "week": "Week 1", "topic": "Bonds"}
)
print(f"✅ Extracted {len(knowledge_points)} knowledge points\n")

# Initialize services
print("Initializing services...")
deepseek = DeepSeekService()
vector_service = VectorService(
    persist_directory="./vector-db/test_lm",
    collection_name="test_learning_magic"
)
rag_service = RAGService(vector_service)
lm_generator = LearningMagicGenerator(deepseek_service=deepseek, rag_service=rag_service)
print("✅ Services initialized\n")

# Test Phase 2 (the one that failed)
print("=" * 70)
print("Testing Phase 2: Introduce New Concepts")
print("=" * 70)
print("(This may take up to 2 minutes with increased timeout)")
print()

try:
    phase2 = lm_generator.generate_phase2_introduce_concepts(
        knowledge_points=knowledge_points,
        week_slides=slides,
        subject="Finance 101: Bonds",
        student_level="intermediate",
        language="en"
    )

    print("✅ Phase 2 Generated Successfully!\n")
    print("─" * 70)
    print(f"Title: {phase2['title']}")
    print(f"Description: {phase2['description']}")
    print(f"Concepts Covered: {phase2['concepts_covered']}")
    print("─" * 70)
    print(phase2['content'][:500] + "...")
    print("─" * 70)
    print()

    # Save
    output_file = Path("./learning_magic_phase2_sample.json")
    with open(output_file, 'w') as f:
        json.dump(phase2, f, indent=2)
    print(f"💾 Saved to: {output_file}\n")

    print("✅ Phase 2 test complete!")

except Exception as e:
    print(f"❌ Error: {str(e)}")
    import traceback
    traceback.print_exc()
