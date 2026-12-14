# Table Data Priority Fix - Root Cause Analysis & Solution

## Problem Summary

**User's Complaint:**
Line 1663 in the bilingual comprehensive learning document shows:
```
经理新增薪资： - $20,000
$1,850,000 - $645,000 - $200,000 - $150,000 - $20,000 - $275,000 - $100,000 = $460,000美元
```

But according to the answer table on **Page 32**, this $20,000 should NOT be included in the calculation. The SG&A expenses in the table show $525,000 total without separately listing the manager raise.

---

## Root Cause Investigation

### Step 1: Verified OCR Extraction
Created `check_page32_extraction.py` to verify what was extracted from Page 32.

**Finding:** Page 32 table was **correctly extracted** by OCR:
```
Revenue: 1,850,000
Cost of sales: (665,000)
Gross profit: 1,185,000
Selling, general and administrative (SG&A) expenses: (525,000)
Research and development (R&D) expenses: (25,000)
Depreciation and amortisation: (335,000)
EBIT: 604,100
```

✅ **OCR is working correctly** - Table data was captured

### Step 2: Analyzed Generated Content
Examined the bilingual markdown file lines 1620-1678 (Page 25 content).

**Finding:** The problematic calculation is in **Page 25's explanation**, where:
- Line 1632 narrative text says: "需要给蒸馏厂经理加薪$20,000美元" (need to give manager $20,000 raise)
- Line 1659 LLM includes: "经理新增薪资： - $20,000"
- Line 1664 LLM calculates: `$1,850,000 - ... - $20,000 - ... = $460,000`

But Page 32's answer table shows SG&A = $525,000 (which does NOT include the $20,000 separately).

### Step 3: Identified the Bug
**Root Cause:** The LLM was **prioritizing narrative text over table data**.

Even though case study detection was working correctly (pages 8-65 grouped together), and full context was provided to the LLM, the prompt did NOT explicitly tell the LLM to:
- Prioritize tables/figures as authoritative answers
- Look for answer tables in later pages
- Use exact numbers from tables when conflicts arise with narrative text

The LLM treated the narrative description ("manager needs $20,000 raise") as an item to include in calculations, without checking if the official answer table on Page 32 included it.

---

## The Fix

### Modified Files:
1. `app/services/bilingual_generator_async.py`
2. `app/services/comprehensive_generator_async.py`

### What Changed:
Added **TABLE DATA PRIORITY RULE** section to case study instructions with 6 new rules:

**Key Rules Added:**
8. **Tables/Figures contain AUTHORITATIVE ANSWERS** - Numbers in tables (especially "Figure", "Table", "Solution", "Answer") are the **final correct answers**
9. **Narrative text is for context only** - If narrative conflicts with table data, **tables take precedence**
10. **Use EXACT numbers from tables** - Must use precise numbers shown in tables, NOT additional items from narrative
11. **Cite data sources** - Explicitly state "According to table on Page X" when using table data
12. **Identify answer tables** - Look for answer/solution tables in later pages of case study
13. **Handle conflicts** - If narrative mentions items A, B, C but table shows only total, use table total and explain the discrepancy

**Concrete Example Provided to LLM:**
- ❌ WRONG: Narrative mentions "manager raise $20,000", so add to calculations
- ✅ CORRECT: Check answer table. If table shows SG&A=$525,000 without listing manager raise separately, use $525,000 and explain: "Although narrative mentions manager raise, according to answer table on Page X, SG&A total is $525,000"

---

## Why This Fix Works

### Before Fix:
```
LLM's thought process:
1. See narrative: "manager needs $20,000 raise"
2. Add to calculation: -$20,000
3. Generate explanation with this item included
```

### After Fix:
```
LLM's thought process:
1. See narrative: "manager needs $20,000 raise"
2. Check case study context for answer tables
3. Find Page 32 table: SG&A = $525,000 (no separate $20,000)
4. Follow TABLE PRIORITY RULE: Use table data
5. Generate explanation: "虽然叙述提到经理加薪，但根据第32页答案表，SG&A总计为$525,000"
```

---

## Testing Plan

### To verify the fix works:
1. Regenerate bilingual comprehensive learning document
2. Check Page 25 explanation to ensure it uses Page 32 table data
3. Verify the calculation no longer includes the $20,000 manager raise
4. Confirm the explanation cites "根据第32页的表格" (according to Page 32 table)

### Expected Output:
```
**增量现金流出：**
*   生产成本： - $645,000
*   侵蚀现有销售： - $200,000
*   销售、一般及行政费用 (SG&A)： - $525,000  ← Should use Page 32 table data
*   研发费用 (R&D)： - $25,000

虽然叙述文字提到需要雇佣销售代表、给经理加薪等，但根据第32页图表2.5的官方答案，SG&A费用总计为$525,000美元。
```

---

## Files Modified

- ✅ `app/services/bilingual_generator_async.py` (lines 79-100)
- ✅ `app/services/comprehensive_generator_async.py` (lines 350-371)

## Next Steps

1. ✅ Implement fix in both generator files
2. ⏳ Regenerate bilingual document with `python generate_bilingual_version.py`
3. ⏳ Verify Page 25 now uses correct table data from Page 32
4. ⏳ Confirm no $20,000 manager raise in calculations

---

## Key Takeaway

**Problem:** LLM prioritized narrative descriptions over authoritative table data

**Solution:** Added explicit TABLE DATA PRIORITY RULE instructing LLM to:
- Treat tables as authoritative answers
- Check later pages for answer/solution tables
- Use exact table numbers when conflicts arise with narrative text
- Cite table sources explicitly

This ensures the LLM uses correct answers from tables instead of making assumptions from narrative descriptions.
