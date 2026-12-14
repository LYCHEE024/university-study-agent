# Notion Integration Setup Guide

## 📚 Complete Setup Instructions

Follow these steps to export your bilingual learning documents to Notion.

---

## Step 1: Create Notion Integration (5 minutes)

### 1.1 Go to Notion Integrations Page
Visit: **https://www.notion.so/my-integrations**

### 1.2 Create New Integration
1. Click **"+ New integration"**
2. Fill in the form:
   - **Name**: "University Study Agent" (or any name you like)
   - **Logo**: Optional
   - **Associated workspace**: Select your workspace
   - **Type**: Internal integration
3. Click **"Submit"**

### 1.3 Copy Your Integration Token
1. On the next page, you'll see **"Internal Integration Token"**
2. Click **"Show"** then **"Copy"**
3. It looks like: `secret_XXXXXXXXXXXXXXXXXXXXXXXXXXXX`
4. **Save this token securely** - you'll need it in Step 3

---

## Step 2: Create Notion Database (10 minutes)

### 2.1 Create a New Database in Notion
1. Open your Notion workspace
2. Click **"+ New page"**
3. Type `/database` and select **"Table - Inline"**
4. Name it: **"University Learning Documents"** (or any name you like)

### 2.2 Add Custom Properties
Click **"+ New property"** for each of these:

| Property Name | Type | Options |
|--------------|------|---------|
| **Name** | Title | (auto-created) |
| **Subject** | Text | - |
| **Week** | Number | Format: Number |
| **Language** | Select | Options: Chinese, English, Bilingual |
| **Status** | Select | Options: Draft, Reviewed, Published |
| **Generated At** | Date | - |
| **Page Count** | Number | Format: Number |
| **Coverage** | Number | Format: Percent |

### 2.3 Connect Integration to Database
1. Click **"..."** (three dots) at top-right of your database
2. Select **"Add connections"**
3. Find and select **"University Study Agent"** (your integration name)
4. Click **"Confirm"**

✅ Your integration now has permission to write to this database!

### 2.4 Copy Database ID
1. Click **"Share"** → **"Copy link"**
2. The URL looks like:
   ```
   https://www.notion.so/workspace/XXXXXX?v=YYYYYY
                              ^^^^^^
                         This is your database ID!
   ```
3. Extract the **32-character hex string** (letters and numbers, with or without dashes)
4. Example: `a1b2c3d4e5f6789012345678901234ab`

---

## Step 3: Configure Environment Variables

### 3.1 Edit `.env` File
Open `/Users/yuzhe/Desktop/university-study-agent/backend/.env`

Add these two lines at the end:

```bash
# Notion Integration
NOTION_API_TOKEN=secret_XXXXXXXXXXXXXXXXXXXXXXXXXXXX
NOTION_DATABASE_ID=a1b2c3d4e5f6789012345678901234ab
```

Replace:
- `secret_XXX...` with your actual token from Step 1.3
- `a1b2c3d4...` with your actual database ID from Step 2.4

### 3.2 Save and Close

---

## Step 4: Test Export (5 minutes)

### 4.1 Test with 1 Page First
```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend
source venv/bin/activate
python export_to_notion.py --md data/comprehensive_learning/bilingual-comp-ad612f2d.md --pages 1
```

Expected output:
```
================================================================================
📚 NOTION EXPORT - Bilingual Learning Document
================================================================================

🔒 GUARANTEE: ALL content will be preserved - no words deleted or omitted

📄 Filtered to pages: 1

🔄 Converting markdown to Notion blocks...
✅ Converted to 15 Notion blocks

🔗 Connecting to Notion...
✅ Connected to Notion API

📝 Creating Notion page: Applied Corporate Finance - Week 2
   Subject: 25557 Applied Corporate Finance
   Week: 2
   Pages: 1
   Blocks: 15

⬆️  Uploading to Notion...

================================================================================
✅ SUCCESS - Document exported to Notion!
================================================================================

🔗 Notion Page URL:
   https://notion.so/a1b2c3d4e5f6789012345678901234ab

📊 Stats:
   - Total Blocks: 15
   - All Content Preserved: ✅
   - Words Deleted: 0
   - Words Omitted: 0

================================================================================
```

