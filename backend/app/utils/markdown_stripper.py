"""
Markdown Stripper Utility - Guarantees NO markdown formatting in generated content

This utility strips all markdown formatting marks from LLM-generated text:
- ** (bold)
- ## and ### (headers)
- --- and *** and === (horizontal rules)
- Other AI-style formatting

Ensures textbook-style plain text output.
"""

import re
import logging

logger = logging.getLogger(__name__)


def strip_markdown_formatting(text: str) -> str:
    """
    Strip ALL markdown formatting from text to ensure plain textbook style

    Removes:
    - ** (bold markers)
    - ## and ### (header markers)
    - ---, ***, === (horizontal rules)
    - Checkbox markers [ ] and [x]

    Args:
        text: Text with possible markdown formatting

    Returns:
        Clean text without any markdown marks
    """
    if not text:
        return text

    original_text = text

    # 1. Remove bold markers (**text** or __text__)
    # Match **anything** or __anything__
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'__([^_]+)__', r'\1', text)

    # 2. Remove header markers (## or ### at start of line)
    # Match lines starting with ## or ### followed by space
    text = re.sub(r'^###?\s+', '', text, flags=re.MULTILINE)

    # 3. Remove horizontal rules (---, ***, ===)
    # Match lines with only dashes, asterisks, or equal signs
    text = re.sub(r'^---+\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\*\*\*+\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'^===+\s*$', '', text, flags=re.MULTILINE)

    # 4. Remove checkbox markers
    text = re.sub(r'- \[[x ]\]', '-', text)
    text = re.sub(r'• \[[x ]\]', '•', text)

    # 5. Remove italic markers (*text* or _text_) - but be careful with actual asterisks
    # Only remove if they're wrapping text (not standalone bullets)
    text = re.sub(r'(?<!\s)\*([^*\n]+)\*(?!\*)', r'\1', text)
    text = re.sub(r'(?<!\s)_([^_\n]+)_(?!_)', r'\1', text)

    # 6. Clean up multiple blank lines (more than 2 consecutive)
    text = re.sub(r'\n{4,}', '\n\n\n', text)

    # Count how many replacements were made
    if text != original_text:
        bold_count = original_text.count('**') - text.count('**')
        header_count = len(re.findall(r'^###?\s', original_text, flags=re.MULTILINE))
        rule_count = len(re.findall(r'^(---+|\*\*\*+|===+)\s*$', original_text, flags=re.MULTILINE))

        logger.info(
            f"Stripped markdown formatting: "
            f"{bold_count} bold marks, {header_count} headers, {rule_count} rules"
        )

    return text


def ensure_plain_text_format(content_dict: dict) -> dict:
    """
    Ensure all text content in a content dict is plain text (no markdown)

    Args:
        content_dict: Dict with 'content' key (and possibly other text keys)

    Returns:
        Same dict with all text stripped of markdown
    """
    if 'content' in content_dict and content_dict['content']:
        content_dict['content'] = strip_markdown_formatting(content_dict['content'])

    if 'prerequisites' in content_dict and content_dict['prerequisites']:
        content_dict['prerequisites'] = strip_markdown_formatting(content_dict['prerequisites'])

    if 'summary' in content_dict and content_dict['summary']:
        content_dict['summary'] = strip_markdown_formatting(content_dict['summary'])

    return content_dict


if __name__ == "__main__":
    # Test cases
    test_text = """
## 1. 概念解释

**期限 (Maturity)**：债券期限越长，风险越大。

---

### 关键术语

• **现金流 (Cash Flow)**
• **折现率 (Discount Rate)**

- [x] 完成第一步
- [ ] 完成第二步
"""

    print("Original:")
    print(test_text)
    print("\n" + "="*50 + "\n")
    print("Stripped:")
    print(strip_markdown_formatting(test_text))
