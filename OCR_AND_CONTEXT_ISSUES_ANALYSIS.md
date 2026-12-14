# OCR and Context Issues Analysis

## Issue 1: Figure 2.6 OCR Failure

### Problem
- **Page 34 (Figure 2.6)** has a table that exists in the PDF
- **OCR Result**: 0 tables captured, 0 content blocks extracted
- **Generated Content**: Says "OCR did not capture the table" and makes inferences

### Root Cause
The OCR service failed to extract the table from page 34. Possible reasons:
1. **Table is an image**: The table might be embedded as an image rather than text
2. **OCR settings**: The OCR confidence threshold or table detection settings might be too strict
3. **Table format**: The table might have a complex layout that the OCR can't parse

### Investigation Needed
```python
# Check the PDF processor settings
app/services/pdf_processor.py
- Check table detection settings
- Check OCR confidence thresholds
- Check if images are being processed for table extraction

# Check the OCR service
app/services/ocr_service.py
- Verify table detection algorithm
- Check if image-based tables are handled
```

### Proposed Solution
1. **Improve table detection**: Use more aggressive table detection (e.g., detect tables in images)
2. **Add image OCR for tables**: When a page has images, run OCR on them to extract table data
3. **Fallback to image description**: If OCR fails, use image description to at least identify that a table exists

---

## Issue 2: Figure 2.8 Context Problem

### Problem
**Figure 2.8 (Page 42)** explanation:
- Makes inferences about what the figure "likely contains"
- Doesn't use actual numbers from Figures 2.5, 2.6, 2.7
- Assumes user remembers previous numbers
- Doesn't explain the progression/transformation of numbers

### Example from Generated Content
```
"根据图表标题...我们可以推断，图2.8很可能包含以下类别的调整项"
(Based on the chart title... we can infer that Figure 2.8 likely contains the following adjustment items)
```

**User Expectation:**
- Detect that Figure 2.8 inherits numbers from Figures 2.5, 2.6, 2.7
- Extract actual numbers from those figures
- Explain: "Figure 2.5 showed revenue of $X, Figure 2.6 adjusted it to $Y by subtracting $Z, Figure 2.7 added $W, so Figure 2.8 shows final value of $V"

### Root Cause Analysis

#### 1. Case Study Context Extraction (`_extract_case_study_context`)
**Current Behavior:**
```python
# Lines 477-496 in comprehensive_generator_async.py
case_study_pages = [
    page for page in processed_data['pages']
    if start_page <= page['page_number'] <= end_page
]

# Combines TEXT ONLY from content_blocks
for block in page.get('content_blocks', []):
    if block['type'] in ['paragraph', 'heading', 'list_item', ...]:
        text = block.get('text', '').strip()
```

**Problem:**
- Only extracts TEXT from content blocks
- **Does NOT extract TABLE DATA** from previous figures
- **Does NOT extract NUMBERS** from tables
- **Does NOT provide structured data** about previous figures

#### 2. Semantic Relationship Detection
**Current Behavior:**
- Detects that pages share numbers
- Detects figure references
- **But doesn't extract the actual table data** from those figures
- **Doesn't provide the numbers** to the generation prompt

#### 3. Prompt Construction
**Current Behavior:**
- Receives case study context as plain text
- **No structured data** about previous figures' tables
- **No explicit numbers** from previous figures
- LLM has to infer what might be in the current figure

### What's Missing

#### Missing Component 1: Table Data Extraction for Context
When generating explanation for Figure 2.8, the system should:
1. Detect that Figures 2.5, 2.6, 2.7 are related (semantic relationship)
2. **Extract the actual table data** from those figures
3. **Provide the numbers** in a structured format to the prompt

#### Missing Component 2: Figure Progression Analysis
The system should:
1. Identify that Figure 2.8 is part of a sequence (2.5 → 2.6 → 2.7 → 2.8)
2. Extract key numbers from each figure
3. Provide a "progression map" showing how numbers change