### 4.2 Check Your Notion Workspace
1. Go to your **"University Learning Documents"** database
2. You should see a new row with **"Applied Corporate Finance - Week 2"**
3. Click to open and verify the content looks good!

### 4.3 Test with Multiple Pages
```bash
python export_to_notion.py --md data/comprehensive_learning/bilingual-comp-ad612f2d.md --pages 25-32
```

This will export the Sour Cactus case study pages.

---

## Step 5: Full Export

Once you're happy with the test, export all pages:

```bash
python export_to_notion.py --md data/comprehensive_learning/bilingual-comp-ad612f2d.md
```

This will:
- Convert all 55 pages to Notion blocks
- Upload in batches (100 blocks per request)
- Take about 2-3 minutes
- Preserve **every single word**

---

## Troubleshooting

### Error: "Notion API token required"
**Solution**: Check that `NOTION_API_TOKEN` is set in `.env`

```bash
# Verify env var
grep NOTION_API_TOKEN .env
```

### Error: "Database not found" or "Access denied"
**Solution**:
1. Check that `NOTION_DATABASE_ID` is correct in `.env`
2. Verify you connected the integration to your database (Step 2.3)

### Error: "Rate limit exceeded"
**Solution**: The script already includes rate limiting. If you still hit this:
- Wait 1 minute
- Try again - the script will resume where it left off

### Content looks weird in Notion
**Solution**:
- Check that your database has all required properties (Step 2.2)
- Some properties might display as "Empty" if metadata is missing - this is OK

### Want to delete a test page?
**Solution**:
- Open the page in Notion
- Click **"..."** → **"Delete"**
- Or run this command (replace PAGE_ID with the actual ID):

```python
from app.services.notion_service import NotionService
notion = NotionService()
notion.delete_page("PAGE_ID")
```

---

## Advanced Usage

### Export Only Specific Pages
```bash
# Single page
python export_to_notion.py --md data/...md --pages 25

# Page range
python export_to_notion.py --md data/...md --pages 1-10

# Multiple ranges (run multiple times)
python export_to_notion.py --md data/...md --pages 1-20
python export_to_notion.py --md data/...md --pages 21-40
```

### Custom Title
```bash
python export_to_notion.py --md data/...md --title "Week 2 - Corporate Finance Review"
```

### Manual Token/Database Override
```bash
python export_to_notion.py \
  --md data/...md \
  --token secret_YOUR_TOKEN \
  --database-id YOUR_DATABASE_ID
```

---

## What Gets Exported?

### Content Structure
```
📄 Page in Notion Database
├── Properties (Metadata)
│   ├── Subject: Applied Corporate Finance
│   ├── Week: 2
│   ├── Language: Bilingual
│   ├── Status: Draft
│   ├── Generated At: 2024-01-07
│   ├── Page Count: 55
│   └── Coverage: 16.6%
│
└── Content Blocks (ALL preserved!)
    ├── Heading 1: 第1页: Introduction
    ├── Paragraph: 同学们好，欢迎回到...
    ├── Heading 2: Where This Fits
    ├── Paragraph: 让我们先看看...
    ├── Bulleted List: • Key point 1
    ├── Bulleted List: • Key point 2
    └── ... (all content blocks)
```

### Formatting Preserved
- ✅ All headings (H1, H2, H3)
- ✅ All paragraphs (complete, uncut)
- ✅ All lists (bulleted, numbered)
- ✅ All quotes
- ✅ All code blocks
- ✅ Chinese and English text
- ✅ Mathematical formulas
- ✅ Technical terms

### What's NOT Included (Yet)
- ❌ Bold/italic formatting (all text is plain)
- ❌ Callouts (rendered as paragraphs)
- ❌ Toggles (all content is visible)
- ❌ Images (not in MD file)

**Note**: Phase 5 enhancement will add callouts, toggles, and better formatting!

---

## Next Steps

Once you verify the export works:

1. **Phase 5: Enhanced Formatting** (30 min)
   - Add callouts for key concepts
   - Add toggles for collapsible sections
   - Add dividers between pages
   - Better visual hierarchy

2. **Automated Export**
   - Add to your generation pipeline
   - Auto-export after each generation

3. **Multi-Document Support**
   - Export multiple weeks at once
   - Organize by subject/week

Ready to enhance formatting? Let me know!
