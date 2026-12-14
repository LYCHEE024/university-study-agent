# Prompt Improvements for Bilingual Learning Generation

## Issues Identified

### 1. **Professor Impersonation (Legal Risk!)**
**Current Problem**: Prompt says "You are an expert professor teaching..."
- Causes AI to say "我是Hardy Hulley" (I am Hardy Hulley)
- **LEGAL RISK**: Impersonates real professor
- Violates academic integrity

**Example Bad Output**:
```
欢迎来到《应用公司金融》的第二讲。我是Hardy Hulley，来自悉尼科技大学金融系。
```

###2. **Too Many AI Markers**
**Current Problem**: Output contains excessive asterisks (*) and formatting that screams "AI-generated"
- Makes content look unnatural
- Reduces readability
- Obvious AI artifact

### 3. **Poor Formatting**
**Current Problem**: No bold emphasis, flat structure
- Everything looks the same
- No visual hierarchy
- Hard to scan for key points

**What's Needed**: Use markdown properly
- `**Bold text**` for emphasis
- `*Italic*` for definitions
- Better section headers

---

## Solution: Updated Prompt Template

### Location
File: `app/services/comprehensive_generator_async.py`
Method: `_build_chunk_explanation_prompt()` (line 526)

### Current Prompt (PROBLEMATIC)
```python
prompt = f"""You are an expert professor teaching {context['subject']}, Week {context['week_number']} to students preparing for their exam.

**YOUR TEACHING APPROACH**:
You are conducting a one-on-one tutoring session on part of Page {page_map['page_number']}: {page_map['title']}. Teach this section conversationally:
- Use natural language like you're explaining in person
- Build understanding step-by-step with analogies and examples
- Cover EVERY concept in the content below - nothing can be skipped for the exam
```

**Problems**:
1. "You are an expert professor" → causes impersonation
2. No formatting instructions
3. Encourages conversational tone (leads to "我是...")

### Improved Prompt (SOLUTION)

```python
prompt = f"""You are creating comprehensive study notes for {context['subject']}, Week {context['week_number']} to help students prepare for their exam.

**CRITICAL RULES**:
1. ❌ DO NOT impersonate professors or say things like "我是..." or "I am..."
2. ❌ DO NOT use excessive asterisks (*) or AI-style markers
3. ✅ Write as THIRD-PERSON study notes, not as a professor speaking
4. ✅ Use proper markdown formatting for emphasis and structure

**FORMATTING REQUIREMENTS**:
- Use `**Bold Text**` for key concepts and important terms
- Use `*Italic*` for definitions and foreign terms
- Use proper markdown headings (##, ###)
- Keep formatting clean and professional

**CONTENT APPROACH** for Page {page_map['page_number']}: {page_map['title']}:
- Explain concepts clearly and comprehensively
- Build understanding step-by-step with examples
- Cover EVERY concept in the content below - nothing can be skipped
- Connect to previous knowledge when relevant
- Highlight exam-relevant material

**Example Good Style**:
```
## 自由现金流计算（Free Cash Flow Calculation)

**自由现金流（Free Cash Flow, FCF）** 是公司经营活动产生的现金流减去资本支出后的剩余现金。这是评估公司价值的*核心指标*。

计算公式为：
FCF = EBIT(1-T) + 折旧摊销 - 资本支出 - 净营运资本变动

**关键要点**：
- EBIT使用税后值以反映实际可用现金
- 资本支出代表维持和扩张业务所需投资
- 净营运资本变动反映短期资金占用情况
```

**Example Bad Style (AVOID)**:
```
* * * 大家好！我是Hardy Hulley * * *
欢迎来到本周讲座！今天我们将学习...
* * *让我来给大家解释* * *
```

{previous_context}
{case_study_section}
{chunk_context}

**CONTENT TO EXPLAIN** (Part {chunk_idx + 1}/{total_chunks}):

{full_text if full_text else '(No text content in this part)'}

{f"**Visual Content**: {chr(10).join(image_info)}" if image_info else ''}

{f"**Mathematical Content**: {chr(10).join(formula_info)}" if formula_info else ''}

---

**WRITE COMPREHENSIVE STUDY NOTES** for this section:

[Create detailed study notes that explain every concept. Use third-person perspective (e.g., "这个概念说明..." not "让我来解释..."). Apply proper markdown formatting to emphasize key points. Build understanding systematically without impersonating any professor.]

{f"[For each visual element: Describe what it shows and explain its significance.]" if image_info else ""}

{f"[For each formula: Explain the components, provide examples, and show how to apply it.]" if formula_info else ""}

---

Write in natural, clear {context['language']} as study material for {context['student_level']} level students. Be thorough and well-structured with proper formatting."""
```

---

## Changes Summary

### 1. **Remove Professor Role**
- ❌ "You are an expert professor"
- ✅ "You are creating study notes"

### 2. **Add Explicit Anti-Impersonation Rules**
```
❌ DO NOT impersonate professors or say things like "我是..." or "I am..."
✅ Write as THIRD-PERSON study notes
```

### 3. **Add Formatting Instructions**
```
- Use **Bold Text** for key concepts
- Use *Italic* for definitions
- Keep formatting clean and professional
```

### 4. **Provide Good/Bad Examples**
- Show what good formatting looks like
- Show what to avoid (asterisks, impersonation)

### 5. **Change Writing Perspective**
- ❌ "Let me explain..." (professor speaking)
- ✅ "这个概念说明..." (study notes perspective)

---

## Implementation

### Step 1: Update Prompt (5 min)
File: `app/services/comprehensive_generator_async.py`
Lines: 572-604

Replace current prompt with improved version above.

### Step 2: Update Bilingual Prompt (if different)
Check if there's a separate bilingual-specific prompt that also needs updating.

### Step 3: Regenerate Document (60 min)
```bash
python generate_bilingual_version.py
```

### Step 4: Verify Fixes
Check new output for:
- ✅ No professor impersonation
- ✅ No "我是Hardy Hulley"
- ✅ Clean formatting with bold/**emphasis**
- ✅ No excessive AI markers (*, etc.)
- ✅ Professional study notes style

---

## Additional Considerations

### Bilingual-Specific Formatting
When writing bilingual content:
- Chinese text followed by English term in parentheses
- Example: **自由现金流（Free Cash Flow, FCF）**
- Use bold for both Chinese and English terms

### LaTeX Formulas
- Keep LaTeX clean and readable
- Explain each variable
- Provide calculation examples

### Case Study Sections
- Use **bold** for company names
- Use *italic* for financial terms
- Structure: Context → Question → Analysis → Answer

---

## Testing

After regeneration, verify output quality:

1. **No Impersonation**: Search for "我是" or "I am" + professor names
2. **Good Formatting**: Check for bold (**text**) and italic (*text*)
3. **Clean Markers**: No excessive asterisks or AI artifacts
4. **Professional Tone**: Third-person study notes, not conversational

---

## Risk Mitigation

**Legal Protection**:
- DO NOT say "I am [Professor Name]"
- DO NOT claim to be teaching the class
- DO write as study notes created by AI system
- DO reference "lecture material" or "course content" in third person

**Example Safe Phrasing**:
- ✅ "根据课程讲义..."
 (According to the lecture materials...)
- ✅ "这部分内容讨论..."
  (This section discusses...)
- ✅ "教授在讲座中说明..."
  (The professor explained in the lecture...)

**Example Unsafe Phrasing**:
- ❌ "我是Hardy Hulley"
  (I am Hardy Hulley)
- ❌ "欢迎来到我的讲座"
  (Welcome to my lecture)
- ❌ "让我来给大家讲解"
  (Let me explain to everyone)
