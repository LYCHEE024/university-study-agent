# Frontend Implementation Plan - Detailed Execution Guide

**For:** Yuzhe
**Date:** 2026-01-24
**Project:** Magic Learning Production Frontend

---

## Current Status Assessment

### ✅ What Already Exists:
1. **Backend API** - FastAPI server running at port 8000
2. **Upload System** - `/api/upload/ppt` endpoint working
3. **Generation System** - `/api/comprehensive-learning/generate` endpoint working
4. **Progress Tracking** - Database fields for progress_percentage, current_step, pages_processed
5. **Frontend Scaffold** - Next.js 16.1.4 running (currently broken, needs rebuild)

### ❌ What's Missing (Per Your Instruction):
1. Auto-extraction of Week Number and Lecture Name
2. Tranche-aware progress visualization
3. 10/60/30 Study Interface
4. Text highlighting with "Ask Magic Tutor"
5. AI Tutor integration with page context
6. Virtual scrolling for 60+ pages
7. Persistence across refreshes

---

## Implementation Plan

### Phase 1: Fix & Rebuild Frontend Foundation (1-2 hours)

**Goal:** Get a clean, working Next.js frontend

**Tasks:**
1. Delete broken frontend, start fresh
2. Initialize Next.js 14+ with App Router
3. Install dependencies: TanStack Query, Lucide React, Radix UI
4. Create basic routing structure
5. Test connection to existing backend API

**Questions I Have:**
- Q1: Should I delete the current broken frontend completely and start fresh, or try to fix it?
- Q2: Do you want to keep the existing API endpoints (`/api/comprehensive-learning/generate`) or create new ones as described in your instruction (`/api/generate`)?

---

### Phase 2: Auto-Extraction & Enhanced Upload (2-3 hours)

**Goal:** Automatically extract Week Number and Lecture Name from uploaded files

**Current State:**
- Backend already extracts pages and detects language
- Week number is manually input by user

**What Needs to Be Built:**
1. **Backend Enhancement:**
   - Add LLM call to extract Week Number from first page
   - Add LLM call to extract Lecture Name/Subject from first page
   - Store in database: `extracted_week_number`, `extracted_lecture_name`
   - Update `/api/upload/{upload_id}/status` to return these fields

2. **Frontend Enhancement:**
   - Display extracted info on upload page
   - Allow user to override if extraction is wrong
   - Pre-fill generation form with extracted values

**Questions I Have:**
- Q3: Should the auto-extraction happen during file upload (15% stage) or as a separate step?
- Q4: If extraction fails or is unclear, should we still allow manual input as fallback?

---

### Phase 3: Tranche-Aware Progress Visualization (3-4 hours)

**Goal:** Show detailed progress with tranche information

**Current State:**
- Progress tracking exists but doesn't show tranche details clearly
- Current step shows "Tranche 1/3" but not detailed enough

**What Needs to Be Built:**
1. **Backend Enhancement:**
   - Modify progress tracking to store tranche-level details
   - Add fields: `current_tranche`, `total_tranches`, `tranche_pages_processed`
   - Update progress callback to report per-tranche progress

2. **Frontend Components:**
   - **Stage 1 Indicator:** "Semantic Analysis & Case Study Clustering" (15%)
   - **Stage 2 Indicator:** "Tranche Processing" with individual tranche cards
     - Show: "Tranche 2 of 4: Pages 31-60 (45% complete)"
   - **Stage 3 Indicator:** "Bilingual Markdown Finalization" (95-100%)
   - **Live Logs Window:** Scrollable terminal showing backend output

**Questions I Have:**
- Q5: For "Live Logs," do you want me to tail the actual backend log file, or create a new logging endpoint?
- Q6: Should the tranche visualization show estimated time per tranche, or just overall ETA?

---

### Phase 4: 10/60/30 Study Interface (5-6 hours)

**Goal:** Build the main study dashboard with three panes

#### 4A. Navigation Pane (10% Width)

**What Needs to Be Built:**
1. Vertical list of page numbers (1-65)
2. Visual grouping based on `_coverage.json`
3. Highlight current page
4. Click to jump to page

**Questions I Have:**
- Q7: The `_coverage.json` file - does it already contain case study cluster information, or do I need to add that?
- Q8: How should clusters be visually grouped? Different colors? Indentation? Brackets?

#### 4B. Content Pane (60% Width)

**What Needs to Be Built:**
1. Markdown renderer with academic typography
2. Virtual scrolling for 60+ pages
3. Text selection/highlighting system
4. "Ask Magic Tutor" button on text selection

**Questions I Have:**
- Q9: Should the markdown render ALL pages at once (with virtual scrolling), or load pages on-demand?
- Q10: For text highlighting - should highlights persist across sessions, or just temporary for asking questions?

#### 4C. AI Tutor Pane (30% Width)

**What Needs to Be Built:**
1. Chat interface
2. Integration with existing `/api/chat/message` endpoint
3. Send highlighted text + page context
4. Display responses with strict persona (no uncertainty)

**Questions I Have:**
- Q11: The existing chat system already exists - should I use it as-is, or modify it to enforce the "no uncertainty" rules more strictly?
- Q12: When user highlights text, should the AI automatically receive the ENTIRE page content as context, or just the highlighted portion?

---

### Phase 5: Persistence & State Management (2-3 hours)

**Goal:** Maintain state across page refreshes

**What Needs to Be Built:**
1. File-based job tracking: `data/jobs.json`
2. Store: upload_id, doc_id, status, progress, current_page
3. On page load, check `jobs.json` and resume state
4. TanStack Query for polling and caching

**Questions I Have:**
- Q13: Should `jobs.json` be managed by backend or frontend?
- Q14: How long should we keep job history? Forever, or clean up after completion?

---

### Phase 6: Integration & Testing (3-4 hours)

**Goal:** Connect all pieces and test end-to-end

**Tasks:**
1. Test upload → auto-extraction → generation → study flow
2. Test text highlighting → AI tutor interaction
3. Test page navigation and virtual scrolling
4. Test persistence across refreshes
5. Test with multiple concurrent generations

---

## Critical Questions Summary

1

---

## Estimated Timeline

| Phase | Time | Dependencies |
|-------|------|--------------|
| Phase 1: Fix Frontend | 1-2h | None |
| Phase 2: Auto-Extraction | 2-3h | Phase 1 |
| Phase 3: Tranche Progress | 3-4h | Phase 1 |
| Phase 4: Study Interface | 5-6h | Phase 1, 2 |
| Phase 5: Persistence | 2-3h | Phase 1 |
| Phase 6: Testing | 3-4h | All phases |

**Total:** 16-22 hours of focused development

---

## What I Need From You, Yuzhe:

1. **Answer the 14 questions above** - this will clarify the exact implementation
2. **Priority order** - which phase should I start with first?
3. **Testing approach** - should I test each phase before moving to next, or build everything then test?

Once you answer these questions, I can start implementation immediately without breaking anything.
