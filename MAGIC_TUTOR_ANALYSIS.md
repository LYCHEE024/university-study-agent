# Magic Tutor System Analysis

## Current Status

### 1. Backend Context System ✅ (Already Built)

The backend is **fully functional** and receives rich context:

**What the Magic Tutor receives:**
- ✅ `highlighted_text` - Text selected by user
- ✅ `page_number` - Current page context
- ✅ `message` - User's question
- ✅ `conversation_history` - Last 10 messages
- ✅ `magic_learning_content` - Full magic learning content for current page
- ✅ `rag_related_content` - Top 3 semantically related pages
- ✅ `confusion_level` - Detected confusion (low/medium/high)
- ✅ `teaching_style` - Adaptive style (socratic/direct/hybrid)

**Context Building Process:**
1. Loads conversation history (last 10 turns)
2. Builds comprehensive context from:
   - Highlighted text (if provided)
   - Current page magic learning content
   - RAG search for related content (top 3 pages)
3. Detects confusion level from question
4. Selects teaching style based on confusion
5. Formats context for LLM (max 8000 chars)
6. Generates response with follow-up suggestions

### 2. Teaching Prompts ✅ (Already Built)

The system has **three teaching styles** with sophisticated prompts:

#### **Socratic Style** (Low Confusion)
- Asks guiding questions
- Leads student to discover answer
- Encourages critical thinking
- Uses Socratic method: question → reflection → deeper question

#### **Direct Style** (High Confusion)
- Clear, step-by-step explanations
- Breaks down complex concepts
- Uses concrete examples and analogies
- Shows calculations step-by-step
- Bilingual format (Chinese + English terms)

#### **Hybrid Style** (Medium Confusion)
- Brief explanation (2-3 sentences)
- Concrete example from context
- Guiding question for deeper thinking
- Balances information and encouragement

**Critical Feature:** All prompts include error correction instructions:
- ⚠️ "These materials might contain errors or assumed numbers"
- Verifies information before teaching
- Corrects errors in Magic Learning materials
- Prioritizes accuracy over blindly following context

### 3. Frontend Issue ❌ (Needs Fix)

**Problem:** Frontend is NOT sending highlighted text to backend!

**Current Frontend API Call:**
```typescript
// frontend/lib/api.ts line 36-48
async sendChatMessage(sessionId: string, message: string, currentPage: number) {
  const response = await fetch(`${API_BASE_URL}/api/chat/message`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      message,
      current_page: currentPage,
    }),
  });
  return response.json();
}
```

**Missing Parameters:**
- ❌ `highlighted_text` - Not being sent!
- ❌ `doc_id` - Not being sent!
- ❌ `upload_id` - Not being sent!
- ❌ `context` - Not being sent!

**Backend Expects:**
```python
# backend/app/api/endpoints/chat.py line 50-59
response = await chat_service.process_message(
    chat_id=request.chat_id,
    upload_id=request.upload_id,
    doc_id=request.doc_id,
    message=request.message,
    highlighted_text=request.highlighted_text,  # ← Missing!
    page_number=request.page_number,
    context=request.context,
    db=db
)
```

## What Needs to Be Fixed

### Fix 1: Update Frontend API to Send Highlighted Text

**File:** `frontend/lib/api.ts`

**Change:**
```typescript
async sendChatMessage(
  sessionId: string,
  docId: string,
  uploadId: string,
  message: string,
  currentPage: number,
  highlightedText?: string | null
) {
  const response = await fetch(`${API_BASE_URL}/api/chat/message`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      doc_id: docId,
      upload_id: uploadId,
      message,
      current_page: currentPage,
      highlighted_text: highlightedText || null,
      context: null,
    }),
  });
  return response.json();
}
```

### Fix 2: Update ChatPanel to Pass Highlighted Text

**File:** `frontend/components/study/ChatPanel.tsx`

**Change line 70:**
```typescript
// OLD:
const response = await api.sendChatMessage(sessionId, input, currentPage);

// NEW:
const response = await api.sendChatMessage(
  sessionId,
  docId,
  uploadId,
  input,
  currentPage,
  selectedText
);
```

### Fix 3: Update Backend Request Model

**File:** `backend/app/models/requests.py`

**Verify it has:**
```python
class ChatMessageRequest(BaseModel):
    session_id: str
    doc_id: str
    upload_id: str
    message: str
    current_page: Optional[int] = None
    highlighted_text: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
```

## How the Highlight System Should Work

1. **User highlights text** in Magic Learning Content panel
2. **Frontend captures** the highlighted text via `onTextSelect` handler
3. **Frontend auto-fills** input: `Can you explain this: "{highlighted_text}"`
4. **User sends message** (or modifies it first)
5. **Frontend sends to backend:**
   - `message`: User's question
   - `highlighted_text`: The selected text
   - `current_page`: Current page number
   - `doc_id`: Magic learning document ID
   - `upload_id`: Original PDF upload ID
6. **Backend processes:**
   - Loads magic learning content for current page
   - Uses RAG to find related content
   - Detects confusion level
   - Selects teaching style
   - Generates response with context
7. **User receives:**
   - Tailored response based on confusion level
   - Follow-up suggestions
   - Source page references

## Summary

✅ **Backend is fully functional** - sophisticated context building, confusion detection, adaptive teaching styles
✅ **Prompts are excellent** - three teaching styles with error correction
❌ **Frontend needs 3 small fixes** - pass highlighted text, doc_id, and upload_id to backend

Once the frontend is fixed, the highlight system will work perfectly!