#### Missing Component 3: Enhanced Prompt with Explicit Data
The prompt for Figure 2.8 should include:
```
**Previous Figures in This Case Study:**

Figure 2.5 (Page 32):
- Revenue: $1,850,000
- COGS: $995,000
- Gross Profit: $855,000
[Full table data...]

Figure 2.6 (Page 34):
- Adjustments for opportunity cost: $33,000
- Erosion effect: $200,000
- Adjusted Revenue: $1,650,000
[Full table data...]

Figure 2.7 (Page 40):
- [Table data...]

**Your Task for Figure 2.8:**
Explain how the numbers in Figure 2.8 are derived from the above figures.
Show the progression: Figure 2.5 → Figure 2.6 → Figure 2.7 → Figure 2.8
```

---

## Proposed Solutions

### Solution 1: Enhanced Case Study Context Extraction

**Modify `_extract_case_study_context` to include table data:**

```python
def _extract_case_study_context(
    self,
    processed_data: Dict,
    start_page: int,
    end_page: int,
    title: str,
    current_page: int = None
) -> Dict:
    """
    Extract content from case study for context

    ENHANCED: Now includes table data from previous figures
    """
    if current_page is not None:
        end_page = min(end_page, current_page)

    case_study_pages = [
        page for page in processed_data['pages']
        if start_page <= page['page_number'] <= end_page
    ]

    # Combine text blocks
    all_text_blocks = []

    # NEW: Extract table data from previous figures
    previous_figures_data = []

    for page in case_study_pages:
        page_num = page['page_number']

        # Extract text blocks
        for block in page.get('content_blocks', []):
            if block['type'] in ['paragraph', 'heading', ...]:
                text = block.get('text', '').strip()
                if text:
                    all_text_blocks.append(f"[Page {page_num}] {text}")

        # NEW: Extract table data if this page has figures/tables
        if page.get('tables'):
            figure_data = {
                'page_number': page_num,
                'title': page.get('title', ''),
                'tables': []
            }

            for table in page['tables']:
                # Extract table content
                table_data = {
                    'content': table.get('content', ''),
                    'markdown': table.get('markdown', ''),
                    'numbers': self._extract_numbers_from_table(table)
                }
                figure_data['tables'].append(table_data)

            previous_figures_data.append(figure_data)

    return {
        'start_page': start_page,
        'end_page': end_page,
        'title': title,
        'full_context': '\\n\\n'.join(all_text_blocks),
        'previous_figures': previous_figures_data  # NEW
    }

def _extract_numbers_from_table(self, table: Dict) -> Dict:
    """Extract key numbers from table"""
    numbers = {}

    # Parse table content to extract numbers
    content = table.get('content', '') or table.get('markdown', '')

    # Use regex to find numbers with labels
    # Example: "Revenue: $1,850,000" → {'Revenue': 1850000}

    return numbers
```

### Solution 2: Enhanced Prompt Construction

**Modify prompt to include previous figures' data:**

```python
def _build_page_explanation_prompt(
    self,
    page_map: Dict,
    processed_page: Dict,
    context: Dict,
    case_study_context: Optional[Dict] = None
) -> str:
    """Build prompt with enhanced case study context"""

    prompt = "..."

    # NEW: Add previous figures data if available
    if case_study_context and case_study_context.get('previous_figures'):
        prompt += "\\n\\n## Previous Figures in This Case Study:\\n\\n"

        for fig in case_study_context['previous_figures']:
            prompt += f"### {fig['title']} (Page {fig['page_number']}):\\n\\n"

            for table in fig['tables']:
                prompt += "**Table Data:**\\n"
                prompt += f"```\\n{table['markdown']}\\n```\\n\\n"

                if table['numbers']:
                    prompt += "**Key Numbers:**\\n"
                    for label, value in table['numbers'].items():
                        prompt += f"- {label}: ${value:,}\\n"
                    prompt += "\\n"

        prompt += "**CRITICAL INSTRUCTION:**\\n"
        prompt += "When explaining the current figure, show how its numbers are derived from the above figures.\\n"
        prompt += "Explain the progression step by step. Do NOT assume the user remembers previous numbers.\\n\\n"

    return prompt
```

