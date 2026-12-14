# Magic Learning Validation System - Implementation Plan

## Problem Statement

**Critical Issues Identified:**

1. **Assumption-Based Teaching (Document: cd6cccbd)**
   - Table 2.6 shows COGS = $995,000
   - Magic Learning assumes "COGS is 60% of sales" and calculates wrong number
   - Results in incorrect net profit calculations
   - Teaching wrong information to students

2. **OCR Failure Handling (Document: ad612f2d)**
   - OCR fails to capture table data
   - LLM makes up numbers to continue teaching
   - Completely fabricated information presented as fact

**Root Causes:**
- No validation of OCR quality
- No verification that LLM uses actual data vs assumptions
- No number accuracy checking
- No self-correction mechanism

---

## Solution Architecture: Multi-Layer Validation System

### Overview

Implement a **3-Layer Validation System** that acts as a "judger" to ensure:
1. OCR data is complete and accurate
2. LLM uses actual numbers, not assumptions
3. Generated content matches source material
4. Self-correction when errors detected

```
┌─────────────────────────────────────────────────────────────┐
│                    GENERATION PIPELINE                       │
│                                                              │
│  Upload → OCR → [LAYER 1] → LLM → [LAYER 2] → [LAYER 3]   │
│                  Validate    Gen    Validate    Correct     │
│                  OCR                Content     Errors       │
└─────────────────────────────────────────────────────────────┘
```

---

## Layer 1: OCR Quality Validation

### Purpose
Detect and flag pages where OCR failed to extract tables/numbers correctly

### Implementation

**File:** `app/services/ocr_quality_validator.py`

**Key Functions:**

1. **Table Detection Validation**
   ```python
   def validate_table_extraction(page_data: Dict) -> ValidationResult:
       """
       Check if tables were properly extracted

       Checks:
       - Table structure detected (rows/columns)
       - Numbers are readable (not garbled)
       - Cell alignment preserved
       - No missing cells in critical areas
       """
   ```

2. **Number Extraction Validation**
   ```python
   def validate_numbers_in_tables(page_data: Dict) -> List[str]:
       """
       Extract and validate all numbers from tables

       Returns:
       - List of all numbers found
       - Confidence scores for each number
       - Flags for suspicious patterns (e.g., "??", "###")
       """
   ```

3. **OCR Confidence Scoring**
   ```python
   def calculate_ocr_confidence(page_data: Dict) -> float:
       """
       Calculate overall OCR quality score (0-100)

       Factors:
       - Text clarity
       - Table structure integrity
       - Number readability
       - Character recognition confidence
       """
   ```

**Validation Rules:**
- If OCR confidence < 70%: Flag page for manual review
- If table structure broken: Re-run OCR with different settings
- If numbers unreadable: Mark page as "requires human verification"

**Output:**
```python
{
    "page_number": 32,
    "ocr_confidence": 85.5,
    "tables_detected": 2,
    "tables_validated": 2,
    "numbers_extracted": ["995000", "1850000", "855000"],
    "issues": [],
    "status": "PASS"
}
```

---

## Layer 2: Content Accuracy Validation

### Purpose
Verify that LLM-generated content uses actual data, not assumptions

### Implementation

**File:** `app/services/content_accuracy_validator.py`

**Key Functions:**

1. **Number Matching Validation**
   ```python
   def validate_numbers_match_source(
       generated_content: str,
       source_numbers: List[str],
       page_data: Dict
   ) -> ValidationResult:
       """
       Compare numbers in generated content vs source

       Checks:
       - All numbers in explanation exist in source
       - No fabricated numbers
       - Calculations use correct source values
       - No "assumed" or "estimated" numbers
       """
   ```

2. **Assumption Language Detection**
   ```python
   def detect_assumption_language(content: str) -> List[str]:
       """
       Detect phrases indicating assumptions

       Red flags:
       - "应该是" (should be)
       - "可能是" (might be)
       - "假设" (assume)
       - "大约" (approximately)
       - "估计" (estimate)
       - "要么是" (either is)
       - "或者是" (or is)
       """
   ```

3. **Calculation Verification**
   ```python
   def verify_calculations(
       content: str,
       source_data: Dict
   ) -> ValidationResult:
       """
       Verify all calculations in content

       Process:
       1. Extract all formulas from content
       2. Parse numbers used in calculations
       3. Verify numbers match source data
       4. Recalculate and compare results
       5. Flag discrepancies
       """
   ```

4. **Table Reference Validation**
   ```python
   def validate_table_references(
       content: str,
       page_data: Dict
   ) -> ValidationResult:
       """
       Ensure table references are accurate

       Checks:
       - "Table 2.6 shows X" → verify X is in Table 2.6
       - "Figure 2.5 displays Y" → verify Y is in Figure 2.5
       - Cross-reference accuracy
       """
   ```

