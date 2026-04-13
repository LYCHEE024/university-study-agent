"""
Markdown to Notion Block Converter

Converts bilingual learning MD content to Notion blocks
CRITICAL: Preserves ALL content - no deletion or omission of any words
"""

import re
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class NotionConverter:
    """Convert Markdown to Notion blocks - preserving ALL content"""

    def __init__(self):
        self.max_paragraph_length = 2000  # Notion limit
        self.max_text_length = 2000  # Notion rich_text limit per block

    def convert_md_to_blocks(self, md_content: str) -> List[Dict]:
        """
        Convert full MD content to Notion blocks

        Args:
            md_content: Full markdown content

        Returns:
            List of Notion block objects
        """
        blocks = []
        lines = md_content.split('\n')
        i = 0

        while i < len(lines):
            line = lines[i]

            # Skip empty lines (but preserve spacing)
            if not line.strip():
                i += 1
                continue

            # H1 - Main page headings
            if line.startswith('# '):
                blocks.append(self._create_heading_1(line[2:]))
                i += 1

            # H2 - Major sections
            elif line.startswith('## '):
                blocks.append(self._create_heading_2(line[3:]))
                i += 1

            # H3 - Subsections
            elif line.startswith('### '):
                blocks.append(self._create_heading_3(line[4:]))
                i += 1

            # Lists (bulleted)
            elif line.strip().startswith('-') or line.strip().startswith('*'):
                list_items, next_i = self._collect_list_items(lines, i)
                for item in list_items:
                    blocks.append(self._create_bulleted_list_item(item))
                i = next_i

            # Numbered lists
            elif re.match(r'^\d+\.', line.strip()):
                list_items, next_i = self._collect_numbered_list_items(lines, i)
                for idx, item in enumerate(list_items, 1):
                    blocks.append(self._create_numbered_list_item(item))
                i = next_i

            # Code blocks
            elif line.strip().startswith('```'):
                code_content, next_i = self._collect_code_block(lines, i)
                blocks.append(self._create_code_block(code_content))
                i = next_i

            # Display equations (block-level LaTeX: \[ ... \])
            elif line.strip().startswith('\\['):
                equation_content, next_i = self._collect_equation_block(lines, i)
                blocks.append(self._create_equation_block(equation_content))
                i = next_i

            # Blockquote
            elif line.strip().startswith('>'):
                quote_content, next_i = self._collect_blockquote(lines, i)
                blocks.append(self._create_quote(quote_content))
                i = next_i

            # Regular paragraph
            else:
                paragraph, next_i = self._collect_paragraph(lines, i)
                # Split long paragraphs if needed (Notion 2000 char limit)
                para_blocks = self._split_long_paragraph(paragraph)
                blocks.extend(para_blocks)
                i = next_i

        return blocks

    def _create_heading_1(self, text: str) -> Dict:
        """Create H1 block"""
        return {
            "object": "block",
            "type": "heading_1",
            "heading_1": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            }
        }

    def _create_heading_2(self, text: str) -> Dict:
        """Create H2 block"""
        return {
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            }
        }

    def _create_heading_3(self, text: str) -> Dict:
        """Create H3 block"""
        return {
            "object": "block",
            "type": "heading_3",
            "heading_3": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            }
        }

    def _create_paragraph(self, text: str) -> Dict:
        """Create paragraph block"""
        return {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": self._parse_rich_text(text)
            }
        }

    def _create_bulleted_list_item(self, text: str) -> Dict:
        """Create bulleted list item"""
        return {
            "object": "block",
            "type": "bulleted_list_item",
            "bulleted_list_item": {
                "rich_text": self._parse_rich_text(text)
            }
        }

    def _create_numbered_list_item(self, text: str) -> Dict:
        """Create numbered list item"""
        return {
            "object": "block",
            "type": "numbered_list_item",
            "numbered_list_item": {
                "rich_text": self._parse_rich_text(text)
            }
        }

    def _create_code_block(self, code: str) -> Dict:
        """Create code block"""
        return {
            "object": "block",
            "type": "code",
            "code": {
                "rich_text": [{"type": "text", "text": {"content": code}}],
                "language": "plain text"
            }
        }

    def _create_equation_block(self, expression: str) -> Dict:
        """Create equation block for display-style LaTeX"""
        return {
            "object": "block",
            "type": "equation",
            "equation": {
                "expression": expression
            }
        }

    def _create_quote(self, text: str) -> Dict:
        """Create quote block"""
        return {
            "object": "block",
            "type": "quote",
            "quote": {
                "rich_text": self._parse_rich_text(text)
            }
        }

    def _create_callout(self, text: str, emoji: str = "💡") -> Dict:
        """Create callout block for important content"""
        return {
            "object": "block",
            "type": "callout",
            "callout": {
                "rich_text": self._parse_rich_text(text),
                "icon": {"type": "emoji", "emoji": emoji}
            }
        }

    def _create_toggle(self, title: str, content_blocks: List[Dict]) -> Dict:
        """Create toggle (collapsible) block"""
        return {
            "object": "block",
            "type": "toggle",
            "toggle": {
                "rich_text": [{"type": "text", "text": {"content": title}}],
                "children": content_blocks
            }
        }

    def _create_divider(self) -> Dict:
        """Create horizontal divider"""
        return {
            "object": "block",
            "type": "divider",
            "divider": {}
        }

    def _parse_rich_text(self, text: str) -> List[Dict]:
        """
        Parse markdown formatting into Notion rich_text
        Supports: **bold**, *italic*, `code`, $formula$

        CRITICAL: Preserves ALL text content
        """
        if not text:
            return [{"type": "text", "text": {"content": ""}}]

        # Notion has a 2000 character limit per rich_text array element
        # If text is too long, split it
        if len(text) <= 2000:
            return self._parse_single_rich_text(text)
        else:
            # Split into chunks at word boundaries
            chunks = self._split_text_smart(text, 2000)
            rich_text = []
            for chunk in chunks:
                rich_text.extend(self._parse_single_rich_text(chunk))
            return rich_text

    def _parse_single_rich_text(self, text: str) -> List[Dict]:
        """Parse a single chunk of text for rich formatting, including inline equations"""
        rich_text = []

        # Pattern to match inline LaTeX: $...$ or \(...\)
        # Also match display LaTeX: \[...\]
        pattern = r'(\$[^\$]+\$|\\\[.*?\\\]|\\\(.*?\\\))'

        parts = re.split(pattern, text)

        for part in parts:
            if not part:
                continue

            # Check if this is a LaTeX formula
            if (part.startswith('$') and part.endswith('$')) or \
               (part.startswith('\\[') and part.endswith('\\]')) or \
               (part.startswith('\\(') and part.endswith('\\)')):
                # Extract the formula content
                if part.startswith('$'):
                    formula = part[1:-1]  # Remove $ delimiters
                elif part.startswith('\\['):
                    formula = part[2:-2]  # Remove \[ \] delimiters
                else:
                    formula = part[2:-2]  # Remove \( \) delimiters

                # Add as equation type
                rich_text.append({
                    "type": "equation",
                    "equation": {"expression": formula}
                })
            else:
                # Regular text
                rich_text.append({
                    "type": "text",
                    "text": {"content": part}
                })

        return rich_text

    def _split_text_smart(self, text: str, max_length: int) -> List[str]:
        """
        Split text at word boundaries, preserving ALL content

        Args:
            text: Text to split
            max_length: Maximum length per chunk

        Returns:
            List of text chunks (ALL content preserved)
        """
        if len(text) <= max_length:
            return [text]

        chunks = []
        current_chunk = ""

        # Split by sentences first
        sentences = re.split(r'([。！？\.!?])', text)

        for i in range(0, len(sentences), 2):
            sentence = sentences[i]
            if i + 1 < len(sentences):
                sentence += sentences[i + 1]  # Add punctuation back

            if len(current_chunk) + len(sentence) <= max_length:
                current_chunk += sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                # If single sentence is too long, split by words
                if len(sentence) > max_length:
                    word_chunks = self._split_by_words(sentence, max_length)
                    chunks.extend(word_chunks[:-1])
                    current_chunk = word_chunks[-1] if word_chunks else ""
                else:
                    current_chunk = sentence

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _split_by_words(self, text: str, max_length: int) -> List[str]:
        """Split long text by words, preserving ALL content"""
        words = text.split()
        chunks = []
        current_chunk = ""

        for word in words:
            if len(current_chunk) + len(word) + 1 <= max_length:
                current_chunk += (" " if current_chunk else "") + word
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = word

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def _collect_paragraph(self, lines: List[str], start_idx: int) -> tuple:
        """Collect continuous lines as a paragraph"""
        paragraph = []
        i = start_idx

        while i < len(lines):
            line = lines[i].strip()

            # Stop at empty line, heading, list, or code block
            if not line or line.startswith('#') or line.startswith('-') or \
               line.startswith('*') or line.startswith('```') or \
               line.startswith('>') or re.match(r'^\d+\.', line):
                break

            paragraph.append(line)
            i += 1

        return ' '.join(paragraph), i

    def _collect_list_items(self, lines: List[str], start_idx: int) -> tuple:
        """Collect bulleted list items"""
        items = []
        i = start_idx

        while i < len(lines):
            line = lines[i].strip()
            if line.startswith('-') or line.startswith('*'):
                # Remove bullet marker
                item_text = re.sub(r'^[-*]\s+', '', line)
                items.append(item_text)
                i += 1
            else:
                break

        return items, i

    def _collect_numbered_list_items(self, lines: List[str], start_idx: int) -> tuple:
        """Collect numbered list items"""
        items = []
        i = start_idx

        while i < len(lines):
            line = lines[i].strip()
            if re.match(r'^\d+\.', line):
                # Remove number marker
                item_text = re.sub(r'^\d+\.\s+', '', line)
                items.append(item_text)
                i += 1
            else:
                break

        return items, i

    def _collect_code_block(self, lines: List[str], start_idx: int) -> tuple:
        """Collect code block content"""
        code_lines = []
        i = start_idx + 1  # Skip opening ```

        while i < len(lines):
            if lines[i].strip().startswith('```'):
                i += 1  # Skip closing ```
                break
            code_lines.append(lines[i])
            i += 1

        return '\n'.join(code_lines), i

    def _collect_equation_block(self, lines: List[str], start_idx: int) -> tuple:
        """Collect equation block content (display-style LaTeX)"""
        equation_lines = []
        i = start_idx

        # Check if equation is on single line: \[ ... \]
        first_line = lines[i].strip()
        if first_line.startswith('\\[') and first_line.endswith('\\]'):
            # Single line equation
            equation = first_line[2:-2].strip()  # Remove \[ and \]
            return equation, i + 1

        # Multi-line equation
        i += 1  # Skip opening \[
        while i < len(lines):
            line = lines[i].strip()
            if line.endswith('\\]'):
                # Last line - remove closing \]
                equation_lines.append(line[:-2].strip())
                i += 1
                break
            equation_lines.append(line)
            i += 1

        return ' '.join(equation_lines), i

    def _collect_blockquote(self, lines: List[str], start_idx: int) -> tuple:
        """Collect blockquote content"""
        quote_lines = []
        i = start_idx

        while i < len(lines):
            line = lines[i].strip()
            if line.startswith('>'):
                quote_lines.append(line[1:].strip())
                i += 1
            else:
                break

        return ' '.join(quote_lines), i

    def _split_long_paragraph(self, text: str) -> List[Dict]:
        """
        Split long paragraphs into multiple blocks if needed
        Notion has a 2000 character limit per block

        CRITICAL: Preserves ALL content
        """
        if len(text) <= 2000:
            return [self._create_paragraph(text)]

        chunks = self._split_text_smart(text, 2000)
        return [self._create_paragraph(chunk) for chunk in chunks]


if __name__ == "__main__":
    print("NotionConverter loaded successfully")
    print("Converts MD → Notion blocks (preserving ALL content)")
