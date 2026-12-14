# Magic Learning — Product Reference & Deployment Guide

**Owner:** Yuzhe  
**Project path:** `/Users/yuzhe/Desktop/university-study-agent/`

---

## What Is This Product?

Magic Learning is a **bilingual study notes generator** for university students.

**Core value proposition:**  
Upload any PPT or PDF lecture → get a complete, deep Chinese + English bilingual study notes document in minutes. Every concept is explained in Chinese with English technical terms in parentheses, formulas derived step-by-step, and exam points highlighted.

**Target users:** Chinese-speaking international students at UK/AU universities (UTS, Cardiff, Lancaster, Bristol, Southampton, etc.) studying commerce/finance subjects.

**Revenue model:** Free first 30 pages, paid subscription for full access.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, SQLAlchemy |
| Frontend | Next.js 14, TypeScript, Tailwind CSS |
| Database | PostgreSQL |
| Cache | Redis |
| LLM | DeepSeek API (`deepseek-chat`) |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2, local cache) |
| Vector DB | ChromaDB (local) |
| File storage | Alibaba Cloud OSS (or local `data/uploads/`) |
| Deployment | Alibaba Cloud ECS (current) or any Linux VPS |

---

## Project Structure

```
university-study-agent/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── endpoints/
│   │   │   │   ├── chat.py              # AI Tutor chat API
│   │   │   │   ├── comprehensive_learning.py  # Fetch magic learning docs
│   │   │   │   ├── upload.py            # File upload handler
│   │   │   │   └── orders.py            # Payment/orders
│   │   │   └── routes/
│   │   │       ├── generate.py          # Trigger generation, page count
│   │   │       ├── document.py          # Serve page images
│   │   │       ├── sse.py               # Server-sent events (progress)
│   │   │       └── upload.py            # Upload routing
│   │   ├── auth/
│   │   │   ├── dependencies.py          # JWT auth middleware
│   │   │   ├── jwt.py                   # Token creation/validation
│   │   │   └── password.py              # bcrypt hashing
│   │   ├── config/
│   │   │   ├── subject_config.py        # Subject keyword detection
│   │   │   └── validation_config.py     # Content validation rules
│   │   ├── core/
│   │   │   └── config.py                # Pydantic settings (reads .env)
│   │   ├── db/
│   │   │   ├── base.py                  # SQLAlchemy engine + SessionLocal
│   │   │   ├── models.py                # All DB models (see below)
│   │   │   └── init_db.py               # Create tables
│   │   ├── routes/
│   │   │   ├── auth.py                  # /api/auth/* (register, login, me)
│   │   │   └── wechat_oauth.py          # WeChat OAuth (pending ICP)
│   │   ├── services/                    # All business logic (see below)
│   │   └── main.py                      # FastAPI app entry point
│   ├── data/
│   │   ├── uploads/                     # Uploaded PPT/PDF files (UUID named)
│   │   ├── comprehensive_learning/      # Generated magic learning JSON/MD files
│   │   └── xiaohongshu_posts/           # Generated XHS post image folders
│   ├── generate_bilingual_version.py    # CLI: generate bilingual magic learning
│   ├── generate_english_version.py      # CLI: generate English magic learning
│   ├── generate_xiaohongshu_post.py     # CLI: generate XHS post images + caption
│   ├── publish_xiaohongshu.py           # CLI: publish to XHS via Chrome CDP
│   ├── venv/                            # Python virtual environment
│   ├── requirements.txt
│   └── .env                             # Environment variables (see below)
└── frontend/
    ├── app/                             # Next.js app router pages
    ├── components/                      # React components
    ├── lib/
    │   └── api.ts                       # All backend API calls
    └── package.json
```

---

## Database Models (`app/db/models.py`)

| Model | Purpose |
|-------|---------|
| `User` | User accounts (email, hashed password, is_admin) |
| `UploadedFile` | Each uploaded PPT/PDF (upload_id UUID, file_path, status, user_id) |
| `ComprehensiveLearning` | Magic learning doc metadata (linked to upload_id) |
| `ChatSession` | AI Tutor conversation sessions |
| `ChatHistory` | Individual chat messages + AI responses |
| `Order` | Payment orders |

---

## Key Services (`app/services/`)

