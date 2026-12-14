# Chatbot Usage Guide

## ✅ System Status

The chatbot system is now **fully operational** and tested successfully!

## Quick Start

### 1. Start the API Server

```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend
venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The server will start on `http://localhost:8000`

### 2. Test with Your Magic Learning Document

You can test the chatbot with your current magic learning document (`bilingual-comp-1a26fb60.md`).

**Example Test Script:**

```bash
#!/bin/bash

# Your document details
UPLOAD_ID="1a26fb60-1b4e-4565-b36c-013954777b5f"
DOC_ID="bilingual-comp-1a26fb60"

# Step 1: Create chat session
echo "Creating chat session..."
RESPONSE=$(curl -s -X POST "http://localhost:8000/api/chat/session" \
  -H "Content-Type: application/json" \
  -d "{
    \"upload_id\": \"$UPLOAD_ID\",
    \"doc_id\": \"$DOC_ID\",
    \"student_id\": null
  }")

CHAT_ID=$(echo $RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['chat_id'])")
echo "✅ Chat session created: $CHAT_ID"

# Step 2: Send message with highlighted text
echo "Sending message..."
curl -s -X POST "http://localhost:8000/api/chat/message" \
  -H "Content-Type: application/json" \
  -d "{
    \"chat_id\": \"$CHAT_ID\",
    \"upload_id\": \"$UPLOAD_ID\",
    \"doc_id\": \"$DOC_ID\",
    \"message\": \"为什么资本结构决定了风险特征？\",
    \"highlighted_text\": \"本页的内容是第12页MM Proposition I（杠杆不影响公司价值）和第13-14页自制杠杆 (Homemade Leverage) 概念的自然延伸与深化。它回答了这样一个问题：'既然杠杆不影响公司总价值，为什么公司还要关心资本结构？股东又为何在意？' 答案是：资本结构决定了公司总价值这块'蛋糕'如何在债权人和股东之间分配，同时也决定了股东所分得的那块'蛋糕'的风险特征。\",
    \"page_number\": 15,
    \"context\": {}
  }" | python3 -m json.tool

# Step 3: Get conversation history
echo "Getting conversation history..."
curl -s "http://localhost:8000/api/chat/$CHAT_ID/history?max_turns=10" | python3 -m json.tool
```

## API Endpoints

### 1. Create Chat Session

**Endpoint:** `POST /api/chat/session`

**Request:**
```json
{
  "upload_id": "1a26fb60-1b4e-4565-b36c-013954777b5f",
  "doc_id": "bilingual-comp-1a26fb60",
  "student_id": null
}
```

**Response:**
```json
{
  "chat_id": "chat-uuid-123",
  "upload_id": "1a26fb60-1b4e-4565-b36c-013954777b5f",
  "doc_id": "bilingual-comp-1a26fb60",
  "created_at": "2026-01-21T...",
  "total_messages": 0,
  "current_teaching_style": "direct"
}
```

### 2. Send Message

**Endpoint:** `POST /api/chat/message`

**Request:**
```json
{
  "chat_id": "chat-uuid-123",
  "upload_id": "1a26fb60-1b4e-4565-b36c-013954777b5f",
  "doc_id": "bilingual-comp-1a26fb60",
  "message": "为什么资本结构决定了风险特征？",
  "highlighted_text": "本页的内容是第12页MM Proposition I...",
  "page_number": 15,
  "context": {}
}
```

**Response:**
```json
{
  "chat_id": "chat-uuid-123",
  "message_id": "2",
  "response": "1. **Brief Explanation**\n   资本结构之所以决定风险特征...",
  "teaching_style": "hybrid",
  "confusion_level": "medium",
  "sources": {
    "highlighted_page": 15,
    "related_pages": [15],
    "rag_sources": []
  },
  "confidence": 0.775,
  "follow_up_suggestions": [
    "Would you like to work through an example together?",
    "Can you try applying this concept to a scenario?"
  ],
  "timestamp": "2026-01-21T..."
}
```

### 3. Get Conversation History

**Endpoint:** `GET /api/chat/{chat_id}/history?max_turns=10`

**Response:**
```json
{
  "chat_id": "chat-uuid-123",
  "total_messages": 1,
  "messages": [
    {
      "question": "为什么资本结构决定了风险特征？",
      "answer": "1. **Brief Explanation**...",
      "teaching_style": "hybrid",
      "confusion_level": "medium",
      "page_number": 15,
      "timestamp": "2026-01-21T..."
    }
  ]
}
```

