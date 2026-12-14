#!/usr/bin/env python3
"""
Post-processing script to remove professor impersonation from generated content
This is needed because LLM prompt engineering alone has failed 4 times
"""

import re
import sys

def clean_impersonation(text: str) -> str:
    """
    Remove all professor impersonation phrases from text

    Args:
        text: Input markdown content

    Returns:
        Cleaned text without impersonation
    """
    # List of forbidden phrases (Chinese and English)
    forbidden_patterns = [
        # Direct impersonation - Chinese
        r'我是Hardy Hulley[^。\n]*',
        r'我是 Hardy Hulley[^。\n]*',
        r'我——Hardy Hulley——[^。\n]*',
        r'我\s*—\s*Hardy Hulley\s*—[^。\n]*',
        r'我来自[^。\n]*金融系[^。\n]*',

        # Teaching voice - first person
        r'欢迎来到[^。\n]*课堂[^。\n]*',
        r'欢迎回到[^。\n]*',
        r'让我来[^。\n]*',
        r'让我[^。\n]*解释[^。\n]*',
        r'我们一起[^。\n]*',
        r'我会[^。\n]*',
        r'我将[^。\n]*',

        # Direct address to students
        r'各位同学[，：。\n]',
        r'同学们[，：。\n]',

        # English equivalents
        r'I am Hardy Hulley[^.。\n]*',
        r'I\'m Hardy Hulley[^.。\n]*',
        r'Welcome to [^.。\n]* class[^.。\n]*',
        r'Let me explain[^.。\n]*',
        r'We will learn[^.。\n]*',
    ]

    cleaned = text

    # Remove forbidden phrases
    for pattern in forbidden_patterns:
        cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)

    # Clean up common teaching constructs - replace with encyclopedia style
    replacements = [
        # "我们将" → "该讲座将" / "课程材料将"
        (r'我们将要?([^。\n]*)', r'该讲座将\1'),
        (r'我们会([^。\n]*)', r'课程材料涵盖\1'),

        # "你需要" → "学生需要" / "需要"
        (r'你需要([^。\n]*)', r'学生需要\1'),
        (r'你将([^。\n]*)', r'学习者将\1'),
        (r'你能([^。\n]*)', r'可以\1'),

        # "让我们" → "课程将" / "本节将"
        (r'让我们([^。\n]*)', r'本节将\1'),

        # Remove teaching preambles
        (r'好的，同学们，[^。\n]*', ''),
        (r'现在，让我们[^。\n]*', ''),
    ]

    for pattern, replacement in replacements:
        cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)

    # Clean up multiple spaces and empty lines
    cleaned = re.sub(r'\n\n\n+', '\n\n', cleaned)
    cleaned = re.sub(r'  +', ' ', cleaned)

    # Remove standalone punctuation left after removal
    cleaned = re.sub(r'^\s*[。，：、]', '', cleaned, flags=re.MULTILINE)

    return cleaned


def clean_file(input_path: str, output_path: str = None):
    """
    Clean impersonation from a markdown file

    Args:
        input_path: Path to input file
        output_path: Path to output file (defaults to input_path with .cleaned.md suffix)
    """
    # Read input
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Clean
    cleaned_content = clean_impersonation(content)

    # Determine output path
    if output_path is None:
        output_path = input_path.replace('.md', '.cleaned.md')

    # Write output
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(cleaned_content)

    # Report statistics
    original_lines = content.count('\n')
    cleaned_lines = cleaned_content.count('\n')
    removed_chars = len(content) - len(cleaned_content)

    print(f"✅ Cleaned impersonation from: {input_path}")
    print(f"📊 Statistics:")
    print(f"   - Original lines: {original_lines}")
    print(f"   - Cleaned lines: {cleaned_lines}")
    print(f"   - Characters removed: {removed_chars}")
    print(f"💾 Saved to: {output_path}")

    return output_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python clean_impersonation.py <input_file.md> [output_file.md]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    try:
        result = clean_file(input_file, output_file)
        print(f"\n✅ SUCCESS: Cleaned file ready at {result}")
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        sys.exit(1)
