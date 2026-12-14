"""
Show what content gets filtered vs kept by ContentClassifier
"""
import json
import sys
sys.path.insert(0, '/Users/yuzhe/Desktop/university-study-agent/backend')

from app.services.content_classifier import ContentClassifier
from app.services.ppt_processor import PPTProcessor

# Load the processed PPT data
upload_id = "8d7c3e14-f7f2-4bac-9560-afdf72e19152"
processed_file = f"data/processed/{upload_id}.json"

print("=" * 80)
print("CONTENT FILTERING ANALYSIS")
print("=" * 80)
print()

with open(processed_file, 'r') as f:
    processed_data = json.load(f)

classifier = ContentClassifier()

total_pages = len(processed_data['pages'])
pages_with_academic_content = 0
pages_skipped = 0
total_blocks_filtered = 0
total_blocks_kept = 0

print(f"Analyzing {total_pages} pages...\n")

for page in processed_data['pages'][:10]:  # Show first 10 pages
    page_num = page['page_number']
    blocks = page['content_blocks']
    
    print(f"\n{'='*80}")
    print(f"PAGE {page_num}")
    print('='*80)
    
    # Classify all blocks
    classified_blocks = classifier.classify_content_blocks(blocks, page_number=page_num)
    
    # Separate academic vs metadata
    academic_blocks = [b for b in classified_blocks if b['needs_explanation']]
    metadata_blocks = [b for b in classified_blocks if not b['needs_explanation']]
    
    print(f"\n📊 SUMMARY:")
    print(f"  Total blocks: {len(blocks)}")
    print(f"  ✅ Academic blocks (KEPT): {len(academic_blocks)}")
    print(f"  ❌ Metadata blocks (FILTERED): {len(metadata_blocks)}")
    
    if not academic_blocks:
        print(f"\n  ⚠️  WARNING: This page would be SKIPPED (zero academic content)")
        pages_skipped += 1
    else:
        pages_with_academic_content += 1
    
    total_blocks_filtered += len(metadata_blocks)
    total_blocks_kept += len(academic_blocks)
    
    # Show filtered blocks
    if metadata_blocks:
        print(f"\n  ❌ FILTERED BLOCKS (will NOT be explained):")
        for i, block in enumerate(metadata_blocks[:3], 1):  # Show first 3
            text = block.get('text', '')[:100]
            reason = block.get('classification_reason', 'Unknown')
            print(f"    {i}. [{block['type']}] {text}...")
            print(f"       Reason: {reason}")
        if len(metadata_blocks) > 3:
            print(f"    ... and {len(metadata_blocks) - 3} more filtered blocks")
    
    # Show kept blocks
    if academic_blocks:
        print(f"\n  ✅ KEPT BLOCKS (will be explained):")
        for i, block in enumerate(academic_blocks[:3], 1):  # Show first 3
            text = block.get('text', '')[:100]
            reason = block.get('classification_reason', 'Unknown')
            print(f"    {i}. [{block['type']}] {text}...")
            print(f"       Reason: {reason}")
        if len(academic_blocks) > 3:
            print(f"    ... and {len(academic_blocks) - 3} more academic blocks")

print(f"\n\n{'='*80}")
print("OVERALL STATISTICS")
print('='*80)
print(f"Total pages analyzed: {min(10, total_pages)}")
print(f"Pages with academic content: {pages_with_academic_content}")
print(f"Pages that would be SKIPPED: {pages_skipped}")
print(f"Total blocks KEPT: {total_blocks_kept}")
print(f"Total blocks FILTERED: {total_blocks_filtered}")
print(f"Filter rate: {total_blocks_filtered / (total_blocks_kept + total_blocks_filtered) * 100:.1f}%")
print()