| Service | Purpose |
|---------|---------|
| `ppt_processor.py` | Extract text/images/tables from PPTX. Auto-converts legacy `.ppt` via LibreOffice |
| `pdf_processor.py` | Extract text/tables from PDF using pdfplumber + OCR fallback |
| `ocr_service.py` | Tesseract OCR for image-heavy slides |
| `bilingual_generator_async.py` | **Core LLM prompt** — generates Chinese+English explanations per page |
| `comprehensive_generator_async.py` | Async parallel page processor (10 pages at once) |
| `tranche_orchestrator.py` | Splits large docs into ~30-page tranches, keeps case studies together |
| `semantic_relationship_detector.py` | Detects cross-page relationships (shared numbers, figures, topics) |
| `content_classifier.py` | Labels pages as question/answer/explanation/metadata |
| `rag_service.py` | RAG retrieval for AI Tutor context |
| `vector_service.py` | ChromaDB embeddings for semantic search |
| `chat_service.py` | AI Tutor orchestrator (context + confusion detection + LLM) |
| `deepseek_service.py` | DeepSeek API client |
| `oss_service.py` | Alibaba Cloud OSS file storage |

---

## Environment Variables (`.env`)

```
DEEPSEEK_API_KEY=sk-...              # DeepSeek LLM API key
DATABASE_URL=postgresql://user@host/dbname
JWT_SECRET_KEY=...                   # Long random string for JWT signing
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
REFRESH_TOKEN_EXPIRE_DAYS=7
REDIS_URL=redis://localhost:6379/0

# Alibaba Cloud OSS (optional — files can also be stored locally)
OSS_ACCESS_KEY_ID=...
OSS_ACCESS_KEY_SECRET=...
OSS_BUCKET_NAME=magic-learning-files
OSS_ENDPOINT=oss-cn-hongkong.aliyuncs.com
```

---

## Full Generation Workflow

### 1. Upload (via web UI or manually)
```
User uploads PPT/PDF
→ File saved to data/uploads/{UUID}.pdf/.pptx
→ DB record created in UploadedFile (status="completed")
→ Background OCR/processing kicks off
```

### 2. Generate Magic Learning (CLI)

```bash
cd /path/to/backend
venv/bin/python generate_bilingual_version.py
```

Edit bottom of script to set:
```python
UPLOAD_ID = "your-uuid-here"
week_number = 3
```

**What happens internally:**
1. Load file from `data/uploads/{UUID}`
2. Extract all pages (text, tables, images via OCR)
3. Label pages (question/answer/explanation) with LLM
4. Detect semantic clusters (case studies, cross-references)
5. Split into tranches (~30 pages), keeping clusters intact
6. For each page: build prompt with context window → call DeepSeek → validate output
7. Self-correction loop if validation fails (hallucinated numbers, wrong tone)
8. Save to:
   - `data/comprehensive_learning/bilingual-comp-{UUID}.json`
   - `data/comprehensive_learning/bilingual-comp-{UUID}.md`
   - `data/comprehensive_learning/bilingual-comp-{UUID}_coverage.json`

**Time:** ~5-15 minutes depending on document size (37 slides ≈ 5 min, 65 pages ≈ 12 min)

**DB bypass (no local DB needed):**  
`generate_bilingual_version.py` has a fallback: if DB is unavailable, it finds the file directly in `data/uploads/` by UUID prefix. This allows local generation without a running database.

### 3. Generate XHS Post

```bash
venv/bin/python generate_xiaohongshu_post.py \
  --upload-id {UUID} \
  --week 3 \
  --university "UTS" \
  --style story    # optional: pain | transform | story | callout
```

**Output folder:** `data/xiaohongshu_posts/{date}_{slug}/`
```
01_cover.png          # Cover image (style-dependent design)
02-05_content_pN.png  # 4 content pages from magic learning
06-08_comparison_pN.png  # Before/after comparisons
09_cta.png            # Call-to-action card
caption.txt           # Title + body + promo + hashtags
```

**Marketing styles:**
- `pain` — Red cover, "期末前2天还有X页没复习" hook
- `transform` — Blue cover, before/after efficiency comparison
- `story` — Yellow cover, "差点挂科，后来我这样做" narrative
- `callout` — Green cover, "Cardiff/UTS同学注意了" targeted callout
- *(none)* — Standard purple cover with course name + week number

### 4. Publish to XHS

```bash
venv/bin/python publish_xiaohongshu.py
# Automatically picks the most recently modified post folder
# Uses Chrome CDP (requires Chrome open with remote debugging)
```

Or specify a folder:
```bash
venv/bin/python publish_xiaohongshu.py --folder data/xiaohongshu_posts/2026-04-06_...
```

**Requirements:** Chrome must be open with the XHS creator page logged in.  
**Setup:** `cd ~/xiaohongshu-skills && python scripts/cli.py login`

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login, returns JWT |
| GET | `/api/auth/me` | Get current user |
| POST | `/api/upload/` | Upload PPT/PDF file |
| GET | `/api/comprehensive-learning/` | List all magic learning docs |
| GET | `/api/comprehensive-learning/{doc_id}` | Get one doc (pages + content) |
| GET | `/api/document/{doc_id}/page/{n}/image` | Get rendered page image |
| POST | `/api/chat/session` | Create AI Tutor session |
| POST | `/api/chat/message` | Send message, get AI response |
| GET | `/api/generate/status/{upload_id}` | Check generation progress (SSE) |

