# Frontend Testing Guide - Validation System

## System Status ✅

**Backend:** Running on `http://localhost:8000`
**Frontend:** Running on `http://localhost:3000`
**API Connection:** Fixed and working

---

## What's Ready to Test

The validation system is now integrated and ready to test through the frontend:

### 1. Backend with Validation System
- ✅ Content Accuracy Validator (detects assumptions and number mismatches)
- ✅ Self-Correction Service (regenerates with explicit data)
- ✅ Integrated into bilingual generator
- ✅ API endpoints working

### 2. Frontend Configuration
- ✅ API client pointing to correct backend (port 8000)
- ✅ Document list endpoint working
- ✅ Document detail endpoint working
- ✅ Can fetch and display documents

---

## How to Test the Validation System

### Step 1: Access the Frontend

Open your browser and go to:
```
http://localhost:3000
```

### Step 2: Navigate to Library

Click on "Library" or go to:
```
http://localhost:3000/library
```

You should see a list of documents including:
- **bilingual-comp-cd6cccbd-9980-4e32-bad6-788a3ed9f756** (COGS assumption issue)
- **bilingual-comp-ad612f2d-d206-4f62-9d23-4ebcb69dfb34** (OCR failure issue)

### Step 3: View Existing Documents

Click on any document to view it. These documents were generated BEFORE the validation system was implemented, so they may contain:
- ❌ Assumption language ("应该是", "可能是", etc.)
- ❌ Number mismatches (e.g., COGS=$1,110,000 instead of $995,000)
- ❌ Fabricated numbers

### Step 4: Generate New Documents with Validation

To test the validation system, you need to **regenerate** the problematic documents:

**Option A: Via Backend Script**
```bash
cd /Users/yuzhe/Desktop/university-study-agent/backend

# Edit generate_bilingual_version.py
# Change UPLOAD_ID to one of the problematic documents:
# - cd6cccbd-9980-4e32-bad6-788a3ed9f756 (COGS issue)
# - ad612f2d-d206-4f62-9d23-4ebcb69dfb34 (OCR issue)

venv/bin/python generate_bilingual_version.py
```

**Option B: Via Frontend Upload (if implemented)**
- Upload a new PPT/PDF file
- The validation system will automatically check the generated content
- Any errors will be auto-corrected

### Step 5: Monitor Validation Logs

While generation is running, monitor the logs:
```bash
tail -f /tmp/backend.log
```

Look for validation messages:
```
Page X: Validating content accuracy...
Page X: ✅ Validation PASSED (Quality: 95.0%)
```

Or if errors are detected:
```
Page X: ❌ Validation FAILED (2 errors)
  - ASSUMPTION_LANGUAGE: Found assumption phrase: '可能是'
  - NUMBER_NOT_IN_SOURCE: Number '$1,110,000' not found in source data
Page X: Attempting self-correction...
Page X: ✅ Self-correction SUCCESSFUL (Quality: 100.0%)
```

### Step 6: Compare Old vs New Documents

After regeneration, compare the old and new versions:

**Old Document (cd6cccbd):**
- Search for "Table 2.6" or "COGS"
- Should show: "COGS is 60% of sales = $1,110,000" ❌

**New Document (after validation):**
- Search for "Table 2.6" or "COGS"
- Should show: "Table 2.6 shows COGS = $995,000" ✅
- No assumption language
- All numbers match source

---

## Testing Checklist

### Backend API Tests

Test the API endpoints directly:

```bash
# 1. Health check
curl http://localhost:8000/health

# 2. List all documents
curl http://localhost:8000/api/comprehensive-learning/ | python3 -m json.tool

# 3. Get specific document
curl http://localhost:8000/api/comprehensive-learning/bilingual-comp-cd6cccbd-9980-4e32-bad6-788a3ed9f756 | python3 -m json.tool | head -100

# 4. Check for assumption language in old document
curl -s http://localhost:8000/api/comprehensive-learning/bilingual-comp-cd6cccbd-9980-4e32-bad6-788a3ed9f756 | grep -o "应该是\|可能是\|假设\|估计"
```

### Frontend Tests

