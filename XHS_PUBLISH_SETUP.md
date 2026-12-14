# Xiaohongshu Auto-Publish Setup

## 1. Install xiaohongshu-skills

```bash
# Clone the repo to your home directory
git clone https://github.com/autoclaw-cc/xiaohongshu-skills ~/xiaohongshu-skills
cd ~/xiaohongshu-skills

# Install dependencies (requires uv — install with: pip install uv)
uv sync
```

## 2. Install the Chrome Extension

1. Open Chrome → `chrome://extensions/`
2. Enable **Developer mode** (top right toggle)
3. Click **Load unpacked**
4. Select the `extension/` folder inside `~/xiaohongshu-skills/`
5. The extension icon will appear in your toolbar

## 3. Log in to Xiaohongshu

```bash
cd ~/xiaohongshu-skills
python scripts/cli.py check-login       # Check current status
python scripts/cli.py login             # Get QR code to scan with XHS app
```

After scanning the QR code with the Xiaohongshu app, your login is saved.

## 4. Generate + Publish a Post

### Option A: Publish the latest generated post
```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend
venv/bin/python publish_xiaohongshu.py
```

### Option B: Publish a specific post folder
```bash
venv/bin/python publish_xiaohongshu.py \
  --folder data/xiaohongshu_posts/2026-03-26-v2_25557-applied-corporate-finance-lecture-
```

### Option C: Generate images + publish in one command
```bash
venv/bin/python publish_xiaohongshu.py \
  --upload-id ad612f2d-d206-4f62-9d23-4ebcb69dfb34 \
  --week 2 \
  --university "Applied Corporate Finance"
```

### Dry run (preview without publishing)
```bash
venv/bin/python publish_xiaohongshu.py --dry-run
```

## 5. Full Workflow (Generate Magic Learning → Post to XHS)

```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend

# Step 1: Generate magic learning (takes ~13 min)
venv/bin/python generate_bilingual_version.py

# Step 2: Generate 9 post images + caption
venv/bin/python generate_xiaohongshu_post.py

# Step 3: Publish to Xiaohongshu
venv/bin/python publish_xiaohongshu.py
```

## File Structure

Each post folder contains:
```
data/xiaohongshu_posts/YYYY-MM-DD_course-name/
  01_cover.png          ← Title card (purple gradient)
  02_content_p17.png    ← Concept notes page 1
  03_content_p23.png    ← Concept notes page 2
  04_content_p36.png    ← Concept notes page 3
  05_content_p45.png    ← Concept notes page 4
  06_comparison_p46.png ← Before/after: raw slide vs notes
  07_comparison_p33.png ← Before/after: raw slide vs notes
  08_comparison_p37.png ← Before/after: raw slide vs notes
  09_cta.png            ← Call to action (magic-study.cn)
  caption.txt           ← Title + concept intro + promo + hashtags
```

## Troubleshooting

**Not logged in error:**
```bash
cd ~/xiaohongshu-skills && python scripts/cli.py login
```

**xiaohongshu-skills not found:**
Make sure you cloned to `~/xiaohongshu-skills`. Or edit the `XHS_SKILLS_DIR` path at the top of `publish_xiaohongshu.py`.

**Chrome extension not working:**
Make sure Chrome is open and the extension is loaded from `~/xiaohongshu-skills/extension/`.
