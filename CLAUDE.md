1# Claude Instructions for University Study Agent

**Project Owner:** Yuzhe

## Project Overview

This is a bilingual comprehensive learning generation system (called "Magic Learning") that converts PPT/PDF lecture materials into detailed Chinese explanations with English technical terms for university students.

## Key Principles

1. **Universal Pipeline**: All PPT/PDF files use the SAME pipeline. Never write new code for different files.
2. **Product Mindset**: This is a production system. All changes must be universal and work for any subject.
3. **Use Existing Code**: Always use existing code and services. The process should be identical for all documents.
4. **No Token Waste**: Don't generate feedback that doesn't help with current progress.

## How to Generate Magic Learning (Step-by-Step)

## Generation Options

### Option 1: Bilingual Magic Learning (Chinese + English Terms)

**Use Case**: For Chinese-speaking students who need English technical terms

**Script**: `generate_bilingual_version.py`

**Command**:
```bash
venv/bin/python generate_bilingual_version.py
```

**Output Format**: Chinese explanations with English technical terms in parentheses
- Example: "净现值 (Net Present Value, NPV) 是指..."

**Output Files**:
```
data/comprehensive_learning/bilingual-comp-[UPLOAD_ID].json
data/comprehensive_learning/bilingual-comp-[UPLOAD_ID].md
data/comprehensive_learning/bilingual-comp-[UPLOAD_ID]_coverage.json
```

### Option 2: English Magic Learning (Pure English)

**Use Case**: For English-speaking students or international students

**Script**: `generate_english_version.py`

**Command**:
```bash
venv/bin/python generate_english_version.py
```

**Output Format**: Pure English explanations with no Chinese
- Example: "Net Present Value (NPV) is the difference between..."

**Output Files**:
```
data/comprehensive_learning/english-comp-[UPLOAD_ID].json
data/comprehensive_learning/english-comp-[UPLOAD_ID].md
data/comprehensive_learning/english-comp-[UPLOAD_ID]_coverage.json
```

### Configuration

Both scripts have hardcoded configuration at the bottom:
```python
if __name__ == "__main__":
    UPLOAD_ID = "ad612f2d-d206-4f62-9d23-4ebcb69dfb34"  # Lecture 2
    generate_[bilingual/english]_comprehensive(
        upload_id=UPLOAD_ID,
        subject=None,  # None = auto-extract from PDF
        week_number=2
    )
```

To generate for a different file, update the `UPLOAD_ID` and `week_number`.

## Complete Workflow: From Upload to Generation

### Prerequisites

Before generating magic learning, you need:
1. A PPT/PDF file uploaded to the system
2. The UPLOAD_ID for that file
3. The database must have the file record with status="completed"

### How to Get UPLOAD_ID

**Option A: Check existing uploads in database**
```python
# Run this in Python to see all uploads
from app.db.base import SessionLocal
from app.db.models import UploadedFile

db = SessionLocal()
uploads = db.query(UploadedFile).filter(UploadedFile.status == "completed").all()
for upload in uploads:
    print(f"ID: {upload.upload_id}, File: {upload.filename}, Status: {upload.status}")
db.close()
```

**Option B: Use the test file**
- Test UPLOAD_ID: `ad612f2d-d206-4f62-9d23-4ebcb69dfb34`
- File: Lecture 2.pdf (65 pages, Applied Corporate Finance)
- Location: `data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf`

### File Upload Process (if needed)

If you need to upload a new file:
1. File must be placed in `data/uploads/` directory
2. Database record must be created with status="completed"
3. The UPLOAD_ID is a UUID generated during upload

**Note**: The upload process is typically handled by the API server, not manually.

## Step-by-Step Generation Process

### Step 1: Verify You're in the Correct Directory

```bash
pwd
# Should output: /Users/yuzhe/Desktop/university-study-agent/backend
```

### Step 2: Run the Generation Script

**CRITICAL**: Always use the venv Python, not system Python!

```bash
venv/bin/python generate_bilingual_version.py
```

Run in background for long-running generation:

```bash
venv/bin/python generate_bilingual_version.py &
```

### Step 3: Monitor Progress

Check the generation progress:

```bash
tail -f /var/folders/j9/rc635byn2tn7ryh9z8p4b9mw0000gn/T/claude/-Users-yuzhe-Desktop-university-study-agent/tasks/[TASK_ID].output
```

Or check recent output:

```bash
tail -n 50 /var/folders/j9/rc635byn2tn7ryh9z8p4b9mw0000gn/T/claude/-Users-yuzhe-Desktop-university-study-agent/tasks/[TASK_ID].output
```

### Step 4: Expected Generation Time

- **Total time**: ~12-13 minutes (765 seconds)
- **Processing**: 65 pages in 4 tranches
- **Method**: Async parallel processing (10 pages at once)

### Step 5: Output Files Location

After successful generation, files are saved to:

```
data/comprehensive_learning/bilingual-comp-[UPLOAD_ID].json
data/comprehensive_learning/bilingual-comp-[UPLOAD_ID].md
data/comprehensive_learning/bilingual-comp-[UPLOAD_ID]_coverage.json
```

Example:
```
data/comprehensive_learning/bilingual-comp-ad612f2d.json
data/comprehensive_learning/bilingual-comp-ad612f2d.md
data/comprehensive_learning/bilingual-comp-ad612f2d_coverage.json
```

### Step 6: Verify Generation Succeeded

**Check for success message in output**:
```bash
tail -n 20 /var/folders/j9/rc635byn2tn7ryh9z8p4b9mw0000gn/T/claude/-Users-yuzhe-Desktop-university-study-agent/tasks/[TASK_ID].output
```

Look for:
```
✅ BILINGUAL COMPREHENSIVE LEARNING GENERATED SUCCESSFULLY!
================================================================================
📊 Statistics:
   - Total Pages: 65
   - Coverage: 22.6%
   - Generation Time: 765s (12.8 min)
```

**Check output files exist**:
```bash
ls -lh data/comprehensive_learning/bilingual-comp-ad612f2d.*
```

Should show 3 files (JSON, MD, coverage JSON).

**Open the markdown file**:
```bash
open data/comprehensive_learning/bilingual-comp-ad612f2d.md
# or
cat data/comprehensive_learning/bilingual-comp-ad612f2d.md | head -n 100
```

## Key Files and Their Purposes

### 1. Generation Script
- **File**: `generate_bilingual_version.py`
- **Purpose**: Main script to run bilingual generation
- **Configuration**: UPLOAD_ID and week_number are hardcoded at the bottom

### 2. Bilingual Generator (Async)
- **File**: `app/services/bilingual_generator_async.py`
- **Purpose**: Contains the massive prompt that controls LLM generation quality
- **Key Section**: `_build_page_explanation_prompt()` method (lines 24-424)

### 3. Comprehensive Generator (Async)
- **File**: `app/services/comprehensive_generator_async.py`
- **Purpose**: Handles async parallel processing and case study context extraction

### 4. Tranche Orchestrator
- **File**: `app/services/tranche_orchestrator.py`
- **Purpose**: Splits large documents into ~30-page tranches with semantic awareness

### 5. Semantic Relationship Detector
- **File**: `app/services/semantic_relationship_detector.py`
- **Purpose**: Analyzes documents to find semantic relationships between pages
- **Detects**: Shared numbers, figure references, cross-references, topic clusters

### 6. Comprehensive Generator (Base for English)
- **File**: `app/services/comprehensive_generator_async.py`
- **Purpose**: Base async generator used for English magic learning
- **Note**: English version uses the same generator as bilingual, just with language="en" parameter

## Recent Prompt Improvements

## Smart Tranche System (Semantic-Aware Processing)

### Overview

The system uses intelligent tranche splitting that keeps semantically related pages together, especially multi-page case studies.

### Page Labeling Strategy

**CRITICAL**: Before splitting into tranches, the system labels each page to understand its role:

**Page Types**:
1. **Question**: Pages that pose problems or questions
2. **Answer**: Pages that provide solutions or answers
3. **Explanation**: Pages that explain concepts, theories, or methods
4. **Metadata**: Title pages, table of contents, etc.

**How Labeling Works**:
```python
# LLM-based classification (one-time, ~22s for 65 pages)
# Each page is analyzed and labeled as: question, answer, or explanation
# This happens BEFORE tranche splitting
```

**Why Labeling Matters**:
- **Question-Answer Pairing**: If page 25 is labeled "question" and page 32 is "answer", they must stay in the same tranche
- **Explanation Continuity**: Multi-page explanations are kept together
- **Context Preservation**: The system knows which pages depend on each other

### How It Works

