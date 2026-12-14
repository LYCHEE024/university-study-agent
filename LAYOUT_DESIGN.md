1# Frontend Layout Design

## Overall Structure: 50/50 Vertical Split

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           HEADER (Fixed Height)                          │
│  [← Back to Library]  Magic Learning Study Interface    Page X of Y     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│                         TOP SECTION (50% Height)                         │
│                    3 Horizontal Panels Side-by-Side                      │
│                                                                           │
│  ┌────┬──────────────────────────────────────────┬──────────────────┐  │
│  │    │                                           │                  │  │
│  │ N  │     MAGIC LEARNING CONTENT                │   MAGIC TUTOR    │  │
│  │ A  │     (Generated Explanations)              │   (Chat Panel)   │  │
│  │ V  │                                           │                  │  │
│  │    │  📚 Magic Learning Content (Page: X)     │  🤖 Magic Tutor  │  │
│  │ 5% │  ─────────────────────────────────────   │  ──────────────  │  │
│  │    │                                           │                  │  │
│  │ P  │  ## Page X                                │  [Chat Messages] │  │
│  │ a  │                                           │                  │  │
│  │ g  │  [Markdown rendered content with:]        │  [User can ask   │  │
│  │ e  │  - Headers                                │   questions]     │  │
│  │ s  │  - Paragraphs                             │                  │  │
│  │    │  - Lists                                  │  [Text input]    │  │
│  │ 1  │  - Tables                                 │  [Send button]   │  │
│  │ 2  │  - Code blocks                            │                  │  │
│  │ 3  │  - Math formulas                          │                  │  │
│  │ .  │                                           │                  │  │
│  │ .  │  [Scrollable content]                     │  [Scrollable]    │  │
│  │ .  │                                           │                  │  │
│  │ 65 │  [Text selection → "Ask Magic Tutor"]    │                  │  │
│  │    │                                           │                  │  │
│  └────┴──────────────────────────────────────────┴──────────────────┘  │
│                                                                           │
├───────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│                       BOTTOM SECTION (50% Height)                        │
│                      Original PPT/PDF Viewer                             │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  📄 Original Content (Page X)                                    │   │
│  │  ─────────────────────────────────────────────────────────────   │   │
│  │                                                                   │   │
│  │                                                                   │   │
│  │                    [PDF/PPT Page Image]                          │   │
│  │                                                                   │   │
│  │                    [Rendered as image from                       │   │
│  │                     backend API endpoint]                        │   │
│  │                                                                   │   │
│  │                    [Scrollable if needed]                        │   │
│  │                                                                   │   │
│  │                                                                   │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                           │
└───────────────────────────────────────────────────────────────────────────┘
```

## Panel Widths (Top Section)

```
┌────┬──────────────────────────────────────────┬──────────────────┐
│ 5% │              65%                         │       30%        │
│Nav │         Magic Learning                   │   Magic Tutor    │
└────┴──────────────────────────────────────────┴──────────────────┘
```

## Key Features

### 1. Page Navigator (5% - Left Panel)
- Vertical list of page numbers (1, 2, 3, ..., 65)
- Current page highlighted
- Click to navigate to any page
- Scrollable list
- Minimal width, just enough for page numbers

### 2. Magic Learning Content (65% - Center Panel)
- **Header**: Blue background with "📚 Magic Learning Content (Page: X)"
- **Content Area**:
  - Displays markdown-rendered explanations for current page
  - Supports: headers, paragraphs, lists, tables, code blocks, math
  - Text selection triggers "Ask Magic Tutor" button
  - Scrollable content
  - Updates when page changes

### 3. Magic Tutor Chat (30% - Right Panel)
- **Header**: Green background with "🤖 Magic Tutor"
- **Chat Area**:
  - Displays conversation history
  - User messages on right, AI responses on left
  - Scrollable chat history
- **Input Area**:
  - Text input field
  - Send button
  - Can pre-fill with selected text from Magic Learning

### 4. Original Content Viewer (50% - Bottom)
- **Header**: Purple background with "📄 Original Content (Page X)"
- **Content Area**:
  - Displays original PPT/PDF page as image
  - Fetched from backend API: `/api/document/{docId}/page/{pageNum}/image`
  - Centered and scaled to fit
  - Updates when page changes

## Color Scheme

- **Navigation Panel**: Gray background (#F3F4F6)
- **Magic Learning Header**: Blue (#EFF6FF with #1E3A8A text)
- **Magic Tutor Header**: Green (#F0FDF4 with #14532D text)
- **Original Content Header**: Purple (#FAF5FF with #581C87 text)
- **Content Areas**: White background
- **Borders**: Gray (#E5E7EB)

## Responsive Behavior

- Fixed 50/50 vertical split (no resizing)
- Fixed panel widths in top section (5%, 65%, 30%)
- All panels have independent scrolling
- Layout works on screens 1280px+ width

## State Management

### Global State (Zustand or Context):
- `currentPage`: number (1-65)
- `docId`: string (e.g., "bilingual-comp-c8c52d45")
- `uploadId`: string (extracted from docId)
- `totalPages`: number (default 65)
- `selectedText`: string | null (for Magic Tutor)

### Page Navigation Flow:
1. User clicks page number in Navigator
2. `currentPage` state updates
3. All three viewers react to state change:
   - Magic Learning fetches/displays new page content
   - Original Content fetches/displays new page image
   - Magic Tutor maintains context with new page number

## API Endpoints (Backend)

- `GET /api/documents/list` - List all documents
- `GET /api/document/{docId}` - Get document content (markdown)
- `GET /api/document/{docId}/page/{pageNum}/image` - Get page image
- `POST /api/chat/session` - Create chat session
- `POST /api/chat/message` - Send chat message

## Technology Stack

- **Framework**: Next.js 14 (App Router)
- **Styling**: Tailwind CSS
- **Markdown**: react-markdown + remark-gfm
- **State**: React Context or Zustand
- **HTTP**: fetch API or axios
- **Icons**: lucide-react

## File Structure

```
frontend/
├── app/
│   ├── layout.tsx                 # Root layout
│   ├── page.tsx                   # Home/Library page
│   └── study/
│       └── [docId]/
│           └── page.tsx           # Main study interface
├── components/
│   ├── study/
│   │   ├── PageNavigator.tsx      # Left 5% panel
│   │   ├── GeneratedContentViewer.tsx  # Center 65% panel
│   │   ├── OriginalContentViewer.tsx   # Bottom 50% panel
│   │   └── ChatPanel.tsx          # Right 30% panel
│   └── ui/
│       └── [shadcn components]
├── lib/
│   ├── api.ts                     # API client
│   └── store.ts                   # State management
└── types/
    └── index.ts                   # TypeScript types
```

---

**Does this layout match your requirements? Should I proceed with building it?**
