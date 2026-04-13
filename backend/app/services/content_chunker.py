"""
Content Chunker Service - Split content into chunks under token limit

This service handles chunking of content blocks to stay under DeepSeek's 96k token limit:
- Estimates token count for content blocks
- Groups blocks into chunks < 90k tokens (10% buffer)
- Returns list of chunks for sequential processing
"""

from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class ContentChunker:
    """Chunk content blocks to stay under token limits"""

    def __init__(self, max_tokens: int = 40000):
        """
        Initialize chunker

        Args:
            max_tokens: Maximum tokens per chunk (default 40k to prevent API timeouts)
        """
        self.max_tokens = max_tokens
        logger.info(f"ContentChunker initialized with max_tokens={max_tokens}")

    def estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text

        Uses rough approximation: 1 token ≈ 4 characters for English text
        This is conservative to ensure we stay under limit

        Args:
            text: Text to estimate

        Returns:
            Estimated token count
        """
        # Conservative estimation: 1 token = 4 characters
        # DeepSeek uses similar tokenization to GPT models
        return len(text) // 4

    def estimate_blocks_tokens(self, blocks: List[Dict]) -> int:
        """
        Estimate total tokens for a list of content blocks

        Args:
            blocks: List of content blocks

        Returns:
            Estimated total token count
        """
        total = 0
        for block in blocks:
            # Count text content
            text = block.get('text', '')
            total += self.estimate_tokens(text)

            # Count OCR text from images
            ocr_text = block.get('ocr_text', '')
            total += self.estimate_tokens(ocr_text)

            # Add overhead for JSON structure and metadata
            total += 50  # ~50 tokens per block for structure

        return total

    def chunk_blocks(
        self,
        blocks: List[Dict],
        page_number: int,
        base_prompt_tokens: int = 1000
    ) -> List[Dict]:
        """
        Split blocks into chunks that fit under token limit

        Args:
            blocks: List of content blocks to chunk
            page_number: Page number being processed
            base_prompt_tokens: Estimated tokens in base prompt (default 1000)

        Returns:
            List of chunks, each containing:
            {
                'chunk_index': int,
                'total_chunks': int,
                'blocks': List[Dict],
                'estimated_tokens': int
            }
        """
        if not blocks:
            return [{
                'chunk_index': 0,
                'total_chunks': 1,
                'blocks': [],
                'estimated_tokens': 0
            }]

        # Calculate available tokens for content
        available_tokens = self.max_tokens - base_prompt_tokens

        chunks = []
        current_chunk_blocks = []
        current_chunk_tokens = 0

        for block in blocks:
            block_tokens = self.estimate_blocks_tokens([block])

            # Check if adding this block would exceed limit
            if current_chunk_tokens + block_tokens > available_tokens:
                # Save current chunk if it has content
                if current_chunk_blocks:
                    chunks.append({
                        'chunk_index': len(chunks),
                        'total_chunks': 0,  # Will be updated later
                        'blocks': current_chunk_blocks,
                        'estimated_tokens': current_chunk_tokens
                    })

                # Start new chunk
                current_chunk_blocks = [block]
                current_chunk_tokens = block_tokens

                # Handle single block that exceeds limit
                if block_tokens > available_tokens:
                    logger.warning(
                        f"Page {page_number}: Single block exceeds token limit "
                        f"({block_tokens} > {available_tokens}). "
                        f"Block type: {block.get('type')}, text length: {len(block.get('text', ''))}"
                    )
                    # Still process it, but LLM might truncate
                    chunks.append({
                        'chunk_index': len(chunks),
                        'total_chunks': 0,
                        'blocks': [block],
                        'estimated_tokens': block_tokens
                    })
                    current_chunk_blocks = []
                    current_chunk_tokens = 0
            else:
                # Add block to current chunk
                current_chunk_blocks.append(block)
                current_chunk_tokens += block_tokens

        # Add final chunk if it has content
        if current_chunk_blocks:
            chunks.append({
                'chunk_index': len(chunks),
                'total_chunks': 0,
                'blocks': current_chunk_blocks,
                'estimated_tokens': current_chunk_tokens
            })

        # Update total_chunks count
        total_chunks = len(chunks)
        for chunk in chunks:
            chunk['total_chunks'] = total_chunks

        logger.info(
            f"Page {page_number}: Split {len(blocks)} blocks into {total_chunks} chunks"
        )

        for i, chunk in enumerate(chunks):
            logger.debug(
                f"  Chunk {i+1}/{total_chunks}: {len(chunk['blocks'])} blocks, "
                f"~{chunk['estimated_tokens']} tokens"
            )

        return chunks

    def should_chunk(
        self,
        blocks: List[Dict],
        base_prompt_tokens: int = 1000
    ) -> bool:
        """
        Check if blocks need to be chunked

        Args:
            blocks: List of content blocks
            base_prompt_tokens: Estimated tokens in base prompt

        Returns:
            True if chunking is needed, False otherwise
        """
        total_tokens = base_prompt_tokens + self.estimate_blocks_tokens(blocks)
        needs_chunking = total_tokens > self.max_tokens

        if needs_chunking:
            logger.info(
                f"Chunking needed: {total_tokens} tokens > {self.max_tokens} limit"
            )

        return needs_chunking


if __name__ == "__main__":
    # Test the chunker
    print("ContentChunker module loaded successfully")

    chunker = ContentChunker(max_tokens=40000)

    # Test with sample blocks
    test_blocks = [
        {'text': 'A' * 10000, 'type': 'paragraph'},  # ~2,500 tokens
        {'text': 'B' * 10000, 'type': 'paragraph'},  # ~2,500 tokens
        {'text': 'C' * 10000, 'type': 'paragraph'},  # ~2,500 tokens
    ]

    print(f"\nTest blocks: {len(test_blocks)} blocks")
    total_tokens = chunker.estimate_blocks_tokens(test_blocks)
    print(f"Estimated tokens: {total_tokens}")

    chunks = chunker.chunk_blocks(test_blocks, page_number=1)
    print(f"\nChunked into {len(chunks)} chunks:")
    for chunk in chunks:
        print(f"  Chunk {chunk['chunk_index']+1}: "
              f"{len(chunk['blocks'])} blocks, "
              f"{chunk['estimated_tokens']} tokens")
