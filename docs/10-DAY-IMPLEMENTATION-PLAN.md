# 10-Day Implementation Plan for University Study Agent

This plan breaks down the project setup and initial implementation into manageable daily tasks. Each day has clear goals and modifications you can make based on your needs.

---

## DAY 1: Environment Setup & Database (TODAY)

### What We've Completed Today ✅
- [x] Created complete project folder structure
- [x] Set up backend with FastAPI
- [x] Created database models (SQLAlchemy)
- [x] Created API endpoint stubs
- [x] Created service module templates
- [x] Added requirements.txt
- [x] Created .env.example file

### What to Do Next (Tonight or Tomorrow Morning)
1. **Install PostgreSQL** if you don't have it
   ```bash
   # macOS
   brew install postgresql
   brew services start postgresql

   # Create database
   createdb university_agent
   ```

2. **Set up Python environment**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials
   ```

4. **Test the backend**
   ```bash
   python -m app.main
   # Visit http://localhost:8000/docs
   ```

### Modifications You Can Make
- **Use SQLite instead of PostgreSQL**: In `config.py`, change:
  ```python
  DATABASE_URL: str = "sqlite:///./university_agent.db"
  ```
- **Change port**: Modify `PORT` in `.env`
- **Skip database for now**: Just test the `/health` endpoint works

---

## DAY 2: PPT Processing Implementation

### Goal
Implement the PPT file upload and text extraction functionality.

### Tasks
1. **Implement PPT text extraction**
   - Location: `backend/app/services/ppt_processor.py`
   - Extract slide titles, content, and notes
   - Handle both .ppt and .pptx files

2. **Implement file upload endpoint**
   - Location: `backend/app/api/endpoints/upload.py`
   - Save uploaded files
   - Create database records
   - Return upload status

3. **Create database tables**
   ```bash
   # In backend directory
   alembic init alembic
   alembic revision --autogenerate -m "Initial tables"
   alembic upgrade head
   ```

### Test
- Upload a sample PPT file
- Verify text extraction works
- Check database records created

### Modifications You Can Make
- **Skip image extraction for now**: Focus only on text
- **Add file size limits**: Modify `MAX_UPLOAD_SIZE` in config
- **Support more formats**: Add `.pdf` to `ALLOWED_EXTENSIONS`

---

## DAY 3: Vector Database & Embeddings

### Goal
Set up ChromaDB and implement text embedding generation.

### Tasks
1. **Set up ChromaDB**
   - Create vector database initialization
   - Location: `backend/app/services/vector_service.py` (create this file)

2. **Implement embedding generation**
   - Use sentence-transformers
   - Generate embeddings for extracted text
   - Store in ChromaDB with metadata

3. **Implement basic RAG search**
   - Create search function
   - Test retrieval with sample queries

### Code to Create
```python
# backend/app/services/vector_service.py
import chromadb
from sentence_transformers import SentenceTransformer

class VectorService:
    def __init__(self):
        self.client = chromadb.PersistentClient(path="./vector-db/chroma")
        self.collection = self.client.get_or_create_collection("study_agent")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

    def add_text(self, text: str, metadata: dict, doc_id: str):
        embedding = self.model.encode(text).tolist()
        self.collection.add(
            embeddings=[embedding],
            documents=[text],
            metadatas=[metadata],
            ids=[doc_id]
        )

    def search(self, query: str, n_results: int = 5):
        query_embedding = self.model.encode(query).tolist()
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        return results
```

### Test
- Add sample text to vector DB
- Search for related content
- Verify results are relevant

### Modifications You Can Make
- **Use different embedding model**: Change model in config
- **Use Pinecone instead**: Replace ChromaDB with Pinecone client
- **Adjust search parameters**: Modify `n_results`, add filters

---

## DAY 4: Knowledge Point Extraction

### Goal
Extract knowledge points from processed PPT slides and store them.

### Tasks
1. **Implement knowledge point extraction**
   - Location: `backend/app/services/knowledge_extractor.py` (create this)
   - Parse slides into discrete concepts
   - Assign difficulty levels
   - Order by learning sequence

2. **Update upload pipeline**
   - After PPT processing, extract KPs
   - Store KPs in database
   - Link to slides

3. **Create API endpoint to view KPs**
   - Implement `GET /api/learning/knowledge-points/{week_id}`
   - Return list of KPs for a week

### Code Template
```python
# backend/app/services/knowledge_extractor.py
class KnowledgeExtractor:
    def extract_from_slide(self, slide_content: dict) -> list:
        # TODO: Use LLM or rule-based extraction
        knowledge_points = []
        # Extract key concepts from slide
        return knowledge_points

    def assign_difficulty(self, kp_content: str) -> str:
        # Simple heuristic or LLM-based
        return "beginner"  # or intermediate, advanced

    def order_by_sequence(self, kps: list) -> list:
        # Order from simple to complex
        return sorted(kps, key=lambda x: x['difficulty'])
