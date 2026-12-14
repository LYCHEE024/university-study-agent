#!/usr/bin/env python
"""
Translate existing English comprehensive learning document to Bilingual Chinese
Preserves English technical terms while providing Chinese explanations
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.deepseek_service import DeepSeekService
from pathlib import Path
import re
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def translate_to_bilingual_chinese(english_md_path: str, output_path: str):
    """
    Translate English comprehensive learning MD to bilingual Chinese format

    Args:
        english_md_path: Path to English comprehensive learning markdown
        output_path: Path to save bilingual version
    """

    print("="*80)
    print("BILINGUAL TRANSLATION - English to Chinese+English")
    print("="*80)
    print(f"📄 Source: {english_md_path}")
    print(f"🌏 Output: {output_path}")
    print(f"📋 Format: Chinese explanations + preserved English technical terms")
    print("="*80)
    print()

    # Read English document
    print("📖 Reading English comprehensive learning document...")
    with open(english_md_path, 'r', encoding='utf-8') as f:
        english_content = f.read()

    english_lines = len(english_content.split('\n'))
    print(f"✅ Loaded {english_lines} lines")
    print()

    # Initialize DeepSeek service
    print("🔧 Initializing translation service...")
    llm = DeepSeekService()
    print("✅ DeepSeek service ready")
    print()

    # Split document into sections (by ## headers)
    print("📑 Splitting document into sections...")
    sections = re.split(r'(^##\s+.*$)', english_content, flags=re.MULTILINE)

    # Combine header + content pairs
    section_pairs = []
    for i in range(1, len(sections), 2):
        if i < len(sections):
            header = sections[i]
            content = sections[i+1] if i+1 < len(sections) else ""
            section_pairs.append((header, content))

    print(f"✅ Found {len(section_pairs)} sections to translate")
    print()

    # Translate header section first
    header_section = sections[0]  # Everything before first ##
    print("🌏 Translating document header...")
    translated_header = translate_header(llm, header_section)
    print("✅ Header translated")
    print()

    # Translate each section
    translated_sections = [translated_header]

    for idx, (header, content) in enumerate(section_pairs, 1):
        print(f"🌏 Translating section {idx}/{len(section_pairs)}: {header[:60]}...")

        # Translate section
        translated_section = translate_section(llm, header, content, idx, len(section_pairs))
        translated_sections.append(translated_section)

        print(f"✅ Section {idx}/{len(section_pairs)} completed")

        # Save progress every 10 sections
        if idx % 10 == 0:
            print(f"💾 Saving progress ({idx}/{len(section_pairs)})...")
            temp_content = "\n\n".join(translated_sections)
            with open(output_path + ".progress", 'w', encoding='utf-8') as f:
                f.write(temp_content)
            print(f"✅ Progress saved")

        print()

    # Combine all translated sections
    print("📝 Combining all translated sections...")
    final_content = "\n\n".join(translated_sections)

    # Save final bilingual document
    print(f"💾 Saving final bilingual document to: {output_path}")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(final_content)

    final_lines = len(final_content.split('\n'))
    print(f"✅ Saved {final_lines} lines")
    print()

    print("="*80)
    print("✅ BILINGUAL TRANSLATION COMPLETED!")
    print("="*80)
    print(f"📊 Statistics:")
    print(f"   - Sections translated: {len(section_pairs)}")
    print(f"   - Input lines: {english_lines}")
    print(f"   - Output lines: {final_lines}")
    print(f"   - Output file: {output_path}")
    print("="*80)


def translate_header(llm: DeepSeekService, header_text: str) -> str:
    """Translate document header to bilingual format"""

    prompt = f"""将以下英文文档头部翻译为双语格式（中文+英文术语）。

原始内容:
{header_text}

要求:
1. 标题保持双语: "Lecture 2" → "第2讲 (Lecture 2)"
2. 字段翻译:
   - Week → 周数 (Week)
   - Student Level → 学生水平 (Student Level)
   - Language → 语言 (Language)
   - Generation Type → 生成类型 (Generation Type)
3. 保持原始格式

输出双语头部:"""

    return llm.generate_text_sync(prompt, temperature=0.3, max_tokens=500)


def translate_section(llm: DeepSeekService, header: str, content: str, idx: int, total: int) -> str:
    """Translate one section to bilingual format"""

    # Extract section title
    section_title = header.strip().replace('##', '').strip()

    prompt = f"""你是专业的金融教育翻译专家。将以下英文综合学习材料翻译为双语格式（中文解释+保留英文专业术语）。

这是第{idx}/{total}个部分。

**关键要求**:
1. 用中文写作所有解释
2. 保留所有英文专业术语在括号中
3. 首次提及术语: 中文 (English Term, ABBR)
4. 后续提及: 中文(ABBR) 或 ABBR
5. 货币保持原样: $140,000 → $140,000美元
6. 公式提供双语版本
7. 保持原文的教学风格和详细程度
8. 标题双语: "{section_title}" → "中文标题 ({section_title})"

原始英文内容:
{header}
{content[:4000]}

输出双语内容 (Chinese + Preserved English Terms):"""

    return llm.generate_text_sync(prompt, temperature=0.4, max_tokens=3000)


if __name__ == "__main__":
    # Configuration
    ENGLISH_MD = "data/comprehensive_learning/comp-c1c1583c-9c75-4501-bec3-be7b904cab53.md"
    OUTPUT_MD = "data/comprehensive_learning/bilingual-comp-c1c1583c-9c75-4501-bec3-be7b904cab53.md"

    # Run translation
    translate_to_bilingual_chinese(ENGLISH_MD, OUTPUT_MD)
