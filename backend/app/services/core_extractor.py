"""
Core Explanation Extractor

Extracts core/essential explanations from comprehensive Magic Learning content.
Core content includes: definitions, formulas, key concepts, figure/table data
Excludes: analogies, extended examples, scaffolding, detailed walkthroughs
"""

import re
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class CoreExtractor:
    """
    Extracts core explanations from comprehensive learning content
    """

    def __init__(self, llm_service):
        self.llm_service = llm_service
        logger.info("CoreExtractor initialized")

    def extract_core(self, comprehensive_content: str, page_number: int) -> str:
        """
        Extract core explanation from comprehensive content

        Args:
            comprehensive_content: Full Magic Learning content for a page
            page_number: Page number being processed

        Returns:
            Core explanation (condensed, essential content only)
        """
        logger.info(f"Extracting core explanation for page {page_number}")

        # Build extraction prompt
        prompt = self._build_extraction_prompt(comprehensive_content, page_number)

        # Use LLM to extract core content
        core_content = self.llm_service.generate_text(
            prompt=prompt,
            max_tokens=2000,  # Core should be shorter
            temperature=0.3   # More deterministic
        )

        logger.info(f"Core extraction completed for page {page_number}")
        return core_content

    def _build_extraction_prompt(self, comprehensive_content: str, page_number: int) -> str:
        """Build prompt for core extraction"""

        prompt = f"""你是一个内容提炼专家。你的任务是从综合学习材料中提取核心解释 (Core Explanation)。

**输入内容**:
以下是第{page_number}页的完整综合学习材料（包含详细解释、类比、示例等）：

---
{comprehensive_content}
---

**你的任务**:
提取核心解释 (Core Explanation)，保留以下内容：

✅ 必须保留 (MUST KEEP):
1. **术语定义** - 所有关键术语及其定义（中英双语）
2. **核心概念** - 主要概念的简洁解释（1-2句话）
3. **公式** - 所有公式及变量说明
4. **图表数据** - 图表/表格中的关键数字和含义（简洁版本）
5. **关键关系** - 概念之间的重要联系
6. **PPT原始内容** - 直接来自PPT的所有信息

❌ 必须删除 (MUST REMOVE):
1. **类比和比喻** - 删除所有"就像..."、"类似于..."的类比
2. **详细示例** - 删除扩展的案例分析和详细计算步骤
3. **脚手架内容** - 删除"为什么重要"、"现实世界联系"等引导性内容
4. **重复解释** - 删除同一概念的多次解释
5. **考试技巧** - 删除考试准备、学习建议等元内容

**输出格式要求**:
1. 保持markdown格式
2. 使用清晰的标题结构（## 和 ###）
3. 保持双语术语格式：中文术语 (English Term, ABBR)
4. 简洁但完整 - 确保覆盖PPT的所有核心内容
5. 长度：原内容的30-40%

**输出示例结构**:

## Page {page_number}: [标题]

### 核心概念

[简洁定义关键术语和概念]

### 公式

[列出所有公式及变量说明]

### 图表数据

[简洁说明图表中的关键数字和含义]

### 关键要点

[列出3-5个核心要点]

---

现在，请提取第{page_number}页的核心解释：
"""

        return prompt

    def extract_core_from_document(self, full_document: str) -> str:
        """
        Extract core explanations from entire document

        Args:
            full_document: Full Magic Learning document (all pages)

        Returns:
            Core document with all pages condensed
        """
        logger.info("Extracting core from full document")

        # Split document by pages
        pages = self._split_by_pages(full_document)

        # Extract core for each page
        core_pages = []
        for page_num, page_content in pages:
            core_content = self.extract_core(page_content, page_num)
            core_pages.append(core_content)

        # Combine all core pages
        core_document = "\n\n---\n\n".join(core_pages)

        logger.info(f"Core extraction completed for {len(pages)} pages")
        return core_document

    def _split_by_pages(self, full_document: str) -> List[tuple]:
        """
        Split document into individual pages

        Returns:
            List of (page_number, page_content) tuples
        """
        pages = []

        # Match "## Page X:" pattern
        page_pattern = r'## Page (\d+):'
        matches = list(re.finditer(page_pattern, full_document))

        for i, match in enumerate(matches):
            page_num = int(match.group(1))
            start_pos = match.start()

            # Find end position (start of next page or end of document)
            if i < len(matches) - 1:
                end_pos = matches[i + 1].start()
            else:
                end_pos = len(full_document)

            page_content = full_document[start_pos:end_pos].strip()
            pages.append((page_num, page_content))

        return pages

    def get_coverage_stats(self, comprehensive_content: str, core_content: str) -> Dict:
        """
        Calculate coverage statistics

        Returns:
            Dict with word count, compression ratio, etc.
        """
        comp_words = len(comprehensive_content.split())
        core_words = len(core_content.split())

        compression_ratio = (core_words / comp_words * 100) if comp_words > 0 else 0

        return {
            "comprehensive_words": comp_words,
            "core_words": core_words,
            "compression_ratio": f"{compression_ratio:.1f}%",
            "words_removed": comp_words - core_words
        }