**Validation Rules:**
- If assumption language detected: FAIL
- If numbers don't match source: FAIL
- If calculations incorrect: FAIL
- If table references wrong: FAIL

**Output:**
```python
{
    "page_number": 32,
    "validation_status": "FAIL",
    "errors": [
        {
            "type": "NUMBER_MISMATCH",
            "severity": "CRITICAL",
            "description": "Content states COGS = $1,110,000 (60% of sales), but Table 2.6 shows COGS = $995,000",
            "location": "line 45",
            "source_value": "995000",
            "generated_value": "1110000"
        },
        {
            "type": "ASSUMPTION_LANGUAGE",
            "severity": "HIGH",
            "description": "Found assumption phrase: '根据60%的比例计算'",
            "location": "line 43"
        }
    ],
    "numbers_validated": 15,
    "numbers_failed": 2
}
```

---

## Layer 3: Self-Correction System

### Purpose
Automatically fix errors detected in Layer 2

### Implementation

**File:** `app/services/self_correction_service.py`

**Key Functions:**

1. **Error Analysis**
   ```python
   def analyze_errors(validation_result: ValidationResult) -> CorrectionPlan:
       """
       Analyze validation errors and create correction plan

       Categorizes errors:
       - NUMBER_MISMATCH → Provide explicit table data
       - ASSUMPTION_LANGUAGE → Add strict "no assumption" prompt
       - CALCULATION_ERROR → Provide step-by-step calculation guide
       - TABLE_REFERENCE_ERROR → Provide correct table structure
       """
   ```

2. **Enhanced Prompt Generation**
   ```python
   def generate_correction_prompt(
       original_prompt: str,
       errors: List[ValidationError],
       source_data: Dict
   ) -> str:
       """
       Create enhanced prompt with explicit data

       Additions:
       - Explicit table data in structured format
       - Strict "NEVER assume" instructions
       - Specific numbers to use
       - Calculation verification requirements
       """
   ```

3. **Regeneration with Constraints**
   ```python
   async def regenerate_with_corrections(
       page_number: int,
       errors: List[ValidationError],
       source_data: Dict,
       max_attempts: int = 3
   ) -> str:
       """
       Regenerate content with corrections

       Process:
       1. Analyze errors
       2. Create enhanced prompt with explicit data
       3. Regenerate content
       4. Validate again (Layer 2)
       5. If still fails, try again (up to max_attempts)
       6. If all attempts fail, flag for human review
       """
   ```

**Enhanced Prompt Example:**

```python
CORRECTION_PROMPT_TEMPLATE = """
你之前的解释包含错误。请使用以下**实际数据**重新生成解释。

⚠️ CRITICAL RULES - ZERO TOLERANCE:
1. 只使用下面提供的实际数字，绝对不要假设、估计或计算新数字
2. 如果表格显示 COGS = $995,000，就使用 $995,000，不要用其他数字
3. 禁止使用任何假设性语言："应该是"、"可能是"、"假设"、"估计"、"大约"
4. 每个数字必须能在原始表格中找到

**Table 2.6 - Actual Data (USE THESE EXACT NUMBERS):**
| Item | Value |
|------|-------|
| Sales | $1,850,000 |
| COGS | $995,000 |  ← USE THIS NUMBER, NOT 60% of sales
| Gross Profit | $855,000 |
| Operating Expenses | $200,000 |
| Net Profit | $655,000 |

**Previous Errors Detected:**
- ❌ You calculated COGS as $1,110,000 (60% of sales)
- ✅ Correct value from Table 2.6: COGS = $995,000

**Your Task:**
Explain Table 2.6 using ONLY the numbers shown above. Do not calculate or assume any values.
"""
```

---

## Integration into Generation Pipeline

### Modified Generation Flow

**File:** `app/services/bilingual_generator_async.py`

**Changes:**

```python
async def generate_page_explanation_with_validation(
    self,
    page_number: int,
    page_data: Dict,
    context: Dict
) -> Dict:
    """
    Generate page explanation with 3-layer validation
    """

    # LAYER 1: Validate OCR Quality
    ocr_validation = await self.ocr_validator.validate_page(page_data)

    if ocr_validation.status == "FAIL":
        logger.warning(f"Page {page_number}: OCR quality issues detected")
        # Try to improve OCR or flag for review
        page_data = await self.improve_ocr_quality(page_data)

    # Extract source numbers for validation
    source_numbers = self.extract_numbers_from_source(page_data)

    # Generate explanation (existing logic)
    generated_content = await self.generate_explanation(
        page_number, page_data, context
    )

    # LAYER 2: Validate Content Accuracy
    content_validation = await self.content_validator.validate(
        generated_content,
        source_numbers,
        page_data
    )

    if content_validation.status == "FAIL":
        logger.warning(f"Page {page_number}: Content validation failed")

        # LAYER 3: Self-Correction
        corrected_content = await self.self_corrector.regenerate_with_corrections(
            page_number=page_number,
            errors=content_validation.errors,
            source_data=page_data,
            original_content=generated_content,
            max_attempts=3
        )

        # Validate corrected content
        final_validation = await self.content_validator.validate(
            corrected_content,
            source_numbers,
            page_data
        )

        if final_validation.status == "FAIL":
            # All attempts failed - flag for human review
            return {
                "content": corrected_content,
                "status": "REQUIRES_REVIEW",
                "validation_errors": final_validation.errors,
                "quality_score": 0
            }

        generated_content = corrected_content

    return {
        "content": generated_content,
        "status": "VALIDATED",
        "quality_score": content_validation.quality_score,
        "validation_report": content_validation
    }
```