1. **Library Page**
   - [ ] Can see list of documents
   - [ ] Documents show correct metadata (title, pages, date)
   - [ ] Can click on a document to view it

2. **Document Viewer**
   - [ ] Document content loads correctly
   - [ ] Can navigate between pages
   - [ ] Markdown renders properly
   - [ ] Images display correctly

3. **Search Functionality**
   - [ ] Can search for specific terms (e.g., "COGS", "Table 2.6")
   - [ ] Search highlights results
   - [ ] Can jump to search results

4. **Chat Interface** (if implemented)
   - [ ] Can ask questions about the document
   - [ ] Chatbot responds with context
   - [ ] Can highlight text and ask questions

---

## Expected Validation Results

### Document: cd6cccbd (COGS Assumption Issue)

**Before Validation:**
```
Table 2.6显示了Sour Cactus Tequila项目的现金流分析。根据60%的比例计算，
COGS应该是$1,110,000（$1,850,000 × 60%）...
```
❌ Uses assumption language: "应该是"
❌ Calculates COGS instead of using table value

**After Validation:**
```
Table 2.6显示了Sour Cactus Tequila项目的现金流分析。根据表格数据，
COGS为$995,000，销售收入为$1,850,000...
```
✅ No assumption language
✅ Uses actual table value: $995,000

### Document: ad612f2d (OCR Failure Issue)

**Before Validation:**
```
假设收入为$2,000,000，COGS大约为$1,200,000...
```
❌ Uses assumption language: "假设", "大约"
❌ Fabricates numbers not in source

**After Validation:**
```
根据页面内容，本页讨论了现金流分析的概念框架...
```
✅ No fabricated numbers
✅ Explains conceptually when data unavailable

---

## Troubleshooting

### Issue: Frontend can't connect to backend

**Symptom:** Console errors showing "Failed to fetch"

**Solution:**
```bash
# Check backend is running
curl http://localhost:8000/health

# If not running, start it
cd /Users/yuzhe/Desktop/university-study-agent/backend
venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Issue: Frontend shows old data

**Symptom:** Documents still show assumption language after regeneration

**Solution:**
1. Clear browser cache (Cmd+Shift+R on Mac)
2. Check if new document was actually generated:
   ```bash
   ls -lt data/comprehensive_learning/bilingual-comp-*.md | head -5
   ```
3. Verify the document in the database was updated

### Issue: Validation not triggering

**Symptom:** No validation logs during generation

**Solution:**
1. Check backend logs for errors:
   ```bash
   tail -50 /tmp/backend.log
   ```
2. Verify validation services are imported:
   ```bash
   grep -n "ContentAccuracyValidator\|SelfCorrectionService" app/services/bilingual_generator_async.py
   ```

---

## Next Steps After Testing

1. **Verify Quality Improvements**
   - Compare old vs new documents
   - Check for assumption language
   - Verify number accuracy

2. **Adjust Thresholds** (if needed)
   - Quality score thresholds
   - Error severity levels
   - Max correction attempts

3. **Add Frontend Features** (future)
   - Display validation status badges
   - Show quality scores
   - Highlight pages that required correction
   - Show validation reports

---

## Quick Reference

**Backend URL:** `http://localhost:8000`
**Frontend URL:** `http://localhost:3000`
**API Docs:** `http://localhost:8000/docs`

**Key Files:**
- Backend: `/Users/yuzhe/Desktop/university-study-agent/backend/`
- Frontend: `/Users/yuzhe/Desktop/university-study-agent/frontend/`
- Logs: `/tmp/backend.log`

**Test Documents:**
- cd6cccbd-9980-4e32-bad6-788a3ed9f756 (COGS issue)
- ad612f2d-d206-4f62-9d23-4ebcb69dfb34 (OCR issue)

---

## Summary

✅ **Backend:** Running with validation system integrated
✅ **Frontend:** Running and connected to backend
✅ **API:** All endpoints working correctly
✅ **Ready:** System is ready for testing

**To test validation:**
1. Open `http://localhost:3000/library`
2. View existing documents (will have errors)
3. Regenerate documents using backend script
4. Compare old vs new versions
5. Verify no assumption language and correct numbers
