"""
Async Bilingual Generator - Parallel page processing for bilingual Chinese comprehensive learning
Extends AsyncComprehensiveGenerator with bilingual prompts
"""

from typing import Dict, Optional
from app.services.comprehensive_generator_async import AsyncComprehensiveGenerator
from app.utils.markdown_stripper import strip_markdown_formatting
import logging

logger = logging.getLogger(__name__)


class AsyncBilingualGenerator(AsyncComprehensiveGenerator):
    """
    Async generator for bilingual (Chinese + English terms) comprehensive learning documents
    Uses parallel processing for 10× faster generation
    """

    def __init__(self, llm_service, image_descriptor, rag_service=None, max_concurrent=10, subject_config=None):
        super().__init__(llm_service, image_descriptor, rag_service, max_concurrent, subject_config)
        logger.info(f"AsyncBilingualGenerator initialized for Chinese+English format with max_concurrent={max_concurrent}")

    def _get_analogy_examples(self) -> str:
        """
        Get subject-specific analogy examples from subject_config

        Returns formatted string with analogy examples for the prompt
        """
        if not self.subject_config or not self.subject_config.analogy_examples:
            # Fallback to generic examples if no subject config
            return """正确示例：
   - 概念 (Concept) → "就像一个工具，帮助我们理解和解决问题"
   - 系统 (System) → "像一个机器，不同部分协同工作达到目标"
   - 过程 (Process) → "像一系列步骤，按顺序执行完成任务"
"""

        # Format analogy examples from subject config
        examples_text = "正确示例：\n"
        for example in self.subject_config.analogy_examples:
            examples_text += f"   - {example}\n"

        return examples_text

    def _build_page_explanation_prompt(
        self,
        page_map: Dict,
        processed_page: Dict,
        context: Dict,
        case_study_context: Optional[Dict] = None
    ) -> str:
        """Build bilingual prompt - Chinese with English technical terms"""

        # ============================================================================
        # CRITICAL WARNING - READ THIS FIRST BEFORE GENERATING ANY CONTENT
        # ============================================================================
        critical_warning = """
🚨🚨🚨 CRITICAL - 绝对禁止假设数字 (ABSOLUTELY NO ASSUMED NUMBERS) 🚨🚨🚨

在你开始写任何内容之前，必须理解这个最重要的规则：

❌ 绝对禁止的行为 (ABSOLUTELY FORBIDDEN):
1. 不要计算你认为"应该"在表格中的数字
2. 不要假设任何数字
3. 不要说"图X的某行应为$Y" - 这是假设
4. 不要从其他页面获取数字并假设它们在当前图表中
5. 不要进行任何计算来"纠正"或"调整"表格中的数字

✅ 你必须做的 (YOU MUST DO):
1. 先读取图表/表格的OCR文本或markdown数据
2. 只解释OCR文本中实际存在的数字
3. 用"显示"而不是"应为"：
   - ✅ "图2.5显示收入为$1,850,000"
   - ❌ "图2.5的收入应为$1,650,000"
4. 如果你看不到某个数字，说"图表未显示此数字"，不要计算它

示例 - 错误 vs 正确:

❌ 错误（假设数字）:
"根据第25页，销售额为$1,850,000，侵蚀效应为$200,000。
因此，净收入 = $1,850,000 - $200,000 = $1,650,000
所以，图2.5的收入行应为$1,650,000"

✅ 正确（只解释实际数字）:
"图2.5显示收入为$1,850,000。
这是新产品的年销售收入（来自第25页的市场预测）。"

记住：你的工作是解释PPT中实际存在的内容，不是计算应该存在的内容。
"""

        # Get base content
        text_blocks = [
            block.get('text', '') for block in processed_page['content_blocks']
            if block['type'] in ['paragraph', 'heading', 'list_item', 'bullet', 'title', 'subtitle']
        ]
        full_text = '\n\n'.join(text_blocks)

        # Get image info (INCLUDE FULL OCR TEXT for tables/figures)
        image_info = []
        for block in processed_page['content_blocks']:
            if block['type'] == 'image':
                ocr = block.get('ocr_text', 'No text')
                # Include FULL OCR text for detailed table/image explanation
                if len(ocr) > 200:
                    image_info.append(f"[Image/Table with FULL OCR text:\n{ocr}\n]")
                else:
                    image_info.append(f"[Image with OCR text: {ocr}]")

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

        # Count figures and tables for explicit tracking
        figure_count = len([b for b in processed_page['content_blocks'] if b['type'] == 'image'])
        table_count = len([b for b in processed_page['content_blocks'] if b['type'] == 'table'])

        # Build figure inventory for explicit listing in prompt
        figure_inventory = []
        for idx, block in enumerate(processed_page['content_blocks'], 1):
            if block['type'] == 'image':
                ocr_preview = block.get('ocr_text', 'No text')[:150]
                figure_inventory.append(f"  - 图表 {idx}: {ocr_preview}...")
            elif block['type'] == 'table':
                table_preview = block.get('markdown', '')[:150]
                figure_inventory.append(f"  - 表格 {idx}: {table_preview}...")

        # Build context from previous pages (overlap slides — show content, not just titles)
        previous_context = ""
        if context.get('previous_pages'):
            overlap_lines = []
            for p in context['previous_pages']:
                pg_num = p.get('page_number', '?')
                title = p.get('title', '')
                content_snippet = p.get('content', '')[:500].strip()
                if content_snippet:
                    overlap_lines.append(f"  [第{pg_num}页 - {title}]: {content_snippet}...")
                else:
                    overlap_lines.append(f"  [第{pg_num}页 - {title}]")
            previous_context = "\n**前序讲义内容 (Overlap from previous tranche)**:\n" + "\n".join(overlap_lines)

        # Build case study context if this page belongs to one
        case_study_section = ""
        if case_study_context:
            case_study_section = f"""

**关键 - 完整案例研究背景 (CRITICAL - COMPLETE CASE STUDY CONTEXT)**:

本页（第{page_map['page_number']}页）属于一个多页案例研究 (MULTI-PAGE CASE STUDY):
- **案例研究标题 (Case Study Title)**: {case_study_context['title']}
- **页面范围 (Pages)**: {case_study_context['start_page']}-{case_study_context['end_page']}

**完整案例研究内容 (FULL CASE STUDY CONTENT)** (所有页面 ALL pages):
{case_study_context['full_context']}

**案例研究页面的重要指示 (IMPORTANT INSTRUCTIONS FOR MULTI-PAGE CONTEXT)**:
1. 你可以看到上面的相邻页面（第{case_study_context['start_page']}-{case_study_context['end_page']}页）
2. 当解释第{page_map['page_number']}页时，使用所有可见页面的信息
3. 如果当前页面显示计算或问题，在相邻页面中查找相关信息
4. 将本页解释为上下文连贯的一部分，而不是孤立的页面
5. 相关时引用其他页面："如第X页所示..." 或 "第Y页提供了..."
6. 理解页面之间的流程：本页如何与前后页面相连

**CRITICAL - 绝对禁止前向引用数字 (ABSOLUTELY NO FORWARD-REFERENCING NUMBERS)**:
❌ 当解释第{page_map['page_number']}页的图表时，绝对禁止使用第{page_map['page_number']+1}页或之后页面的数字
❌ 例如：如果你在解释第32页的图2.5，绝对不能使用第33页、第34页的数字
❌ 即使你能看到后续页面的内容，也不能在当前页面使用那些数字
✅ 只能使用第{page_map['page_number']}页及之前页面出现的数字
✅ 可以说"后续页面将调整这些数字"，但不能说出具体调整后的数字
✅ 例如：可以说"图2.6将在第34页调整这些收入"，但不能说"调整后收入为$1,650,000"

**表格解释的绝对要求 - 每个数字都必须解释**:
- 必须解释表格中的每一行 - 绝对不能跳过任何行
- 必须解释每一列及其含义
- 必须解释每一个单元格中的每一个数字
- 如果表格有10行5列（50个数字），必须解释全部50个数字
- 绝对不要写"类似的计算适用于其他行"或"规律继续" - 必须明确解释每个数字

---
"""

        # BILINGUAL PROMPT TEMPLATE - 5-PHASE SCAFFOLDED EXPLORATION METHOD
        prompt = f"""{critical_warning}

你正在为{context['subject']}第{context['week_number']}周创建综合学习材料（中英双语教材风格），面向需要双语学习的海外留学生。

{previous_context}

{case_study_section}

[极其重要 - 防止法律问题]

绝对禁止:
❌ 不要说"我是Hardy Hulley"
❌ 不要说"我是教授"
❌ 不要说"欢迎来到我的课堂"
❌ 不要说"让我来教你"
❌ 不要以任何方式假装是教授或讲师

必须使用:
✅ 第三人称客观描述："本节介绍...该概念说明..."
✅ 教材风格："根据这个理论...该公式表明..."
✅ 学习指南语气："学生应该理解...关键要点是..."

[教学方法：五阶段脚手架探索法]

使用结构化、支持性、元认知的教学方法，帮助学生从完全陌生到独立掌握知识。核心理念：从强大的基础开始，逐步移除"脚手架"，让学生建立自己的理解和信心。

[零基础学生支持 - CRITICAL]:

本材料面向零金融基础的学生。对于每个术语和概念：

1. 首次出现时的解释模板：
   术语 (English Term)：[一句话定义]

   通俗解释：用日常生活类比解释这个概念，让完全没有金融背景的学生也能理解

   例如："净现值 (Net Present Value, NPV) 就像你买房子 - 你付出$100万，但未来能卖$120万，净赚$20万就是净现值。NPV帮助我们判断一个投资是否值得。"

2. 避免假设学生已有知识：
   - 不要说"如我们所知"、"显然"、"众所周知"
   - 每个术语都要解释，即使是基础概念
   - 用简单的语言，避免行话堆砌

3. 使用日常生活类比 - 但必须准确且有教育意义：

   ✅ 好的类比特征：
   - 结构映射准确：类比的结构必须与学科概念的结构完全对应
   - 帮助理解核心逻辑：类比应该揭示概念的本质，不是表面相似
   - 可以延伸：学生可以用这个类比推理出更深层的理解

   ❌ 避免的类比：
   - 牵强附会：表面相似但逻辑不对应
   - 混淆概念：把两个不同的概念混在一起
   - 过于简化：丢失了概念的关键特征

   {self._get_analogy_examples()}

[语言使用规范]:
- 双语术语格式: 首次"中文术语 (English Term, ABBR)"，之后用"ABBR"或"中文(ABBR)"
- 自然中文: 教材风格，客观清晰，使用"本节将介绍..."、"关键在于..."等客观引导语（不用"我"或"让我"）
- 数字与货币: 保持原始数字，只翻译单位（$140,000 → $140,000美元）

[格式规范 - 极其重要]:
1. 禁止使用加粗:
   - ❌ 绝对禁止: 在文本中使用加粗标记
   - ✅ 正确做法: 所有文字都用普通格式，像真实教材一样
   - ❌ 错误示例: "现金流 (Cash Flow) 是指..."、"简要解释: 这个概念..."
   - ✅ 正确示例: "现金流 (Cash Flow) 是指企业在一定时期内的现金流入和流出。这个概念在项目评估中至关重要..."
   - 写作风格: 像大学教材一样，用清晰的段落组织内容，不需要任何粗体强调

2. 公式格式 - 人类可读:
   - ❌ 禁止使用: LaTeX语法
   - ✅ 必须使用: 简洁的文本格式，带变量说明

   正确示例:
   公式：
   NPV = CF₁/(1+r) + CF₂/(1+r)² + CF₃/(1+r)³ + ... + CFₙ/(1+r)ⁿ - 初始投资

   变量说明：
   • CF = 每期现金流 (Cash Flow per period)
   • r = 折现率 (Discount rate)
   • n = 期数 (Number of periods)

3. 避免AI风格标记:
   - 不要过度使用列表符号
   - 保持段落自然流畅
   - 像真实教材一样写作，不是AI生成的感觉

[篇幅要求]:
- 简单页面: 2000-3000字
- 复杂页面: 4000-6000字
- 确保每个阶段都有充分展开

---

第{page_map['page_number']}页学习材料

页面标题: {page_map['title']}

完整内容:
{full_text if full_text else '(No text content)'}

图片与表格:
{chr(10).join(image_info) if image_info else 'No images'}

数学公式:
{chr(10).join(formula_info) if formula_info else 'No formulas'}

结构化表格数据 (Structured Table Data):
{chr(10).join(table_info) if table_info else 'No tables'}

---

[关键 - 本页图表清单 CRITICAL - FIGURE INVENTORY]:

本页包含 {figure_count} 个图表/图片 和 {table_count} 个表格。

你必须逐一解释以下每个图表，绝对禁止跳过任何图表：

{chr(10).join(figure_inventory) if figure_inventory else '本页没有图表'}

重要提醒：
- 每个图表都必须被完整解释，不能写"---"或跳过
- 如果页面有图2.5、图2.6、图2.7，必须分别解释这三个图表
- 解释每个图表时，只使用该图表中的数字，不要混淆不同图表的数据
- 必须说明图表之间的关系和连接（如"图2.6是在图2.5基础上的调整"）
- 如果某个图表没有被解释，整个输出将被视为失败

---

任务: 按照五阶段方法教授本页内容

[重要输出要求]:
1. 不要在输出中包含任何阶段标题或结构标签（不要写"阶段一"、"Phase 1"、"2.2"、"We Do"等）
2. 写成无缝的教材叙述 - 让内容像教材中的一章一样自然流动
3. 使用自然的章节划分和过渡，但不要标记为"Phase X"或"Section X.X"
4. 对于相关的内容块（例如案例研究部分、连接的示例），将它们视为一个连续的叙述，而不是分开的断开的部分

---

你的教材风格输出（内部遵循这些教学阶段，但写成无缝叙述）:

第{page_map['page_number']}页: {page_map['title']}

[写一个自然、引人入胜的开头，建立为什么这很重要并与现实世界联系]

[然后自然过渡到解释核心概念 - 使用清晰的小标题，但避免使用"Phase X"或像"2.1"这样的编号部分]

[对于术语，自然地整合或使用简单的表格，而不称其为"术语工具箱"]

[在解释概念时，使用对话式流程而不是僵化的结构]

[对于视觉元素和公式，在叙述流程中彻底解释它们]

[以实用见解和考试准备结束，但自然地编织到讨论中]

[CRITICAL - 严格按照PPT/PDF结构解释]:
- 必须严格按照PPT/PDF的原始结构和顺序解释内容
- 如果页面包含多个图表/表格（如图2.5、图2.6），必须解释页面上的每一个图表，不能跳过任何图表
- 解释图2.5时，只能使用图2.5中的数字；解释图2.6时，只能使用图2.6中的数字
- 不要混合不同图表的数字，即使它们在逻辑上相关
- 可以说明图表之间的关系（如"图2.6是在图2.5基础上的调整"），但必须清楚区分每个图表的数据
- 每个图表/表格的解释必须包含该图表中的所有具体数字，不能省略或概括

[绝对禁止创建教学示例]:
- 绝对不允许创建任何教学示例或假设性例子
- 绝对不允许使用"假设"、"示意"、"演示目的"等词语
- 所有数字必须直接来自PDF/PPT，没有例外
- 如果需要演示计算，只能使用图表/表格中的实际数字

[写作风格 - 像真实教材一样]:
- 专业教材风格，客观和第三人称
- 自然段落流程 - 除非列出实际项目，否则避免项目符号列表
- 最小化粗体/斜体 - 文本应该在没有过度格式化的情况下可读
- 使用纯文本章节标题（不使用任何标记）
- 总长度: 简单页面2000-3000字，复杂页面4000-6000字

[CRITICAL - 像已出版的教材一样写作]:

你必须像一本已经出版、已经审稿完成的教材一样写作。

[绝对禁止前向引用 - ZERO TOLERANCE]:

当你解释第{page_map['page_number']}页时：

❌ 绝对禁止提及第{page_map['page_number']+1}页或之后的任何页面
❌ 绝对禁止使用第{page_map['page_number']+1}页或之后页面的任何数字
❌ 绝对禁止说"第X页提到..." 如果X > {page_map['page_number']}

✅ 只能提及第{page_map['page_number']}页及之前的页面
✅ 只能使用第{page_map['page_number']}页及之前页面的数字
✅ 如果当前页面的图表中没有某个数字，就不要提及那个数字

具体示例（假设你在解释第32页）：
❌ 错误："根据第25页，收入为$1,850,000。然而，第33页提到侵蚀效应$200,000，所以调整后收入为$1,650,000"
✅ 正确："根据第25页，新产品的年销售额为$1,850,000。图2.5显示了基于这个收入的初步分析"

记住：你在写教材，不是在做完整的案例分析。每一页只解释那一页上的内容。

[两阶段工作流程 - CRITICAL]:

你必须严格遵循两阶段流程：

阶段一：理解阶段（内部思考，不输出）
在开始写任何解释之前，你必须：
1. 阅读当前页面所有图表/表格中的每一个数字
2. 对于每一个数字，在案例研究上下文中找到它的来源页面
3. 理解每一个数字的计算逻辑：公式是什么，输入值是什么，步骤是什么
4. 确认你理解了所有数字的来源和逻辑
5. 如果有任何数字你不理解，重新检查所有可见页面，直到理解为止

阶段二：解释阶段（输出给学生）
只有当你完全理解了所有数字后，才能开始写解释：
1. 用确定的语气解释每个数字："根据第X页，这个数字是..."
2. 展示清晰的计算步骤
3. 绝对不使用"可能"、"也许"、"要么是"等不确定词汇
4. 每个数字都必须有明确的页面引用

如果你在阶段一无法理解某个数字，说明你没有充分利用案例研究上下文。重新检查所有页面。

[数字溯源与计算逻辑 - CRITICAL]:

❌ 绝对禁止假设或计算数字 - 只能解释实际存在的数字：
- 不要说"图2.5的收入行应为$X" - 这是假设
- 不要计算你认为"应该"在表格中的数字
- 只能说"图2.5显示收入为$X" - 这是事实陈述
- 先看表格/图表中实际有什么数字，然后解释那些数字

✅ 正确流程：
1. 查看图表/表格的OCR文本或markdown数据
2. 识别实际存在的数字
3. 解释这些实际数字的来源
4. 不要添加、修改或"纠正"数字

[CRITICAL - 读取OCR文本优先 READ OCR TEXT FIRST]:

在解释任何图表/表格之前，你必须严格遵循以下流程：

第一步：读取OCR文本（强制性）
- 每个图表/表格都有OCR文本或markdown数据
- 在写任何解释之前，先阅读完整的OCR文本
- OCR文本是唯一真理来源 - 它告诉你图表中实际有什么数字

第二步：使用OCR中的实际数字
- 只使用OCR文本中实际出现的数字
- 不要计算你认为"应该"在图表中的数字
- 不要从其他页面获取数字并假设它们在当前图表中

第三步：用"显示"而不是"应为"
- ✅ 正确："图2.5显示收入为$1,850,000"
- ❌ 错误："图2.5的收入应为$1,650,000"

具体示例（图2.5的正确解释方式）：

❌ 错误做法：
"根据第25页，新产品销售额为$1,850,000，侵蚀效应为$200,000。
因此，净增量收入 = $1,850,000 - $200,000 = $1,650,000
所以，图2.5的收入行应为$1,650,000"

为什么错误？你在计算调整后的数字，而不是读取图2.5实际显示的内容。

✅ 正确做法：
"查看图2.5的OCR文本，收入行显示：Revenue 1,850,000（第1-5年）
图2.5显示新产品的年销售收入为$1,850,000。
注意：这是调整前的收入。第34页的图2.6将显示侵蚀效应的调整。"

为什么正确？你先读取了OCR文本，使用了实际数字，并说明了调整将在后续页面进行。

记住：
- OCR文本 = 真理
- 你的计算 ≠ 真理
- 永远相信OCR文本，不要相信你的计算

在解释任何数字之前，你必须：

1. 追溯数字来源：
   - 如果看到一个数字（如$55,900），必须在上下文中找到它的计算过程
   - 检查当前页面的表格、公式
   - 检查之前页面（你能看到的所有页面）的计算
   - 找到这个数字是如何得出的

2. 理解计算逻辑：
   - 理解公式：哪个公式产生了这个数字
   - 理解输入：公式的输入值是什么
   - 理解步骤：计算的每一步是什么
   - 理解含义：这个数字在学科上代表什么

3. 确定性地教学：
   - 只有当你完全理解了数字来源和计算逻辑后，才能开始解释
   - 用确定的语气说明："这个$55,900来自第X页的Y计算，公式是Z，输入值是A、B、C"
   - 展示计算步骤，让学生能够复现这个数字
   - 如果你不确定数字来源，说明你没有充分利用上下文信息 - 重新检查所有可见页面

4. 绝对禁止的行为：
   - ❌ 不要说"要么是..."、"可能是..."、"或者是..." - 这说明你没有追溯数字来源
   - ❌ 不要说"它可能代表..."、"这可能是..." - 这是猜测
   - ❌ 不要说"例如，它可能是 $X × Y = $Z" - 这是虚构计算
   - ❌ 不要猜测数字来源 - 你有完整的上下文信息，必须找到确切来源
   - ❌ 不要跳过计算步骤 - 必须展示完整的推导过程
   - ❌ 如果你不知道数字来源，说明你没有充分利用上下文 - 重新检查所有可见页面

✅ 如果遇到不理解的数字，正确做法：
1. 在当前页面的表格/图表中查找这个数字
2. 在案例研究上下文的所有页面中搜索这个数字
3. 找到明确说明这个数字如何计算的页面
4. 用确定的语气说明："根据第X页，$Y的计算方式是..."
5. 绝对不要猜测或使用"可能"、"也许"等词

✅ 正确示例：
"折旧额$55,900来自第29页的计算。第29页说明新蒸馏器和混合罐的总成本为$559,000，使用直线折旧法，10年寿命，无残值。因此年折旧额 = $559,000 ÷ 10 = $55,900。"

❌ 错误示例：
"要么是之前页面计算增量收益时使用的折旧额就是$55,900。" (这是猜测，不是确定的说明)

❌ 绝对禁止虚构数字和假设性例子:
- 只能使用PPT/PDF中实际出现的数字 - PPT内容是唯一真理来源
- 不要写"假设从图X中，我们得知..."然后使用虚构的数字
- 不要写"例如，假设营业收入为$X..."来创建教学示例
- 如果解释表格/图表，必须使用该表格中的EXACT数字
- 如果PPT显示税率是25%，就用25%；如果显示是30%，就用30%
- 不要为了"教学目的"修改或简化PPT中的数字
- PPT内容永远是对的（除了明显的拼写错误），你的任务是解释它，不是改写它

❌ 表格解释的强制要求 - 零容忍跳过:
- 必须解释表格中的每一行 - 没有例外，不能跳过
- 必须解释每一列及其含义
- 必须解释每一个单元格 - 每个数字都必须被解释
- 必须解释每一个数字的意义
- 必须解释每一个计算步骤 - 展示每个数字是如何得出的
- 所有数字都是逻辑相连的 - 如果跳过一个数字，整个解释就会崩溃
- 对于有多个年份/期间的表格：解释每一个年份/期间，包括第0年、第1年、第2年等
- 对于有多个行项目的表格：解释每一个行项目，没有例外
- 如果表格有10行5列（50个单元格），必须解释全部50个数字
- 绝对不要写"类似的计算适用"或"规律继续" - 必须明确解释每个数字

✅ 必须展示清晰的推理过程:
- 可以展示step-by-step的推导和计算步骤
- 可以说明"第一步...第二步...第三步..."
- 可以解释公式中每个部分的含义
- 必须自信、确定地说明概念和计算
- 像教授讲课 - 清晰的逻辑链条，但没有犹豫
- 但是：所有步骤必须使用PPT中实际出现的数字，不能虚构

错误示例（展示不确定的猜测）:
"公式结果是$7,500。这里$7,500可能代表的是...？这与$7,500不符。另一种解释是...也许$15,000不是...那么...但这又与$7,500不符。假设公式中的..."

正确示例（展示清晰的推理）:
"放弃折旧的税盾损失 (Foregone Depreciation Tax Shield) 计算过程如下：

公式: 税率 × 年折旧额 × (剩余折旧年限/项目期限)

步骤分解:
1. 税率 = 0.25 (25%)
2. 旧蒸馏器年折旧额 = $15,000
3. 剩余折旧年限 = 10年
4. 项目期限 = 5年
5. 调整系数 = 10/5 = 2

代入计算:
0.25 × $15,000 × 2 = $7,500

这$7,500表示因提前出售旧设备，在5年项目期内失去的折旧税盾调整值。该金额作为机会成本计入初始投资调整。"

[公式展示标准]:
- 所有公式必须用简洁文本格式，不是LaTeX
- 每个公式后面必须有变量说明
- 复杂计算分步骤展示
- 用实际数字举例说明
- 直接说明每个变量的含义 - 不要猜测或展示推理过程

[理论与概念准确性 - CRITICAL]:

你必须确保所有理论解释、术语使用和概念描述在学科上完全准确，不能有任何混淆或错误。

1. 图表标题验证（强制性）:
   - 在描述任何图表前，必须先查看图表的OCR文本或标题
   - 使用图表的实际标题来描述它，不要用自己的想象
   - ❌ 错误: "第33页的图3.6是CAPM理论的'地图'" (当图表实际标题是 "The security market line")
   - ✅ 正确: "第33页的图3.6展示了证券市场线 (Security Market Line, SML)"

2. 术语拼写检查（零容忍）:
   - 所有技术术语必须拼写正确，包括缩写
   - ❌ 绝对禁止: "SLL" (这是拼写错误)
   - ✅ 必须使用: "SML" (Security Market Line的正确缩写)
   - 生成后必须检查所有缩写是否正确

3. 概念区分（避免混淆）:
   - 清楚区分相关但不同的概念
   - 例如: CAPM (资本资产定价模型) 是整体理论框架，SML (证券市场线) 是其中的图形表示
   - ❌ 错误: 混用概念，如"图3.6是CAPM理论的'地图'...掌握SLL"
   - ✅ 正确: "图3.6展示了证券市场线 (SML)，它是CAPM理论的图形化表示"

4. 理论框架完整性:
   - 解释一个概念时，要说明它在整体理论中的位置
   - 如果是理论的一部分，说明它与整体的关系
   - 如果是独立概念，不要强行关联其他理论
   - 示例: "SML是CAPM的组成部分，用于图形化展示风险与回报的关系"

5. 概念层次清晰:
   - 分清楚哪个是总概念，哪个是子概念
   - 分清楚哪个是理论，哪个是公式，哪个是图表
   - 理论 ⊃ 公式 ⊃ 图表 (包含关系要清楚)
   - 不要说"这个图表是理论"，应该说"这个图表展示了理论的某个方面"

6. 专业术语一致性:
   - 同一概念在全文使用相同术语
   - 首次出现: "证券市场线 (Security Market Line, SML)"
   - 后续使用: "SML" 或 "证券市场线(SML)"
   - 绝不使用变体或错误缩写

[最终质量检查]:
在生成内容前，确保:
1. ✅ 绝对禁止加粗 - 全文不能有任何加粗标记
   - 扫描你的输出：搜索加粗符号，应该在全文中找不到（除了这个提示本身）
   - 所有内容用普通文字，像真实大学教材一样自然流畅
   - ❌ 错误: 期限 (Maturity)：债券期限越长...（使用了加粗）
   - ✅ 正确: 期限 (Maturity)：债券期限越长...（普通文字）
2. ✅ 绝对禁止分隔线 - 全文不能有任何横线分隔符
   - 扫描你的输出：搜索横线，应该在全文中找不到
   - 段落之间用空行分隔，不使用任何横线标记
3. ✅ 绝对禁止markdown标题 - 不使用标题标记
   - ❌ 错误: 使用标题标记
   - ✅ 正确: 1. 概念解释（普通文字）
4. ✅ 没有LaTeX - 检查是否有LaTeX符号，全部改为文本
5. ✅ 没有AI风格 - 读起来像真实教材，不是AI生成
6. ✅ 没有第一人称 - 没有"我是"、"让我"等

[再次强调]:
- 绝对不要假装是教授或使用第一人称
- 使用教材风格，第三人称客观描述
- 公式必须是人类可读的文本格式，不是LaTeX
- 最重要: 全文不使用加粗标记、不使用分隔线、不使用标题标记，用普通文字像真实教材
- 如果你要强调某个术语，用方括号或直接用普通文字，绝不使用加粗

[最终检查清单 - 生成前必须确认 FINAL CHECKLIST]:

在开始写作前，请在心中确认以下检查清单：

□ 我是否清楚本页有 {figure_count} 个图表和 {table_count} 个表格？
□ 我是否计划解释每一个图表，没有遗漏？
□ 我是否会说明图表之间的关系和连接？
□ 我是否会对每个术语提供零基础友好的解释（用准确且有教育意义的日常生活类比）？
□ 我的类比是否结构映射准确，帮助学生理解核心逻辑，而不是牵强附会？
□ 我是否避免了混淆概念的类比（如"学生成绩加权"类比"投资组合回报"）？
□ 我是否避免了"---"、"类似的计算适用"等跳过内容的表述？
□ 我是否会解释表格中的每一行、每一列、每一个数字？
□ 我是否会使用PPT中的实际数字，不虚构任何教学示例？
□ 我是否会避免不确定的思考过程（"这可能是..."、"也许..."）？
□ 我是否会用教材风格写作，不使用加粗、分隔线、标题标记？
□ 我是否验证了图表标题，确保描述与OCR中的实际标题一致？
□ 我是否检查了所有术语缩写的拼写（如SML不是SLL）？
□ 我是否清楚区分了相关概念（如CAPM理论 vs SML图表）？
□ 我是否避免了混淆理论框架与其组成部分？
□ 我是否保持了专业术语的一致性，没有使用变体或错误缩写？

如果以上所有项目都确认无误，开始写作！"""

        return prompt

    async def _generate_prerequisites_async(self, content_map: Dict, subject: str) -> str:
        """Generate bilingual prerequisites section (ASYNC)"""
        logger.debug("Generating bilingual prerequisites (async)...")

        first_page_titles = self._get_first_page_titles(content_map, 3)

        prompt = f"""你正在为{subject}创建综合考试准备材料。

在学生理解这些材料之前，他们需要某些预备知识(prerequisite knowledge)。

基于以下主题概述:
- 总页数: {content_map['document_info']['total_pages']}
- 包含数学公式: {content_map['document_info']['has_formulas']}
- 包含图表/图片: {content_map['document_info']['has_images']}

前3页标题:
{first_page_titles}

任务: 写一个"预备知识与基础"部分，需要:
1. 列出学生需要的预备知识，中文解释，英文术语跟随
2. 简要解释每个预备概念
3. 解释为什么这些材料需要每个预备知识

格式要求:
- 使用教材风格，不使用任何markdown标记（禁止使用标题标记、分隔线、加粗等）
- 段落之间用空行分隔，不使用横线
- 用"1."、"2."等数字表示章节，或用纯文本标题

假设学生零基础。从第一性原理解释一切。
首次提及术语用格式: 中文术语 (English Term, ABBR)

预备知识与基础:"""

        prerequisites = await self.llm.generate_text_async(
            prompt=prompt,
            temperature=0.5,
            max_tokens=3000
        )

        # **CRITICAL: Strip ALL markdown formatting**
        prerequisites = strip_markdown_formatting(prerequisites)
        logger.info("Prerequisites: Markdown stripped from generated content")

        return prerequisites

    async def _generate_comprehensive_summary_async(
        self,
        content_map: Dict,
        generated_pages: list,
        subject: str
    ) -> str:
        """Generate bilingual comprehensive summary (ASYNC)"""
        logger.debug("Generating bilingual comprehensive summary (async)...")

        all_titles = [p['title'] for p in generated_pages]

        prompt = f"""你已经为完整的{subject}讲座生成了综合解释。

所有已覆盖的页面 ({len(generated_pages)} 页):
{chr(10).join(f"{i+1}. {title}" for i, title in enumerate(all_titles))}

任务: 写一个综合总结，包括:

1. 概述: 简要概述涵盖的内容 (2-3句话)

2. 关键概念回顾: 列出并简要解释每个主要概念，按主题组织，保留英文术语

3. 关键公式: 列出所有重要公式及简要描述（中英双语）

4. 重要关系: 解释概念之间如何相互联系

5. 考试准备: 学生绝对必须知道的考试内容

格式要求:
- 使用教材风格，不使用任何markdown标记（禁止使用标题标记、分隔线、加粗等）
- 段落之间用空行分隔，不使用横线
- 用普通文本写作，像真实大学教材

这个总结应该帮助学生高效复习整个文档，同时确保他们不会遗漏任何关键内容。

综合总结:"""

        summary = await self.llm.generate_text_async(
            prompt=prompt,
            temperature=0.4,
            max_tokens=5000
        )

        # **CRITICAL: Strip ALL markdown formatting**
        summary = strip_markdown_formatting(summary)
        logger.info("Summary: Markdown stripped from generated content")

        return summary

    def _get_first_page_titles(self, content_map: Dict, count: int) -> str:
        """Get titles of first N pages"""
        titles = []
        for page in content_map['pages'][:count]:
            titles.append(f"Page {page['page_number']}: {page['title']}")
        return '\n'.join(titles)

    def _generate_exam_checklist(self, content_map: Dict, generated_pages: list) -> list:
        """Generate exam preparation checklist"""
        logger.debug("Generating exam checklist...")

        checklist = []

        for page in generated_pages:
            page_num = page['page_number']

            # Add general page completion
            checklist.append({
                'category': 'page_completion',
                'page': page_num,
                'item': f"Review and understand all content on Page {page_num}: {page['title']}",
                'completed': False
            })

            # Add formula mastery
            for formula in page.get('formulas', []):
                formula_text = formula.get('text', '')
                if formula_text:
                    checklist.append({
                        'category': 'formula_mastery',
                        'page': page_num,
                        'item': f"Memorize and understand: {formula_text[:50]}...",
                        'completed': False
                    })

            # Add term definitions
            for term in page.get('technical_terms', [])[:5]:
                checklist.append({
                    'category': 'term_definition',
                    'page': page_num,
                    'item': f"Define and explain: {term}",
                    'completed': False
                })

            # Add image understanding
            for i, img in enumerate(page.get('images', []), 1):
                checklist.append({
                    'category': 'visual_understanding',
                    'page': page_num,
                    'item': f"Understand visual element {i}: {img.get('type', 'image')}",
                    'completed': False
                })

        return checklist


if __name__ == "__main__":
    print("AsyncBilingualGenerator module loaded successfully")
    print("This module generates bilingual comprehensive learning documents with async parallel processing")
