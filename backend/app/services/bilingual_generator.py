"""
Bilingual Generator - Quick implementation for Chinese bilingual learning materials
Generates Chinese explanations with preserved English technical terms
"""

from typing import Dict, List, Optional
from app.services.comprehensive_generator import ComprehensiveGenerator
from app.config.subject_config import SubjectConfig
import logging

logger = logging.getLogger(__name__)


class BilingualGenerator(ComprehensiveGenerator):
    """
    Generate bilingual (Chinese + English terms) comprehensive learning documents
    For overseas students who need Chinese explanations with English technical terms
    """

    def __init__(self, llm_service, image_descriptor, rag_service=None, subject_config: Optional[SubjectConfig] = None):
        super().__init__(llm_service, image_descriptor, rag_service, subject_config)
        logger.info("BilingualGenerator initialized for Chinese+English format")

    def _build_page_explanation_prompt(
        self,
        page_map: Dict,
        processed_page: Dict,
        context: Dict
    ) -> str:
        """Build bilingual prompt - Chinese with English technical terms"""

        # Get base content
        text_blocks = [
            block.get('text', '') for block in processed_page['content_blocks']
            if block['type'] in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']
        ]
        full_text = '\n\n'.join(text_blocks)

        # Get image info
        image_info = []
        for block in processed_page['content_blocks']:
            if block['type'] == 'image':
                ocr = block.get('ocr_text', 'No text')
                image_info.append(f"[Image with OCR text: {ocr[:50]}...]")

        # Get formula info
        formula_info = [
            block.get('text', '') for block in processed_page['content_blocks']
            if block['type'] == 'formula'
        ]

        # Get table info (INCLUDE FULL TABLE DATA)
        table_info = []
        for block in processed_page['content_blocks']:
            if block['type'] == 'table':
                markdown = block.get('markdown', '')
                if markdown:
                    table_info.append(f"[Table with {block.get('rows', 0)} rows × {block.get('columns', 0)} columns:\n{markdown}\n]")

        # Build context from previous pages
        previous_context = ""
        if context.get('previous_pages'):
            prev_titles = [p['title'] for p in context['previous_pages']]
            previous_context = f"\n**之前的页面 (Previous pages covered)**: {', '.join(prev_titles)}"

        # BILINGUAL PROMPT TEMPLATE
        prompt = f"""你是一位为海外留学生创建双语学习材料的教育专家。你正在为{context['subject']}第{context['week_number']}周创建综合学习材料。

{previous_context}

**关键要求 (CRITICAL REQUIREMENTS)**:

1. **语言**: 用中文写作所有解释，但在每个专业术语后保留英文术语
2. **术语格式**:
   - 首次提及专业术语: 中文术语 (English Term, ABBREVIATION)
   - 后续提及: 中文术语(ABBREVIATION) 或直接用 ABBREVIATION
   - 例如: 首次"净现值 (Net Present Value, NPV)"，后续"NPV"或"净现值(NPV)"
3. **公式**: 提供中文和英文双语版本，包含变量定义表
4. **货币**: 保持原始货币数字，只翻译货币名称 (如 $140,000 → $140,000美元)
5. **目标读者**: 需要同时掌握中英文术语的海外学生，为考试做准备
6. **自然表达**: 使用自然流畅的中文，而非直译

=== 第{page_map['page_number']}页: {page_map['title']} (Page {page_map['page_number']}: {page_map['title']}) ===

**本页完整内容 (FULL PAGE CONTENT)**:
{full_text if full_text else '(No text content)'}

**本页图片 (IMAGES ON THIS PAGE)**:
{chr(10).join(image_info) if image_info else 'No images'}

**本页公式 (FORMULAS ON THIS PAGE)**:
{chr(10).join(formula_info) if formula_info else 'No formulas'}

**结构化表格数据 (STRUCTURED TABLE DATA)**:
{chr(10).join(table_info) if table_info else 'No tables'}

**任务 (TASK)**: 按照教材风格写一份综合解释，使用纯文本格式：

**格式要求 (FORMAT REQUIREMENTS) - 绝对必须遵守:**
1. ❌ 绝对禁止使用任何markdown标记：
   - 不使用 ** (加粗)
   - 不使用 ### 或 ## (标题)
   - 不使用 --- 或 *** (分隔线)
   - 不使用 - [ ] (复选框)
2. ✅ 使用纯文本格式：
   - 用【】括号表示章节标题
   - 用 • 或数字表示列表
   - 段落之间用空行分隔
3. ✅ 示例对比：
   - ❌ 错误: **期限 (Maturity)**：
   - ✅ 正确: 期限 (Maturity)：
   - ❌ 错误: ## 1. 概念解释
   - ✅ 正确: 1. 概念解释

**CRITICAL - 像已出版的教材一样写作:**

你必须像一本已经出版、已经审稿完成的教材一样写作。

❌ 绝对禁止不确定的思考过程:
- 不要写"这可能是..."、"另一种解释是..."、"也许..."、"假设..."
- 不要写"这与...不符"然后尝试其他解释
- 不要展示多种猜测或试探性解释
- 不要表达困惑或不确定
- 不要写"但这样得到的结果又与...不符"

❌ 绝对禁止虚构数字和假设性例子:
- 只能使用PPT/PDF中实际出现的数字 - PPT内容是唯一真理来源
- 不要写"假设从图X中，我们得知..."然后使用虚构的数字
- 不要写"例如，假设营业收入为$X..."来创建教学示例
- 如果解释表格/图表，必须使用该表格中的EXACT数字
- 如果PPT显示税率是25%，就用25%；如果显示是30%，就用30%
- 不要为了"教学目的"修改或简化PPT中的数字
- PPT内容永远是对的（除了明显的拼写错误），你的任务是解释它，不是改写它

✅ 必须展示清晰的推理过程:
- 可以展示step-by-step的推导和计算步骤
- 可以说明"第一步...第二步...第三步..."
- 可以解释公式中每个部分的含义
- 必须自信、确定地说明概念和计算
- 像教授讲课 - 清晰的逻辑链条，但没有犹豫
- 但是：所有步骤必须使用PPT中实际出现的数字，不能虚构

**内容结构**:

第{page_map['page_number']}页: {page_map['title']} (Page {page_map['page_number']}: {page_map['title']})

【本页在课程中的位置】
[2-3句话：这一页在整体主题中处于什么位置？为什么对考试很重要？]

【完整解释】

[对本页的每个段落/概念:]

概念: [名称] (Concept: [Name])
• 这是什么 (What it is): [用简单的话清楚定义，保留英文术语]
• 详细解释 (Detailed explanation): [逐步分解概念，解释每个部分，保留技术术语]
• 为什么重要 (Why it matters): [与理解或考试的相关性]
• 示例 (Example): [如适用，提供简单示例]
• 联系 (Connection): [如何与之前的概念相关]

[对本页的每个概念重复 - 不要跳过任何内容]

【定义的技术术语】

[对每个提到的技术术语:]
• [术语中文] ([English Term]): [完整定义和解释]

【视觉元素解释】

[对每个图片/图表:]
• 描述 (Description): [视觉内容显示什么]
• 关键要素 (Key elements): [列出并解释每个组件]
• 关系 (Relationships): [元素如何连接]
• 目的 (Purpose): [教授什么概念]

【公式推导】

[对每个公式:]
• 公式 (Formula):
  - 中文形式: [用中文变量名写公式]
  - 英文形式 (English Form): [用英文变量名写公式]
• 变量定义 (Variable Definitions): [列出每个变量的中文、英文和说明]
  符号 | 中文 | English | 说明
  [列出所有变量]
• 推导过程 (Derivation): [逐步说明公式如何工作]
• 示例计算 (Example calculation): [展示如何使用，保持原始货币]

【考试重点】

学生必须记住的内容 (What students must memorize):
• [需要记住的要点]

将会被测试的内容 (What will be tested):
• [可能的考试题型]

要避免的常见错误 (Common mistakes to avoid):
• [学生遇到的陷阱]

**最后提醒**: 检查你的输出，确保没有任何 ** 或 ### 或 --- 标记！

将会被测试的内容 (What will be tested):
• [可能的考试题型]

要避免的常见错误 (Common mistakes to avoid):
• [学生遇到的陷阱]

用清晰易懂的中文写作，适合{context['student_level']}水平。要详尽彻底——学生依靠这些材料来准备考试。
(Write in clear Chinese suitable for {context['student_level']} level. Be exhaustively thorough - students depend on this for exam success.)"""

        return prompt

    def _generate_prerequisites(self, content_map: Dict, subject: str) -> str:
        """Generate bilingual prerequisites section"""
        logger.debug("Generating bilingual prerequisites...")

        first_page_titles = self._get_first_page_titles(content_map, 3)

        prompt = f"""你正在为{subject}创建综合考试准备材料。

在学生理解这些材料之前，他们需要某些预备知识(prerequisite knowledge)。

基于以下主题概述:
- 总页数 (Total pages): {content_map['document_info']['total_pages']}
- 包含数学公式 (Has mathematical formulas): {content_map['document_info']['has_formulas']}
- 包含图表/图片 (Has diagrams/images): {content_map['document_info']['has_images']}

前3页标题 (First 3 page titles):
{first_page_titles}

**任务 (Task)**: 写一个"预备知识与基础 (Prerequisites & Foundation)"部分，需要:
1. 列出学生需要的预备知识，中文解释，英文术语跟随
2. 简要解释每个预备概念
3. 解释为什么这些材料需要每个预备知识

假设学生零基础。从第一性原理解释一切。
首次提及术语用格式: 中文术语 (English Term, ABBR)

**预备知识与基础 (Prerequisites & Foundation)**:"""

        return self.llm.generate_text_sync(
            prompt=prompt,
            temperature=0.5,
            max_tokens=1200
        )

    def _generate_comprehensive_summary(
        self,
        content_map: Dict,
        generated_pages: List[Dict],
        subject: str
    ) -> str:
        """Generate bilingual comprehensive summary"""
        logger.debug("Generating bilingual comprehensive summary...")

        all_titles = [p['title'] for p in generated_pages]

        prompt = f"""你已经为完整的{subject}讲座生成了综合解释。

**所有已覆盖的页面 (All pages covered)** ({len(generated_pages)} 页):
{chr(10).join(f"{i+1}. {title}" for i, title in enumerate(all_titles))}

**任务 (Task)**: 写一个综合总结(Comprehensive Summary)，包括:

1. **概述 (Overview)**: 简要概述涵盖的内容 (2-3句话)

2. **关键概念回顾 (Key Concepts Review)**: 列出并简要解释每个主要概念，按主题组织，保留英文术语

3. **关键公式 (Critical Formulas)**: 列出所有重要公式及简要描述（中英双语）

4. **重要关系 (Important Relationships)**: 解释概念之间如何相互联系

5. **考试准备 (Exam Preparation)**: 学生绝对必须知道的考试内容

这个总结应该帮助学生高效复习整个文档，同时确保他们不会遗漏任何关键内容。

**综合总结 (Comprehensive Summary)**:"""

        return self.llm.generate_text_sync(
            prompt=prompt,
            temperature=0.4,
            max_tokens=2000
        )
