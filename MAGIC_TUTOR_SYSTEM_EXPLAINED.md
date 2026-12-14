# Magic Tutor System - Complete Explanation

## Overview

The Magic Tutor is an adaptive AI teaching assistant that provides personalized responses based on student confusion level. It uses sophisticated context building and teaching strategies.

---

## 1. What Context Does Magic Tutor Receive?

When you ask a question, the Magic Tutor receives the following context (in priority order):

### A. **Highlighted Text** (Highest Priority)
- The exact text you selected in the Magic Learning panel
- Example: "侵蚀效应 (Erosion Effect) 是指新产品的销售可能蚕食公司现有产品的市场份额"

### B. **Current Page Magic Learning Content**
- The full detailed explanation for the current page you're viewing
- Includes:
  - Page title
  - Full content (Chinese + English terms)
  - Key concepts
  - Formulas
  - Examples

### C. **Original PDF Page**
- The raw text extracted from the original PDF/PPT
- Used to verify numbers and calculations
- Helps detect errors in Magic Learning materials

### D. **RAG Related Content** (Top 3 Similar Pages)
- Semantically similar pages from the entire document
- Found using vector search based on your question + highlighted text
- Each result includes:
  - Page number
  - Relevance score
  - Content snippet (first 500 chars)

### E. **Case Study Context** (If Applicable)
- If the current page is part of a multi-page case study
- Provides full context from all pages in the case study
- Example: Pages 25-37 for "Sour Cactus Tequila" case study

---

## 2. How Context is Built

**File**: `backend/app/services/context_builder.py`

**Process**:
1. Load magic learning content for current page from JSON file
2. Extract original PDF page text
3. Perform RAG search using: `{highlighted_text} + {user_question}`
4. Detect if page is part of a case study
5. Format all context for LLM (max 8000 chars)

**Example Context Structure**:
```json
{
  "highlighted_text": "侵蚀效应 (Erosion Effect)",
  "current_page": {
    "page_number": 33,
    "title": "Page 33: 侵蚀效应 (Erosion Effect)",
    "content": "...",
    "key_concepts": ["Erosion Effect", "Cannibalization"],
    "formulas": [],
    "examples": []
  },
  "original_pdf_page": {
    "page_number": 33,
    "text": "..."
  },
  "rag_related_content": [
    {
      "page": 25,
      "relevance": 0.85,
      "snippet": "..."
    }
  ],
  "case_study_context": {
    "case_name": "Sour Cactus Tequila",
    "pages": [25, 26, 27, ...]
  }
}
```

---

## 3. Confusion Detection

**File**: `backend/app/services/confusion_detector.py`

**How It Works**:
- Analyzes your question using keyword patterns
- Detects confusion level: **LOW**, **MEDIUM**, or **HIGH**

**Confusion Indicators**:

### HIGH Confusion Keywords:
- "不懂", "不理解", "confused", "don't understand"
- "什么意思", "what does this mean"
- "为什么", "why"
- "怎么算", "how to calculate"

### MEDIUM Confusion Keywords:
- "能解释", "can you explain"
- "举例", "example"
- "具体", "specific"

### LOW Confusion:
- Simple clarification questions
- Asking for more details
- Follow-up questions

**Confidence Score**: 0.0 to 1.0 based on keyword matches

---

## 4. Teaching Styles

**File**: `backend/app/services/teaching_style_adapter.py`

The Magic Tutor uses **3 teaching styles** based on confusion level:

### 🎯 **SOCRATIC Style** (Low Confusion)
**When Used**: Student shows good understanding, just needs guidance

**Approach**:
- Ask guiding questions
- Don't give away the answer directly
- Help student discover answer themselves
- Use Socratic method: question → reflection → deeper question

**Example Response**:
```
让我们一起思考一下：

1. 根据材料，侵蚀效应会如何影响新产品的现金流？
2. 如果不考虑侵蚀效应，我们的NPV计算会偏高还是偏低？
3. 为什么在资本预算中必须考虑这个效应？

试着从材料中找到这些问题的答案，然后我们可以深入讨论。
```

### 📚 **DIRECT Style** (High Confusion)
**When Used**: Student is confused and needs clear explanation

**Approach**:
- Provide clear, step-by-step explanations
- Break down complex concepts
- Use concrete examples and analogies
- Show calculations step-by-step
- Bilingual format (Chinese + English terms)

**Example Response**:
```
让我来清楚地解释侵蚀效应 (Erosion Effect)：

**1. 直接答案**
侵蚀效应是指新产品的销售会蚕食公司现有产品的市场份额，导致现有产品销售下降。

**2. 详细解释**
- 当公司推出新产品时，部分销售可能来自原有客户
- 这些客户原本会购买公司的旧产品
- 因此，新产品的"真实"增量收入 = 新产品收入 - 被蚕食的旧产品收入

**3. 具体例子**（根据第25页）
Sour Cactus Tequila案例：
- 新产品年销售额：$1,850,000
- 侵蚀效应：$200,000（原有产品销售下降）
- 调整后收入：$1,850,000 - $200,000 = $1,650,000

**4. 关键要点**
在资本预算中，必须扣除侵蚀效应，否则会高估项目的NPV。
```

### 🔄 **HYBRID Style** (Medium Confusion)
**When Used**: Student has partial understanding

**Approach**:
- Brief explanation (2-3 sentences)
- Concrete example from context
- Guiding question for deeper thinking
- Balance information and encouragement