1. **Semantic Analysis** (before splitting):
   - Analyzes all 65 pages for relationships
   - Detects shared numbers between pages
   - Finds figure references (e.g., "see Figure 2.5")
   - Identifies topic clusters (pages that belong together)

2. **Cluster Detection**:
   - Finds multi-page case studies
   - Example: Pages 25-37 form a case study about "Sour Cactus Tequila"
   - Example: Pages 32-48 contain connected figures (Figure 2.5, 2.6, etc.)
   - Example: Pages 59-63 form a case study about "Valuing Fortescue Metals"

3. **Cluster-Aware Tranche Building**:
   - Target: ~30 pages per tranche
   - Rule: NEVER split a cluster across tranches
   - Keeps entire case studies in the same tranche
   - Ensures LLM has full context for connected content

### Example Tranche Structure

For a 65-page document:
```
Tranche 1: Pages 1-24 (24 pages)
  - No clusters, general content

Tranche 2: Pages 25-54 (30 pages)
  - Cluster 1: Pages 25-37 (Sour Cactus case study)
  - Cluster 2: Pages 32-48 (Figure 2.5, 2.6 series)
  - Keeps both clusters intact

Tranche 3: Pages 55-58 (4 pages)
  - Transition pages

Tranche 4: Pages 59-65 (7 pages)
  - Cluster 3: Pages 59-63 (Fortescue Metals case study)
```

### Why This Matters

- **Context Preservation**: LLM sees all related pages together
- **No Split Case Studies**: Multi-page examples stay connected
- **Better Quality**: LLM can reference earlier pages in the same case study
- **Prevents Confusion**: Figures and tables are explained with full context

### Case Study Context Extraction

When generating a page that's part of a case study:
- LLM receives full context from ALL pages in the case study
- Example: When generating page 32, LLM sees pages 25-37
- This allows understanding of the complete narrative
- BUT: Must not forward-reference numbers from future pages

## Recent Prompt Improvements

### 1. Number Tracing and Calculation Logic (数字溯源与计算逻辑)

**Location**: `bilingual_generator_async.py` lines 313-376

**Purpose**: Eliminates uncertain tone and assumption logic by requiring LLM to:
1. Look at ACTUAL numbers in figures/tables first (from OCR/markdown data)
2. Trace the source of every number before explaining it
3. Understand the calculation logic (formula, inputs, steps, meaning)
4. Only explain after fully understanding
5. Show complete derivation process

**Critical Rules**:
- ❌ NO assumption logic: Don't say "图2.5的收入行应为$X" (Figure 2.5 should show $X)
- ✅ Fact-based: Say "图2.5显示收入为$X" (Figure 2.5 shows revenue of $X)
- ❌ NO uncertain language: "要么是...", "可能是...", "或者是...", "它可能代表...", "这可能是..."
- ❌ NO guessing calculations: "例如，它可能是 $X × Y = $Z"
- ✅ Definitive explanations: "根据第X页，$55,900的计算方式是..."
- ✅ Show step-by-step calculations with actual page references
- ✅ Use only actual numbers from PPT/PDF

**When encountering an unfamiliar number**:
1. Search current page's tables/figures for the number
2. Search all case study context pages for the number
3. Find the page that explicitly explains the calculation
4. State definitively with page reference
5. Never guess or use uncertain language

**Correct Workflow**:
1. Check the figure/table's OCR text or markdown data
2. Identify the actual numbers present
3. Explain where those actual numbers come from
4. Do NOT add, modify, or "correct" numbers

### 2. Universal Language

**Changes Made**:
- "财务上" → "学科上" (from "in finance" to "in the subject")
- "案例研究上下文" → "上下文信息" (from "case study context" to "context information")

**Purpose**: Make the prompt work for ANY subject (physics, chemistry, economics, etc.), not just finance.

### 3. No Forward-Referencing (ZERO TOLERANCE)

**Location**: `bilingual_generator_async.py` lines 295-311 (main prompt) + lines 107-120 (case study section)

**Rule**: When explaining page N, ONLY use numbers from page N and earlier pages. Never use numbers from page N+1 or later.

**Critical Issue Found**: In previous generations, when explaining Figure 2.5 (page 32), the LLM mentioned page 33 and used the $1,650,000 adjusted number, which should only appear in Figure 2.6 (page 34).

