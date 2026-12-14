# Magic Tutor Context Awareness Fix Plan

## Problem Diagnosis

### Issue
The Magic Tutor is providing generic definitions instead of using the context information from the magic learning materials that we're passing to it.

### Root Cause
After investigating the code flow, I found:

1. ✅ **Context Loading Works**: `context_builder.py` correctly loads magic learning content from JSON files (lines 129-174)
2. ✅ **Context Formatting Works**: `format_context_for_llm()` properly includes the magic learning content (line 297: up to 5000 chars)
3. ❌ **Prompt Instructions Are Weak**: The teaching prompts in `teaching_style_adapter.py` don't explicitly tell the LLM to:
   - Use the provided context as the PRIMARY source
   - Base answers on the magic learning materials
   - Reference specific parts of the context
   - Avoid generic definitions from general knowledge

### Evidence
Looking at the current prompts (lines 128-198 in `teaching_style_adapter.py`):
- They just say "**Context:**" followed by the context
- No explicit instruction to USE the context
- No emphasis that context is the PRIMARY source
- No instruction to avoid generic answers

## Solution Plan

### Phase 1: Enhance Teaching Prompts (CRITICAL)

**File**: `app/services/teaching_style_adapter.py`

**Changes Needed**:

1. **Add Context Usage Instructions** (All 3 prompt types):
   - Add explicit section: "**CRITICAL: How to Use Context**"
   - Instruct LLM to base answer ONLY on provided context
   - Tell it to quote/reference specific parts of the context
   - Warn against using general knowledge when context is available
   - Emphasize that context contains the actual course materials

2. **Modify Socratic Prompt** (lines 111-150):
   ```python
   **CRITICAL: How to Use Context**
   The context below contains the actual course materials the student is studying.
   Your questions MUST be based on this specific content, NOT generic knowledge.
   - Reference specific concepts, examples, or explanations from the context
   - Guide the student to discover answers that are IN the context
   - If the context explains something, ask questions that lead them to that explanation
   - DO NOT ask generic questions that could apply to any textbook

   **Context from Student's Course Materials:**
   {context}
   ```

3. **Modify Direct Prompt** (lines 152-199):
   ```python
   **CRITICAL: How to Use Context**
   The context below contains the actual course materials the student is studying.
   Your explanation MUST be based on this specific content, NOT generic definitions.
   - Use the explanations, examples, and terminology from the context
   - Reference specific parts: "According to page X..." or "As explained in the materials..."
   - If the context provides an example, use that example
   - If the context uses specific terminology, use the same terms
   - DO NOT provide generic textbook definitions when context has specific explanations

   **Context from Student's Course Materials:**
   {context}
   ```

4. **Modify Hybrid Prompt** (similar changes)

### Phase 2: Add Context Validation (IMPORTANT)

**File**: `app/services/chat_service.py`

**Changes Needed**:

1. **Log Context Quality** (after line 97):
   ```python
   # Log context quality for debugging
   context_has_magic_learning = bool(aggregated_context.get("current_page"))
   context_has_content = bool(aggregated_context.get("current_page", {}).get("content"))
   logger.info(f"Context quality - Has magic learning: {context_has_magic_learning}, Has content: {context_has_content}")

   if not context_has_content:
       logger.warning("No magic learning content in context! LLM may provide generic answers.")
   ```

2. **Add Context Length Logging** (after line 128):
   ```python
   logger.info(f"Formatted context length: {len(formatted_context)} chars")
   if len(formatted_context) < 500:
       logger.warning(f"Context is very short ({len(formatted_context)} chars). May not have enough information.")
   ```

### Phase 3: Improve Context Formatting (ENHANCEMENT)

**File**: `app/services/context_builder.py`

**Changes Needed**:

1. **Add Context Header** (line 286):
   ```python
   parts = []

   # Add header to emphasize this is course material
   parts.append("=" * 80)
   parts.append("COURSE MATERIALS - Use this as your PRIMARY source")
   parts.append("=" * 80)
   parts.append("")
   ```

2. **Emphasize Magic Learning Content** (line 292):
   ```python
   if context.get("current_page"):
       page = context["current_page"]
       parts.append("=" * 40)
       parts.append(f"📚 MAGIC LEARNING EXPLANATION - Page {page.get('page_number')}")
       parts.append("=" * 40)
       parts.append(f"Title: {page.get('title', 'N/A')}")
       parts.append(f"\nDetailed Explanation:\n{page.get('content', 'N/A')[:5000]}\n")
   ```

### Phase 4: Add Response Validation (OPTIONAL)

**File**: `app/services/chat_service.py`

**Changes Needed**:

1. **Check if Response Uses Context** (after line 155):
   ```python
   # Simple heuristic: check if response references the context
   response_uses_context = False
   if aggregated_context.get("current_page"):
       page_title = aggregated_context["current_page"].get("title", "")
       page_number = aggregated_context["current_page"].get("page_number")

       # Check if response mentions page number or title
       if page_title and page_title.lower() in llm_response.lower():
           response_uses_context = True
       if page_number and f"page {page_number}" in llm_response.lower():
           response_uses_context = True

   if not response_uses_context and aggregated_context.get("current_page"):
       logger.warning("LLM response may not be using the provided context!")
   ```

## Implementation Priority

### HIGH PRIORITY (Must Fix):
1. ✅ Phase 1: Enhance teaching prompts with explicit context usage instructions
2. ✅ Phase 2: Add context validation logging

### MEDIUM PRIORITY (Should Fix):
3. ✅ Phase 3: Improve context formatting with headers

### LOW PRIORITY (Nice to Have):
4. ⬜ Phase 4: Add response validation

## Testing Plan

### Test Case 1: Specific Concept from Magic Learning
1. Open a magic learning document
2. Highlight a specific concept that has a detailed explanation
3. Ask "What is [concept]?"
4. **Expected**: Response should reference the specific explanation from the magic learning materials
5. **Current**: Response gives generic definition

### Test Case 2: Example from Magic Learning
1. Find a page with a specific example (e.g., case study)
2. Ask about that example
3. **Expected**: Response should use the exact example from the materials
4. **Current**: Response gives generic example

### Test Case 3: Page-Specific Question
1. Ask "What does this page explain?"
2. **Expected**: Response should summarize the specific magic learning content for that page
3. **Current**: Response gives generic answer

## Success Metrics

After implementing the fix:
- ✅ LLM responses reference specific page numbers
- ✅ LLM responses use terminology from the magic learning materials
- ✅ LLM responses include examples from the context
- ✅ LLM responses avoid generic textbook definitions
- ✅ Logs show context is being loaded and used

## Rollback Plan

If the fix causes issues:
1. Revert changes to `teaching_style_adapter.py`
2. Keep logging changes for debugging
3. Investigate why LLM is not following instructions

## Estimated Time

- Phase 1: 30 minutes (modify 3 prompts)
- Phase 2: 15 minutes (add logging)
- Phase 3: 15 minutes (improve formatting)
- Testing: 30 minutes
- **Total**: ~1.5 hours

## Next Steps

1. Implement Phase 1 (teaching prompts)
2. Restart backend
3. Test with real magic learning document
4. Check logs to verify context is being used
5. If still not working, implement Phase 2-3
6. If still not working, investigate LLM model behavior