**Example Response**:
```
**简要解释**
侵蚀效应 (Erosion Effect) 是指新产品销售会减少现有产品的销售额。在资本预算中，我们必须扣除这部分损失。

**例子**（第25页）
Sour Cactus案例中，新产品虽然带来$1,850,000收入，但会导致现有产品损失$200,000销售额，所以真实增量收入是$1,650,000。

**思考问题**
如果我们不考虑侵蚀效应，对项目的NPV会有什么影响？为什么？
```

---

## 5. Teaching Prompts

### Critical Feature: Error Correction

**ALL teaching prompts include this warning**:

```
⚠️ IMPORTANT: These materials might contain errors or assumed numbers.

Your responsibility:
1. Use the context as a starting point, but VERIFY information
2. If you see calculations or numbers that seem assumed or incorrect, check against the original content
3. If you find errors in the Magic Learning materials, CORRECT them in your response
4. Always prioritize accuracy over blindly following the context
5. If the context has errors, explain: "The materials show X, but the correct answer is Y because..."

DO NOT blindly trust the context - your job is to teach correctly, not to repeat errors.
```

This ensures the Magic Tutor:
- Verifies information before teaching
- Corrects errors in Magic Learning materials
- Uses actual numbers from original PDF
- Prioritizes accuracy over blindly following context

---

## 6. Response Generation Process

**File**: `backend/app/services/chat_service.py`

**Complete Flow**:

1. **Load Conversation History** (last 10 messages)
2. **Build Comprehensive Context** (highlighted text + page + RAG + case study)
3. **Detect Confusion Level** (analyze question keywords)
4. **Check for Repeated Confusion** (same topic multiple times)
5. **Select Teaching Style** (Socratic/Direct/Hybrid)
6. **Format Context for LLM** (max 8000 chars)
7. **Build Teaching Prompt** (style-specific prompt + context)
8. **Generate LLM Response** (DeepSeek API)
9. **Generate Follow-Up Suggestions** (2 contextual questions)
10. **Extract Source Pages** (page numbers for references)
11. **Save to Database** (conversation history)
12. **Return Response** (answer + metadata)

---

## 7. Follow-Up Suggestions

**File**: `backend/app/services/teaching_style_adapter.py` (lines 291-362)

**How It Works**:
- Always includes: "你想要一个数值示例 (Numerical Example) 吗？"
- Uses LLM to generate a second contextual question
- Format: "你想{action} ({English Term}) 吗？"

**Example Suggestions**:
1. "你想要一个数值示例 (Numerical Example) 吗？"
2. "你想了解这个概念的实际应用 (Practical Application) 吗？"

---

## 8. Response Metadata

**What You Receive**:
```json
{
  "chat_id": "chat-xxx",
  "message_id": "msg-xxx",
  "response": "...",
  "teaching_style": "direct",
  "confusion_level": "high",
  "sources": {
    "highlighted_page": 33,
    "related_pages": [25, 32, 34],
    "rag_sources": [...]
  },
  "confidence": 0.85,
  "follow_up_suggestions": [
    "你想要一个数值示例 (Numerical Example) 吗？",
    "你想了解如何在实际中应用这个概念 (Practical Application) 吗？"
  ],
  "timestamp": "2026-02-02T..."
}
```

---

## 9. Quality Assurance

### Context Quality Checks

The system logs warnings if:
- No magic learning content found
- Context is too short (<500 chars)
- Formatted context is too short (<500 chars)

### Adaptive Teaching

- If student is repeatedly confused on same topic → Always use DIRECT style
- If confusion is increasing (2+ high in last 3 messages) → Switch to DIRECT
- If confusion is decreasing (2+ low in last 3 messages) → Use SOCRATIC

---

## 10. Example Complete Interaction

**User Action**: Highlights "侵蚀效应 (Erosion Effect)" on page 33

**Frontend Sends**:
```json
{
  "chat_id": "chat-123",
  "upload_id": "ad612f2d-d206-4f62-9d23-4ebcb69dfb34",
  "doc_id": "bilingual-comp-ad612f2d",
  "message": "Can you explain this: \"侵蚀效应 (Erosion Effect)\"",
  "highlighted_text": "侵蚀效应 (Erosion Effect) 是指新产品的销售可能蚕食公司现有产品的市场份额",
  "page_number": 33,
  "context": {}
}
```

**Backend Processing**:
1. Loads page 33 magic learning content
2. Extracts original PDF page 33
3. RAG search finds related pages: 25, 32, 34
4. Detects case study context (pages 25-37)
5. Analyzes question → Confusion level: MEDIUM
6. Selects teaching style: HYBRID
7. Builds prompt with all context
8. Generates response using DeepSeek
9. Generates follow-up suggestions

**Backend Returns**:
```json
{
  "response": "**简要解释**\n侵蚀效应 (Erosion Effect) 是指新产品销售会减少现有产品的销售额...",
  "teaching_style": "hybrid",
  "confusion_level": "medium",
  "sources": {
    "highlighted_page": 33,
    "related_pages": [25, 32, 34]
  },
  "follow_up_suggestions": [
    "你想要一个数值示例 (Numerical Example) 吗？",
    "你想了解如何在实际中应用这个概念 (Practical Application) 吗？"
  ]
}
```

---

## Summary

The Magic Tutor is a sophisticated system that:
- ✅ Receives rich context (highlighted text + page + RAG + case study)
- ✅ Detects student confusion level
- ✅ Adapts teaching style (Socratic/Direct/Hybrid)
- ✅ Verifies information and corrects errors
- ✅ Provides contextual follow-up suggestions
- ✅ Tracks conversation history
- ✅ Uses bilingual format (Chinese + English terms)

The system prioritizes **accuracy** and **adaptive teaching** to provide the best learning experience.