```

### Test
- Upload PPT
- Check KPs are extracted
- Verify ordering and difficulty assignment

### Modifications You Can Make
- **Manual KP creation**: Skip auto-extraction, add UI for manual entry
- **Simplified extraction**: Just split by slide sections
- **Use LLM for extraction**: Call DeepSeek to identify concepts

---

## DAY 5: DeepSeek LLM Integration

### Goal
Integrate DeepSeek API for content generation.

### Tasks
1. **Create LLM client**
   - Location: `backend/app/services/llm_client.py` (create this)
   - Initialize DeepSeek API client
   - Implement retry logic and error handling

2. **Test basic LLM calls**
   - Send test prompts
   - Verify responses
   - Check API key works

3. **Create prompt templates**
   - Location: `backend/app/services/prompts.py` (create this)
   - Write templates for 5 phases
   - Include examples

### Code Template
```python
# backend/app/services/llm_client.py
import openai  # DeepSeek uses OpenAI SDK format

class DeepSeekClient:
    def __init__(self, api_key: str, base_url: str):
        self.client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url
        )

    def generate(self, prompt: str, temperature: float = 0.7) -> str:
        response = self.client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature
        )
        return response.choices[0].message.content
```

### Test
- Call LLM with sample prompt
- Verify response quality
- Test error handling

### Modifications You Can Make
- **Use OpenAI instead**: Change base_url and model
- **Use local LLM**: Integrate Ollama or LM Studio
- **Add caching**: Store common responses to save API calls

---

## DAY 6: Learning Magic Generator

### Goal
Implement the core Learning Magic generation using the 5-phase framework.

### Tasks
1. **Complete Learning Magic Generator**
   - Location: `backend/app/services/learning_magic_generator.py`
   - Implement all 5 phases
   - Combine into complete document

2. **Test with real knowledge points**
   - Generate content for sample KPs
   - Review quality
   - Adjust prompts as needed

3. **Implement API endpoint**
   - `POST /api/learning/learning-magic`
   - Generate and store content
   - Return formatted response

### Prompt Example for Phase 1
```python
PHASE1_TEMPLATE = """
You are an expert university teacher. Your task is to teach the following concept to a complete beginner:

Concept: {knowledge_point}

Context from lecture: {slide_content}

PHASE 1: Foundation & Curiosity (The "Why")

1. Connect this concept to the real world - why should students care?
2. Provide a brief, exciting overview of why this concept exists
3. What is the central question this concept answers?
4. Give a compelling example or real-world application

Be enthusiastic, clear, and motivating. Use simple language.
"""
```

### Test
- Generate Learning Magic for 3-5 different concepts
- Read through outputs - are they clear and engaging?
- Share with a friend - can they understand?

### Modifications You Can Make
- **Adjust tone**: Make prompts more formal or casual
- **Change structure**: Add or remove phases
- **Add subject-specific context**: Tailor prompts per subject (CS, Biology, etc.)

---

## DAY 7: Frontend Setup & Basic UI

### Goal
Set up Next.js frontend with basic pages.

### Tasks
1. **Initialize Next.js project**
   ```bash
   cd frontend
   npx create-next-app@latest . --typescript --tailwind --app
   npm install axios
   ```

2. **Create page structure**
   - Home page (subject selection)
   - Subject page (week list)
   - Week page (knowledge points)
   - Learning page (Learning Magic content)

3. **Create basic components**
   - `components/SubjectCard.tsx`
   - `components/WeekCard.tsx`
   - `components/KnowledgePointCard.tsx`

4. **Set up API client**
   ```typescript
   // lib/api.ts
   import axios from 'axios';

   const api = axios.create({
     baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
   });

   export default api;
   ```

### Test
- Pages render correctly
- Navigation works
- API calls work (test with mock data first)

### Modifications You Can Make
- **Use different framework**: Try Vue.js, Svelte, or plain React
- **Different styling**: Use Material-UI, Chakra UI, or custom CSS
- **Mobile-first design**: Start with mobile layout

---

## DAY 8: Interactive Learning Interface

### Goal
Build the main learning interface with highlighting and chat.

### Tasks
1. **Create Learning Page UI**
   - Display Learning Magic content
   - Add text selection/highlighting
   - Show progress indicator

2. **Implement text highlighting**
   ```typescript
   // components/HighlightableText.tsx
   import { useState } from 'react';

   export default function HighlightableText({ content, onHighlight }) {
     const handleSelection = () => {
       const selection = window.getSelection();
       const text = selection?.toString();
       if (text) {
         onHighlight(text);
       }
     };

     return (
       <div onMouseUp={handleSelection} className="selectable">
         {content}
       </div>
     );
   }
   ```

3. **Create Chat Component**
   - Chat bubble UI
   - Input field
   - Send button
   - Message history

### Test
- Select text and verify it's captured
- Send chat messages
- Verify highlighted text is sent with message

### Modifications You Can Make
- **Different highlighting method**: Use react-highlight-words library
- **Voice input**: Add microphone button with Web Speech API
- **Markdown support**: Use react-markdown for formatted responses

---

## DAY 9: Mind Map Visualization

### Goal
Implement knowledge graph visualization.

### Tasks
1. **Choose visualization library**
   - Option 1: D3.js (powerful, steep learning curve)
   - Option 2: Cytoscape.js (graph-specific, easier)
   - Option 3: React Flow (React-native, simplest)

2. **Implement mind map component**
   ```typescript
   // components/MindMap.tsx
   import ReactFlow from 'reactflow';
   import 'reactflow/dist/style.css';

   export default function MindMap({ nodes, edges }) {
     return (
       <div style={{ height: '500px' }}>
         <ReactFlow nodes={nodes} edges={edges} />
       </div>
     );
   }
   ```

3. **Connect to backend**
   - Fetch mind map data from API
   - Transform into visualization format
   - Handle node clicks (navigate to KP)

### Test
- Display sample knowledge graph
- Click nodes to navigate
- Verify connections shown correctly

### Modifications You Can Make
- **Use Mermaid**: Simpler, text-based diagrams
- **Skip visualization**: Use simple list view with connections
- **Interactive features**: Add zoom, pan, node dragging

---

## DAY 10: Testing & Integration

### Goal
Connect all pieces and test end-to-end flow.

### Tasks
1. **End-to-end test flow**
   - Upload PPT → Process → Extract KPs
   - Generate Learning Magic → Display
   - Chat with highlighted text
   - View mind map

2. **Fix bugs and issues**
   - Test error handling
   - Fix any broken endpoints
   - Improve UX issues

3. **Create Docker setup** (optional)
   ```yaml
   # docker-compose.yml in root
   version: '3.8'
   services:
     backend:
       build: ./backend
       ports:
         - "8000:8000"
       environment:
         - DATABASE_URL=postgresql://user:pass@db:5432/university_agent
       depends_on:
         - db

     frontend:
       build: ./frontend
       ports:
         - "3000:3000"
       environment:
         - NEXT_PUBLIC_API_URL=http://localhost:8000

     db:
       image: postgres:14
       environment:
         POSTGRES_DB: university_agent
         POSTGRES_USER: user
         POSTGRES_PASSWORD: password
       volumes:
         - postgres_data:/var/lib/postgresql/data

   volumes:
     postgres_data:
   ```

4. **Documentation**
   - Update README with setup instructions
   - Document API endpoints
   - Add troubleshooting guide

### Test Checklist
- [ ] Can upload PPT file
- [ ] Text is extracted correctly
- [ ] Knowledge points are created
- [ ] Learning Magic is generated
- [ ] Can highlight text
- [ ] Chat works with context
- [ ] Mind map displays
- [ ] Progress is tracked

### Modifications You Can Make
- **Skip Docker**: Deploy directly to cloud
- **Add authentication**: Implement user login
- **Deploy early**: Put on Vercel (frontend) + Railway (backend)

---

## After Day 10: Next Steps

### Week 2-3: Core Features
- Implement question generation (analogy questions)
- Add question attempt and grading
- Build exam preparation mode
- Cross-week connections

### Week 3-4: Advanced Features
- Assignment support system
- Bilingual support (English/Chinese)
- Voice input/output
- Progress analytics

### Week 4+: Polish & Scale
- Performance optimization
- Better error handling
- User testing and feedback
- Scale infrastructure

---

## Key Modification Points

### If You Want to Simplify:
1. **Skip OCR**: Just process text from slides
2. **Skip mind map**: Use simple list view
3. **Manual KP entry**: Skip auto-extraction
4. **Use simpler models**: Use smaller embedding models
5. **Skip bilingual**: Start with English only

### If You Want to Enhance:
1. **Add image analysis**: Use GPT-4 Vision for slide images
2. **Real-time collaboration**: Multiple students can chat
3. **Spaced repetition**: Schedule review sessions
4. **Gamification**: Add points, badges, leaderboards
5. **Mobile app**: Build React Native version

### If You Have Budget Constraints:
1. **Use local LLMs**: Ollama + Mistral/Llama
2. **Use SQLite**: Skip PostgreSQL
3. **Use local embeddings**: sentence-transformers
4. **Host on free tier**: Vercel + Supabase + ChromaDB local

### If You Want to Move Faster:
1. **Use cursor AI**: Let cursor implement service methods
2. **Start with mock data**: Test UI before backend ready
3. **Skip tests initially**: Add later
4. **Use templates**: Find similar projects to copy from

---

## Daily Time Estimates

- **Days 1-3**: 3-4 hours each (setup heavy)
- **Days 4-6**: 2-3 hours each (implementation)
- **Days 7-9**: 3-4 hours each (frontend work)
- **Day 10**: 2-3 hours (testing & fixes)

**Total**: ~30-35 hours over 10 days

---

## Getting Help

If stuck on any day:
1. Check the code comments (all marked with TODO)
2. Test each component individually
3. Use print statements / logging liberally
4. Ask cursor to implement specific TODO items
5. Search for similar implementations on GitHub

---

## Success Criteria

By Day 10, you should have:
- ✅ Working PPT upload
- ✅ Text extraction and embeddings
- ✅ At least 1 Learning Magic document generated
- ✅ Basic chat working
- ✅ Simple UI to navigate content
- ✅ Database storing all data

This is your **Minimum Viable Product (MVP)**. Everything else is enhancement!

---

Good luck! Remember: progress over perfection. Get something working first, then improve it.