### 4. Reset Conversation

**Endpoint:** `POST /api/chat/{chat_id}/reset`

**Response:**
```json
{
  "chat_id": "chat-uuid-123",
  "status": "reset",
  "message": "Conversation history cleared"
}
```

## How It Works

### 1. Adaptive Teaching Styles

The chatbot automatically detects your confusion level and adapts its teaching style:

- **High Confusion** → **Direct Teaching**: Clear, step-by-step explanations
  - Example: "I don't understand what erosion effect means"

- **Medium Confusion** → **Hybrid Teaching**: Brief explanation + guiding question
  - Example: "How does NPV relate to IRR?"

- **Low Confusion** → **Socratic Teaching**: Guiding questions to help you discover the answer
  - Example: "Is it correct that NPV = PV(inflows) - PV(outflows)?"

### 2. Context Sources

The chatbot combines context from multiple sources:

1. **Highlighted Text** - Your immediate focus (highest priority)
2. **Current Page Magic Learning** - Detailed explanation from the magic learning document
3. **Original PDF Page** - Raw source material
4. **RAG Related Pages** - Semantically similar content from other pages
5. **Case Study Context** - Multi-page narrative if applicable

### 3. Conversation Memory

The chatbot remembers your conversation history and:
- Detects repeated confusion on the same topic
- Switches to more direct teaching if you're stuck
- Provides contextual follow-up suggestions

## Example Workflow

1. **You're reading** `bilingual-comp-1a26fb60.md` (page 15)
2. **You highlight** text about capital structure and risk
3. **You ask** "为什么资本结构决定了风险特征？"
4. **Chatbot detects** medium confusion level
5. **Chatbot selects** hybrid teaching style
6. **Chatbot provides**:
   - Brief explanation of the concept
   - Concrete example with numbers
   - Guiding question to deepen understanding
7. **You can continue** the conversation with follow-up questions

## Testing Results

✅ **Test Passed** (2026-01-21)

- Chat session created successfully
- Message processed with highlighted text from page 15
- Response generated using hybrid teaching style
- Confusion level detected as "medium" (confidence: 77.5%)
- Follow-up suggestions provided
- Conversation history saved correctly

**Sample Response:**

The chatbot provided:
1. Brief explanation of why capital structure determines risk characteristics
2. Concrete example with cash flow numbers (100万 vs 50万)
3. Guiding question about MM theory and WACC

## Troubleshooting

### Server Not Starting

```bash
# Check if port 8000 is already in use
lsof -i :8000

# Kill existing process
pkill -f "uvicorn app.main:app"

# Restart server
venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Check Server Health

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "database": "connected",
  "vector_db": "connected"
}
```

### View Server Logs

```bash
# If running in background
tail -f /tmp/api_server.log

# If running in foreground, logs appear in terminal
```

## Next Steps

1. **Frontend Integration**: Build UI for highlighting text and displaying responses
2. **User Feedback**: Collect ratings on response quality
3. **Prompt Tuning**: Refine teaching prompts based on feedback
4. **Performance Optimization**: Cache frequently accessed pages
5. **Analytics Dashboard**: Track confusion trends and popular topics

## Files Modified

During implementation, the following files were created/modified:

**New Files:**
- `app/services/chat_service.py` - Main orchestrator
- `app/services/conversation_manager.py` - Conversation management
- `app/services/confusion_detector.py` - Confusion detection
- `app/services/context_builder.py` - Context aggregation
- `app/services/teaching_style_adapter.py` - Teaching style selection
- `app/services/pdf_extractor_service.py` - PDF extraction
- `app/api/endpoints/chat.py` - Chat API endpoints
- `tests/test_chatbot_integration.py` - Integration tests
- `CHATBOT_IMPLEMENTATION.md` - Complete documentation

**Modified Files:**
- `app/db/models.py` - Extended ChatHistory, added ChatSession
- `app/models/requests.py` - Added chat request models
- `app/models/responses.py` - Added chat response models
- `app/main.py` - Added chat router

## Support

For issues or questions, check:
1. Server logs: `/tmp/api_server.log`
2. Implementation docs: `CHATBOT_IMPLEMENTATION.md`
3. Test file: `tests/test_chatbot_integration.py`