### Solution 3: Figure Sequence Detection

**Add logic to detect figure sequences:**

```python
def _detect_figure_sequence(self, page_num: int, processed_data: Dict) -> List[int]:
    """
    Detect if current page is part of a figure sequence

    Example: Figure 2.5, 2.6, 2.7, 2.8 → returns [32, 34, 40, 42]
    """
    current_title = self._get_page_title(page_num, processed_data)

    # Extract figure number (e.g., "Figure 2.8" → 2.8)
    match = re.search(r'Figure\\s+(\\d+\\.\\d+)', current_title, re.IGNORECASE)
    if not match:
        return []

    current_fig_num = float(match.group(1))
    base_num = int(current_fig_num)  # 2.8 → 2

    # Find all figures with same base number
    sequence_pages = []
    for page in processed_data['pages']:
        title = page.get('title', '')
        match = re.search(r'Figure\\s+(\\d+\\.\\d+)', title, re.IGNORECASE)
        if match:
            fig_num = float(match.group(1))
            if int(fig_num) == base_num and fig_num < current_fig_num:
                sequence_pages.append(page['page_number'])

    return sorted(sequence_pages)
```

---

## Implementation Priority

### High Priority (Fix Immediately)
1. **Enhanced case study context extraction** - Include table data from previous figures
2. **Enhanced prompt construction** - Add previous figures' data to prompt
3. **Figure sequence detection** - Detect related figures automatically

### Medium Priority
1. **Improve OCR for image-based tables** - Better table detection
2. **Add table data validation** - Verify extracted numbers are correct

### Low Priority
1. **Add figure progression visualization** - Show how numbers flow between figures
2. **Add cross-figure validation** - Verify calculations across figures

---

## Testing Plan

### Test Case 1: Figure 2.8 with Enhanced Context
**Input:** Page 42 (Figure 2.8)
**Expected Output:**
- Explanation includes actual numbers from Figures 2.5, 2.6, 2.7
- Shows progression: "Figure 2.5 showed revenue of $1,850,000..."
- Explains how each adjustment affects the final numbers
- No inference language ("likely contains", "should be")

### Test Case 2: Figure 2.6 OCR
**Input:** Page 34 (Figure 2.6)
**Expected Output:**
- Table data extracted successfully
- No "OCR did not capture" message
- Actual numbers from table used in explanation

---

## Files to Modify

1. **`app/services/comprehensive_generator_async.py`**
   - Modify `_extract_case_study_context` (lines 459-496)
   - Add `_extract_numbers_from_table` method
   - Add `_detect_figure_sequence` method
   - Modify `_build_page_explanation_prompt` to include previous figures data

2. **`app/services/pdf_processor.py`** or **`app/services/ocr_service.py`**
   - Improve table detection for image-based tables
   - Add fallback OCR for images containing tables

3. **`app/services/semantic_relationship_detector.py`**
   - Enhance to extract table data from related pages
   - Add figure sequence detection

---

## Summary

**Issue 1 (OCR):** Table exists but OCR failed to extract it
- **Solution:** Improve table detection, add image OCR

**Issue 2 (Context):** Figure 2.8 explanation doesn't use actual data from previous figures
- **Solution:** Extract table data from Figures 2.5, 2.6, 2.7 and include in prompt
- **Solution:** Detect figure sequences and provide progression context
- **Solution:** Add explicit instruction to explain number transformations

**Key Insight:** The system needs to treat related figures as a connected sequence, not isolated pages. When explaining Figure 2.8, it should have access to the actual table data from all previous figures in the sequence.