**Solution**: Added "绝对禁止前向引用 - ZERO TOLERANCE" section with:
- Explicit rules using page number variables
- Specific example showing the exact error
- Emphasis: "你在写教材，不是在做完整的案例分析" (you're writing a textbook, not doing a complete case analysis)

**Example**:
- ❌ Wrong: "根据第25页，收入为$1,850,000。然而，第33页提到侵蚀效应$200,000，所以调整后收入为$1,650,000"
- ✅ Correct: "根据第25页，新产品的年销售额为$1,850,000。图2.5显示了基于这个收入的初步分析"

### 4. Accurate and Educational Analogies (准确且有教育意义的类比)

**Location**: `bilingual_generator_async.py` lines 166-186

**Problem**: LLM was generating far-fetched analogies that confused students rather than helping them understand. Example: "投资组合回报就像班级平均成绩，每个学生的分数按作业权重加权" - this mixes two different concepts (individual student grades vs assignment weights) and doesn't map correctly to portfolio returns.

**Solution**: Added explicit guidance on what makes a GOOD analogy:

**Good Analogy Characteristics**:
- **Structure mapping accuracy**: The analogy's structure must perfectly correspond to the financial concept's structure
- **Helps understand core logic**: Should reveal the essence of the concept, not just surface similarity
- **Can be extended**: Students can use the analogy to reason about deeper understanding

**Avoid These Analogies**:
- **Far-fetched**: Surface similarity but logic doesn't correspond (e.g., "student grades weighted" for "portfolio returns")
- **Concept confusion**: Mixing two different concepts together
- **Over-simplified**: Loses key features of the concept

**Correct Example**:
- Portfolio expected return → "就像你的收入来源：工资占70%月入$5000，副业占30%月入$3000，总期望收入 = 0.7×$5000 + 0.3×$3000 = $4400。投资组合也是这样：每个资产按其占比贡献回报。"
  - This correctly maps: income sources = assets, income percentages = portfolio weights, total expected income = portfolio expected return

**Wrong Example (FORBIDDEN)**:
- ❌ "投资组合回报就像班级平均成绩，每个学生的分数按作业权重加权" - This confuses two concepts (student individual grades vs assignment weights), logic doesn't correspond

**Checklist Added**:
- □ 我的类比是否结构映射准确，帮助学生理解核心逻辑，而不是牵强附会？
- □ 我是否避免了混淆概念的类比（如"学生成绩加权"类比"投资组合回报"）？

## Common Issues and Solutions

### Issue 1: ModuleNotFoundError

**Symptom**: `ModuleNotFoundError: No module named 'sentence_transformers'` or similar

**Cause**: Using system Python instead of venv Python

**Solution**: Always use `venv/bin/python` instead of just `python`

### Issue 2: Generation Fails with Import Errors

**Symptom**: Script fails immediately with import errors

**Cause**: Not in the correct directory or venv not activated

**Solution**:
1. Verify you're in `/Users/yuzhe/Desktop/university-study-agent/backend`
2. Use `venv/bin/python generate_bilingual_version.py`

### Issue 3: Dependencies Missing

**Symptom**: Multiple ModuleNotFoundError for different packages

**Cause**: Virtual environment not properly set up

**Solution**: The venv should already have all dependencies. If not, check with the user before installing anything.

## Quality Checks After Generation

### 1. Check for Uncertain Tone

Search the generated markdown for uncertain phrases:
```bash
grep -n "要么是\|可能是\|或者是" data/comprehensive_learning/bilingual-comp-*.md
```

Should return NO results.

### 2. Check for Forward-Referencing

Manually review figures and tables to ensure numbers are explained using only current and previous page data.

### 3. Check Coverage

Look at the coverage report:
```bash
cat data/comprehensive_learning/bilingual-comp-*_coverage.json
```

Target: >20% coverage (current: ~22-24%)

## Important Notes

1. **Never modify the generation pipeline for specific files** - all changes must be universal
2. **Always use venv Python** - `venv/bin/python`, not `python`
3. **Generation takes ~12-13 minutes** - be patient
4. **The prompt is the key** - most quality issues are fixed by improving the prompt in `bilingual_generator_async.py`
5. **Test with the same file** - use `ad612f2d-d206-4f62-9d23-4ebcb69dfb34` (Lecture 2) for testing

## Next Steps After Generation

1. Open the generated markdown file
2. Check specific pages that had issues before (e.g., page 32 for Figure 2.5)
3. Verify numbers are explained with definitive sourcing
4. Verify no forward-referencing of numbers
5. Check that every row in tables is explained