---

## Deploy on Any Cloud Platform

### Prerequisites on the server
```bash
# System packages
apt-get install -y postgresql redis-server python3.11 python3.11-venv \
  nodejs npm tesseract-ocr tesseract-ocr-chi-sim libreoffice \
  libpq-dev build-essential

# Node version
npm install -g n && n 20
```

### Steps

```bash
# 1. Clone / copy project
git clone <repo> /app/university-study-agent
cd /app/university-study-agent/backend

# 2. Python env
python3.11 -m venv venv
venv/bin/pip install -r requirements.txt

# 3. Database
createdb university_study_agent
venv/bin/python -c "from app.db.base import engine,Base; from app.db import models; Base.metadata.create_all(engine)"

# 4. Environment
cp .env.example .env
# Edit .env: set DEEPSEEK_API_KEY, DATABASE_URL, JWT_SECRET_KEY

# 5. Start backend
venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000

# OR with PM2:
pm2 start "venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000" --name backend

# 6. Frontend
cd ../frontend
npm install
npm run build
npm start -- --port 3000

# OR with PM2:
pm2 start "npm start -- --port 3000" --name frontend
```

### Nginx config (reverse proxy)
```nginx
server {
    listen 80;
    server_name yourdomain.com;

    client_max_body_size 200M;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_read_timeout 600s;
        proxy_send_timeout 600s;
    }

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
    }
}
```

### PM2 save & auto-restart
```bash
pm2 save
pm2 startup    # follow the printed command to enable on boot
```

---

## HuggingFace Model (Embeddings)

The embedding model (`sentence-transformers/all-MiniLM-L6-v2`) is loaded from local cache.

**Download once:**
```bash
HF_ENDPOINT=https://hf-mirror.com venv/bin/python -c "
from sentence_transformers import SentenceTransformer
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
print('Model cached')
"
```

**Never update from HuggingFace if already cached** — use cached version directly.

---

## XHS Marketing Content Strategy

4 post styles available via `--style` flag:

| Style | Cover | Hook type | Best for |
|-------|-------|-----------|----------|
| `pain` | Red gradient | "期末前2天还有X页没复习" | High anxiety periods, before exams |
| `transform` | Dark blue | Before/after efficiency comparison | Product discovery |
| `story` | Warm yellow | "差点挂科，后来我这样做" | Organic reach, relatability |
| `callout` | Green | "Cardiff/UTS同学注意了" | Targeting specific universities |

**Hashtags (fixed):** `#大学生 #留学生 #商科 #金融 #高效学习`

**Universities posted to date:** UTS, Cardiff (BST951), Lancaster (EF5050, ACF554), Bristol, Southampton

---

## Important Rules (from CLAUDE.md)

1. **Universal pipeline** — all PPT/PDF files use the same generation pipeline, never write special-case code for individual files
2. **Use existing code** — always check if a service already exists before writing new logic
3. **HuggingFace** — use Chinese mirror `hf-mirror.com` for downloads; if model is cached, use it directly without checking for updates
4. **LibreOffice** — required for legacy `.ppt` files (not `.pptx`); runs headless: `libreoffice --headless --convert-to pptx`
5. **DeepSeek** — single LLM provider; follow-up suggestions in chat use static text (not a second API call) to reduce latency
6. **Nginx timeout** — `/api/` routes need `proxy_read_timeout 600s` for long LLM generations

---

## Common Issues & Fixes

| Issue | Cause | Fix |
|-------|-------|-----|
| `Package not found` on `.ppt` upload | python-pptx can't read legacy `.ppt` | LibreOffice converts to `.pptx` first (already in code) |
| `无法确定页数` | `.ppt` file sent to fitz | Use LibreOffice → python-pptx for `.ppt`, fitz only for `.pdf` |
| AI Tutor `AbortError` on 2nd message | Two LLM calls exceeded 60s timeout | Timeout set to 180s; follow-up suggestions are now static |
| Generation fails with `upload not found` | No local DB | DB bypass in `generate_bilingual_version.py` reads from `data/uploads/` directly |
| XHS MCP publish fails (Playwright threading) | MCP tool thread conflict | Use `publish_xiaohongshu.py` CLI instead (Chrome CDP) |
| `find_latest_post_folder` picks wrong folder | Was sorting by name, not time | Fixed to sort by `st_mtime` |