---

## Quality Metrics and Reporting

### Validation Report Structure

**File:** `app/models/validation_report.py`

```python
class ValidationReport(BaseModel):
    """Comprehensive validation report for generated document"""

    doc_id: str
    total_pages: int

    # OCR Quality (Layer 1)
    ocr_quality_score: float  # 0-100
    pages_with_ocr_issues: List[int]
    tables_extracted: int
    tables_validated: int

    # Content Accuracy (Layer 2)
    content_accuracy_score: float  # 0-100
    pages_with_errors: List[int]
    total_errors: int
    error_breakdown: Dict[str, int]  # {error_type: count}

    # Self-Correction (Layer 3)
    pages_corrected: int
    correction_success_rate: float
    pages_requiring_review: List[int]

    # Overall Quality
    overall_quality_score: float  # 0-100
    status: str  # EXCELLENT, GOOD, ACCEPTABLE, REQUIRES_REVIEW

    # Detailed Issues
    critical_issues: List[ValidationError]
    warnings: List[ValidationWarning]
```

### Quality Thresholds

```python
QUALITY_THRESHOLDS = {
    "EXCELLENT": 95,    # No errors, perfect accuracy
    "GOOD": 85,         # Minor issues, acceptable
    "ACCEPTABLE": 70,   # Some issues, usable but needs review
    "REQUIRES_REVIEW": 0  # Critical errors, human review required
}
```

---

## Implementation Phases

### Phase 1: OCR Quality Validation (Week 1)

**Tasks:**
1. Create `ocr_quality_validator.py`
2. Implement table detection validation
3. Implement number extraction validation
4. Add OCR confidence scoring
5. Test with problematic documents

**Deliverables:**
- OCR validation service
- Quality metrics for each page
- Flagging system for poor OCR

### Phase 2: Content Accuracy Validation (Week 2)

**Tasks:**
1. Create `content_accuracy_validator.py`
2. Implement number matching validation
3. Implement assumption language detection
4. Implement calculation verification
5. Implement table reference validation
6. Test with documents cd6cccbd and ad612f2d

**Deliverables:**
- Content validation service
- Error detection and reporting
- Validation metrics

### Phase 3: Self-Correction System (Week 3)

**Tasks:**
1. Create `self_correction_service.py`
2. Implement error analysis
3. Implement enhanced prompt generation
4. Implement regeneration with constraints
5. Add retry logic with max attempts
6. Test correction effectiveness

**Deliverables:**
- Self-correction service
- Enhanced prompts with explicit data
- Automatic error fixing

### Phase 4: Integration & Testing (Week 4)

**Tasks:**
1. Integrate 3 layers into generation pipeline
2. Update `bilingual_generator_async.py`
3. Add validation reporting
4. Test with all existing documents
5. Regenerate problematic documents
6. Create validation dashboard

**Deliverables:**
- Fully integrated validation system
- Validation reports for all documents
- Dashboard showing quality metrics

---

## Critical Implementation Details

### 1. Explicit Table Data Injection

When OCR captures a table, inject it explicitly into the prompt:

```python
def inject_table_data(prompt: str, table_data: Dict) -> str:
    """
    Inject explicit table data into prompt
    """
    table_section = "\n\n**CRITICAL: USE THESE EXACT NUMBERS FROM TABLE:**\n"
    table_section += "```\n"

    for row in table_data['rows']:
        table_section += " | ".join(row) + "\n"

    table_section += "```\n"
    table_section += "⚠️ DO NOT calculate or assume any values. Use ONLY the numbers shown above.\n\n"

    return prompt + table_section
```

### 2. Number Extraction Regex

```python
import re

def extract_numbers_from_text(text: str) -> List[Dict]:
    """
    Extract all numbers with context
    """
    # Match numbers with currency symbols, commas, decimals
    pattern = r'[\$¥€£]?\s*[\d,]+\.?\d*'

    matches = []
    for match in re.finditer(pattern, text):
        matches.append({
            'value': match.group(),
            'position': match.start(),
            'context': text[max(0, match.start()-50):match.end()+50]
        })

    return matches
