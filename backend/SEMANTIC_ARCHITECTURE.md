# Semantic Understanding System - Architecture Overview

## What We Built

A **semantic relationship detection system** that understands which pages are connected through:
- Shared numbers (e.g., $1,850,000 appears on pages 25 & 32)
- Figure/table references (e.g., "see Figure 2.5")
- Cross-page references (e.g., "as shown on page X")
- Topic clustering (pages discussing the same concept)

## Key Components

### 1. SemanticRelationshipDetector (`semantic_relationship_detector.py`)
- **Analyzes entire document** before generation starts
- **Detects relationships** between pages:
  - Shared significant numbers
  - Figure/table references
  - Explicit cross-references
  - Topic clusters (connected components)
- **Returns relationship graph** with all connections

### 2. Smart Tranche Boundaries (Updated `TrancheOrchestrator`)
- No longer splits rigidly at page 30
- **Finds optimal split points** where:
  - Pages have minimal forward references
  - Not in middle of topic cluster
  - Natural semantic boundary exists
- **Adjusts boundaries** within ±5 pages of target to find best split

### 3. Semantic Context Windows (Next Step)
- For each page being explained:
  - Find semantically related pages
  - Provide targeted context from those pages
  - LLM automatically knows page 25 → page 32 connection

## How It Works

### Before (Case Study Detection):
```
1. Use keywords to find "case study"
2. Provide ALL pages 8-65 as context
3. Only works if PDF has "case study" keywords
```

### After (Semantic Understanding):
```
1. Analyze ALL pages for relationships
2. Find page 25 shares $1,850,000 with page 32
3. Provide page 32 context when explaining page 25
4. Works for ANY PDF, not just case studies
```

## Example: Page 25 & Page 32

### What System Detects:
```json
{
  "page_relationships": {
    "25": [32, 26, 27],  // Page 25 connected to pages 32, 26, 27
    "32": [25, 26, 27, 28]
  },
  "shared_numbers": {
    "$1,850,000": [25, 26, 32],
    "$525,000": [25, 32],
    "$645,000": [25, 32]
  },
  "shared_figures": {
    "Figure 2.5": [25, 32]  // Both reference Figure 2.5
  },
  "topic_clusters": [
    [25, 26, 27, 28, 29, 30, 31, 32]  // All part of same topic
  ]
}
```

### When Explaining Page 25:
```python
# Old way (case study only):
if page_in_case_study:
    context = "pages 8-65"  # All 57 pages

# New way (semantic relationships):
related_pages = get_related_pages(25)  # Returns: [26, 27, 32]
context = extract_context_from(related_pages)  # Only relevant pages

# Result:
# - LLM sees page 32's answer table
# - Knows to use $525,000 from table
# - Doesn't need "table priority rule"
```

## Benefits

### 1. Universal (Works for ANY PDF)
- No need for "case study" keywords
- Detects relationships automatically
- Works for textbooks, research papers, lecture slides

### 2. Smart Boundaries
- Doesn't split related pages across tranches
- Finds natural topic transitions
- Keeps connected content together

### 3. Targeted Context
- Only provides relevant context
- Reduces token usage
- More accurate explanations

### 4. Organic Connections
- LLM naturally understands relationships
- No rigid rules needed
- Context makes sense

## Integration Status

✅ **Completed**:
1. `SemanticRelationshipDetector` created
2. `TrancheOrchestrator` updated for smart boundaries
3. Relationship graph built during document analysis

⏳ **Next Steps**:
1. Update generators to use semantic context
2. Test with current PDF
3. Verify page 25 now references page 32 correctly

## Code Changes

### Files Modified:
1. **NEW**: `app/services/semantic_relationship_detector.py` (311 lines)
   - Detects all page relationships
   - Builds semantic graph
   - Finds smart split points

2. **MODIFIED**: `app/services/tranche_orchestrator.py`
   - Replaced case study detector with semantic detector
   - Implements smart boundary finding
   - Stores full relationship graph in tranches

### Files To Modify Next:
3. `app/services/comprehensive_generator_async.py`
   - Use semantic relationships instead of case studies
   - Provide targeted context based on relationships

4. `app/services/bilingual_generator_async.py`
   - Same changes as comprehensive generator
   - Inherit semantic context behavior

## Testing

Run semantic analysis on current PDF:
```bash
python -c "
from app.services.semantic_relationship_detector import SemanticRelationshipDetector
from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService

pdf_processor = PDFProcessor(OCRService())
data = pdf_processor.process_pdf_comprehensive('data/uploads/ad612f2d...pdf')

detector = SemanticRelationshipDetector()
relationships = detector.analyze_document(data)

print(f'Page 25 related to: {relationships[\"page_relationships\"].get(25, [])}')
print(f'Page 32 related to: {relationships[\"page_relationships\"].get(32, [])}')
"
```

Expected output:
```
Page 25 related to: [26, 27, 32]
Page 32 related to: [25, 26, 27, ...]
```

This confirms pages 25 and 32 are connected!
