"""
Test Adaptive Context Window Approach - Option D
Measures time consumption for lightweight content classification
"""
import sys
from pathlib import Path
import time
import re

sys.path.insert(0, str(Path(__file__).parent))

from app.services.pdf_processor import PDFProcessor
from app.services.ocr_service import OCRService


class AdaptiveContextAnalyzer:
    """Lightweight content classifier for adaptive context windows"""

    def __init__(self):
        self.question_keywords = [
            'calculate', 'compute', 'determine', 'find', 'what is', 'how much',
            'required', 'prepare', 'show', 'illustrate', 'exercise', 'problem'
        ]
        self.table_indicators = [
            'total', 'amount', 'balance', 'summary', 'answer', 'solution'
        ]

    def classify_page(self, page: dict) -> str:
        """
        Classify page type using simple heuristics (NO LLM)

        Returns: 'question', 'answer_table', 'explanation', 'mixed'
        """
        # Extract text
        text_blocks = []
        has_table = False

        for block in page.get('content_blocks', []):
            if block['type'] in ['paragraph', 'heading', 'title', 'list_item']:
                text_blocks.append(block.get('text', '').lower())
            elif block['type'] == 'image':
                ocr_text = block.get('ocr_text', '').lower()
                # Check if it's a table (many numbers in structured format)
                numbers = re.findall(r'\$?[\d,]+\.?\d*', ocr_text)
                if len(numbers) > 10:  # Likely a table
                    has_table = True
                    text_blocks.append(ocr_text)

        full_text = ' '.join(text_blocks)

        # Count question indicators
        question_score = sum(1 for kw in self.question_keywords if kw in full_text)

        # Count table indicators
        table_score = sum(1 for kw in self.table_indicators if kw in full_text)
        numbers = re.findall(r'\$?[\d,]+\.?\d*', full_text)

        # Classification logic
        if has_table and len(numbers) > 15:
            return 'answer_table'
        elif question_score >= 2:
            return 'question'
        elif len(full_text) > 500:
            return 'explanation'
        else:
            return 'mixed'

    def determine_context_window(
        self,
        page_num: int,
        page_type: str,
        total_pages: int
    ) -> tuple:
        """
        Determine context window based on page type

        Returns: (start_page, end_page)
        """
        if page_type == 'question':
            # Questions need to see FORWARD for answers
            start = max(1, page_num - 3)
            end = min(total_pages, page_num + 10)
        elif page_type == 'answer_table':
            # Answer tables need to see BACKWARD for questions
            start = max(1, page_num - 10)
            end = min(total_pages, page_num + 3)
        elif page_type == 'explanation':
            # Explanations use smaller window
            start = max(1, page_num - 5)
            end = min(total_pages, page_num + 5)
        else:  # mixed
            # Default medium window
            start = max(1, page_num - 7)
            end = min(total_pages, page_num + 7)

        return (start, end)

    def analyze_document_fast(self, processed_data: dict) -> dict:
        """
        Analyze entire document with lightweight classification

        Returns: dict with page classifications and context windows
        """
        pages = processed_data.get('pages', [])
        total_pages = len(pages)

        results = {
            'total_pages': total_pages,
            'page_classifications': {},
            'context_windows': {},
            'statistics': {
                'question': 0,
                'answer_table': 0,
                'explanation': 0,
                'mixed': 0
            }
        }

        # Classify all pages
        for page in pages:
            page_num = page['page_number']
            page_type = self.classify_page(page)

            results['page_classifications'][page_num] = page_type
            results['statistics'][page_type] += 1

            # Determine context window
            start, end = self.determine_context_window(page_num, page_type, total_pages)
            results['context_windows'][page_num] = {
                'start': start,
                'end': end,
                'size': end - start + 1,
                'type': page_type
            }

        return results