```

### 3. Assumption Language Patterns

```python
ASSUMPTION_PATTERNS = [
    # Chinese
    r'应该是',
    r'可能是',
    r'假设',
    r'估计',
    r'大约',
    r'要么是',
    r'或者是',
    r'它可能',
    r'这可能',

    # English
    r'should be',
    r'might be',
    r'could be',
    r'approximately',
    r'estimated',
    r'assumed',
    r'probably',
    r'likely'
]

def detect_assumptions(text: str) -> List[str]:
    """
    Detect assumption language in text
    """
    found = []
    for pattern in ASSUMPTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            found.append(pattern)
    return found
```

---

## Testing Strategy

### Test Cases

1. **Test Case 1: Table Number Mismatch**
   - Document: cd6cccbd, Page with Table 2.6
   - Expected: Detect COGS mismatch (995,000 vs 1,110,000)
   - Expected: Regenerate with correct number

2. **Test Case 2: OCR Failure**
   - Document: ad612f2d, Pages with failed table OCR
   - Expected: Detect low OCR confidence
   - Expected: Flag for review or re-OCR

3. **Test Case 3: Assumption Language**
   - Any page with "应该是" or "可能是"
   - Expected: Detect assumption language
   - Expected: Regenerate without assumptions

4. **Test Case 4: Calculation Verification**
   - Pages with formulas and calculations
   - Expected: Verify calculations match source
   - Expected: Correct if wrong

### Success Criteria

- ✅ 100% detection of number mismatches
- ✅ 100% detection of assumption language
- ✅ >90% successful self-correction
- ✅ <5% pages requiring human review
- ✅ Overall quality score >85 for all documents

---

## Database Schema Updates

### Add Validation Fields to ComprehensiveLearningDoc

```python
class ComprehensiveLearningDoc(Base):
    # ... existing fields ...

    # Validation fields
    validation_status = Column(String, default="pending")  # pending, validated, requires_review
    quality_score = Column(Float, nullable=True)  # 0-100
    ocr_quality_score = Column(Float, nullable=True)
    content_accuracy_score = Column(Float, nullable=True)
    pages_with_errors = Column(JSON, nullable=True)  # List of page numbers
    validation_report_path = Column(String, nullable=True)  # Path to detailed report
```

---

## API Endpoints Updates

### New Endpoint: Get Validation Report

```python
@router.get("/{doc_id}/validation", response_model=ValidationReport)
async def get_validation_report(
    doc_id: str,
    db: Session = Depends(get_db)
):
    """
    Get detailed validation report for a document
    """
    doc = db.query(ComprehensiveLearningDoc).filter(
        ComprehensiveLearningDoc.doc_id == doc_id
    ).first()

    if not doc or not doc.validation_report_path:
        raise HTTPException(404, "Validation report not found")

    with open(doc.validation_report_path, 'r') as f:
        report = json.load(f)

    return report
```

---

## Frontend Integration

### Display Validation Status in Library

```typescript
// Show quality score badge
<span className={`px-2 py-1 rounded text-xs ${
  doc.quality_score >= 95 ? 'bg-green-100 text-green-800' :
  doc.quality_score >= 85 ? 'bg-blue-100 text-blue-800' :
  doc.quality_score >= 70 ? 'bg-yellow-100 text-yellow-800' :
  'bg-red-100 text-red-800'
}`}>
  Quality: {doc.quality_score}%
</span>
```

### Show Validation Warnings in Study Page

```typescript
{doc.validation_status === 'requires_review' && (
  <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4">
    <p className="text-yellow-800">
      ⚠️ This document has validation issues. Some content may require verification.
    </p>
    <button onClick={() => showValidationReport()}>
      View Validation Report
    </button>
  </div>
)}
```

---

## Monitoring and Alerts

### Quality Metrics Dashboard

Track over time:
- Average quality score across all documents
- Number of pages requiring review
- Most common error types
- Self-correction success rate
- OCR quality trends

### Alerts

- Alert if quality score < 70%
- Alert if >10% pages require review
- Alert if self-correction fails repeatedly
- Alert if OCR quality degrading

---

## Conclusion

This 3-layer validation system will:

1. ✅ **Prevent assumption-based teaching** - Layer 2 detects and blocks assumptions
2. ✅ **Catch OCR failures** - Layer 1 validates OCR quality
3. ✅ **Ensure number accuracy** - Layer 2 verifies all numbers match source
4. ✅ **Auto-correct errors** - Layer 3 regenerates with explicit data
5. ✅ **Flag critical issues** - Human review for unfixable problems
6. ✅ **Maintain quality** - Comprehensive metrics and reporting

**Next Steps:**
1. Review and approve this plan
2. Start Phase 1 implementation (OCR validation)
3. Test with problematic documents
4. Iterate and improve based on results