def test_adaptive_context_time():
    """Test time consumption of adaptive context window approach"""

    pdf_path = "data/uploads/ad612f2d-d206-4f62-9d23-4ebcb69dfb34.pdf"

    print("=" * 80)
    print("OPTION D: ADAPTIVE CONTEXT WINDOW - TIME MEASUREMENT")
    print("=" * 80)

    # Step 1: Process PDF (existing step, baseline)
    print("\n📄 Step 1: Processing PDF (baseline - always needed)...")
    start_time = time.time()

    ocr_service = OCRService()
    pdf_processor = PDFProcessor(ocr_service)
    processed_data = pdf_processor.process_pdf_comprehensive(pdf_path)

    pdf_time = time.time() - start_time
    print(f"✅ PDF processing: {pdf_time:.2f} seconds")
    print(f"   Total pages: {len(processed_data['pages'])}")

    # Step 2: Adaptive context analysis (NEW step)
    print("\n🔍 Step 2: Adaptive context analysis (NEW - Option D overhead)...")
    start_time = time.time()

    analyzer = AdaptiveContextAnalyzer()
    analysis = analyzer.analyze_document_fast(processed_data)

    analysis_time = time.time() - start_time
    print(f"✅ Analysis time: {analysis_time:.2f} seconds")

    # Show results
    print("\n" + "=" * 80)
    print("CLASSIFICATION RESULTS")
    print("=" * 80)

    print(f"\nPage Type Distribution:")
    for page_type, count in analysis['statistics'].items():
        print(f"  {page_type:15s}: {count:3d} pages")

    # Check specific pages
    print("\n" + "=" * 80)
    print("CRITICAL PAGES - Sour Cactus Case Study")
    print("=" * 80)

    for page_num in [24, 25, 26, 32]:
        if page_num in analysis['page_classifications']:
            page_type = analysis['page_classifications'][page_num]
            window = analysis['context_windows'][page_num]

            print(f"\nPage {page_num}:")
            print(f"  Classification: {page_type}")
            print(f"  Context window: pages {window['start']}-{window['end']} ({window['size']} pages)")

            # Check if page 32 visible from page 25
            if page_num == 25:
                if window['start'] <= 32 <= window['end']:
                    print(f"  ✅ Page 32 IS VISIBLE from page 25!")
                else:
                    print(f"  ❌ Page 32 NOT VISIBLE from page 25")

            # Check if page 25 visible from page 32
            if page_num == 32:
                if window['start'] <= 25 <= window['end']:
                    print(f"  ✅ Page 25 IS VISIBLE from page 32!")
                else:
                    print(f"  ❌ Page 25 NOT VISIBLE from page 32")

    # Time summary
    print("\n" + "=" * 80)
    print("TIME CONSUMPTION ANALYSIS")
    print("=" * 80)

    print(f"\nPDF Processing (baseline):     {pdf_time:.2f} seconds")
    print(f"Adaptive Analysis (Option D):  {analysis_time:.2f} seconds")
    print(f"Total overhead:                {analysis_time:.2f} seconds")
    print(f"\nOverhead per page:             {analysis_time / len(processed_data['pages']):.3f} seconds/page")

    # Compare with other approaches
    print("\n" + "=" * 80)
    print("COMPARISON WITH OTHER APPROACHES")
    print("=" * 80)

    total_pages = len(processed_data['pages'])

    print(f"\nEstimated time for {total_pages} pages:")
    print(f"  Option D (Adaptive):       ~{analysis_time:.1f}s  (heuristic classification)")
    print(f"  Option 2 (LLM):            ~{total_pages * 2:.1f}s  (2s per page × {total_pages})")
    print(f"  Option 4 (Hybrid):         ~{total_pages * 0.5:.1f}s  (0.5s per page × {total_pages})")
    print(f"  Fixed ±7 window:           ~0s     (no overhead, but breaks for large case studies)")

    print("\n" + "=" * 80)
    print("CONCLUSION")
    print("=" * 80)

    print(f"\nOption D is {total_pages * 2 / analysis_time:.0f}× FASTER than Option 2 (LLM)")
    print(f"Option D overhead: {analysis_time:.2f}s one-time cost")
    print(f"Accuracy: Depends on heuristics (not as smart as LLM, but practical)")

    return analysis


if __name__ == "__main__":
    analysis = test_adaptive_context_time()
