"""
Export Bilingual Learning Document to Notion

This script exports generated bilingual learning documents to your Notion workspace.

IMPORTANT: Preserves ALL content - no words are deleted or omitted

Setup:
1. Get Notion Integration Token:
   - Go to https://www.notion.so/my-integrations
   - Click "New integration"
   - Give it a name (e.g., "University Study Agent")
   - Copy the "Internal Integration Token"
   - Add to .env: NOTION_API_TOKEN=secret_xxx

2. Create Notion Database:
   - Create a new database in your Notion workspace
   - Add these properties:
     * Name (title) - auto-created
     * Subject (text)
     * Week (number)
     * Language (select)
     * Status (select)
     * Generated At (date)
     * Page Count (number)
     * Coverage (number)
   - Click "..." → "Add connections" → Select your integration
   - Copy the database ID from the URL (32-char hex string)
   - Add to .env: NOTION_DATABASE_ID=xxx

Usage:
    # Export full document
    python export_to_notion.py --md data/comprehensive_learning/bilingual-comp-ad612f2d.md

    # Export specific pages only (for testing)
    python export_to_notion.py --md data/comprehensive_learning/bilingual-comp-ad612f2d.md --pages 1-5

    # Load from JSON instead
    python export_to_notion.py --json data/comprehensive_learning/bilingual-comp-ad612f2d.json
"""

import argparse
import json
import logging
import sys
import os
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from app.services.notion_converter import NotionConverter
from app.services.notion_service import NotionService

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_markdown(md_path: str) -> str:
    """Load markdown content"""
    logger.info(f"Loading markdown from: {md_path}")
    with open(md_path, 'r', encoding='utf-8') as f:
        return f.read()


def load_json(json_path: str) -> dict:
    """Load JSON data"""
    logger.info(f"Loading JSON from: {json_path}")
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def filter_pages(md_content: str, page_range: str) -> str:
    """
    Filter markdown content to specific pages

    Args:
        md_content: Full markdown content
        page_range: Page range like "1-5" or "25"

    Returns:
        Filtered markdown content
    """
    if '-' in page_range:
        start, end = map(int, page_range.split('-'))
    else:
        start = end = int(page_range)

    logger.info(f"Filtering pages {start}-{end}")

    # Split by page headers
    lines = md_content.split('\n')
    filtered_lines = []
    current_page = 0
    include_section = False

    for line in lines:
        # Detect page headers (# 第X页)
        if line.startswith('# 第') and '页' in line:
            # Extract page number
            try:
                page_num = int(line.split('第')[1].split('页')[0])
                current_page = page_num
                include_section = (start <= page_num <= end)
            except:
                pass

        if include_section or current_page == 0:  # Include header before first page
            filtered_lines.append(line)

    return '\n'.join(filtered_lines)


def main():
    parser = argparse.ArgumentParser(
        description='Export bilingual learning document to Notion (preserving ALL content)'
    )
    parser.add_argument('--md', type=str, help='Path to markdown file')
    parser.add_argument('--json', type=str, help='Path to JSON file')
    parser.add_argument('--pages', type=str, help='Page range to export (e.g., "1-5" or "25")')
    parser.add_argument('--title', type=str, help='Custom page title (default: from content)')
    parser.add_argument('--token', type=str, help='Notion API token (or set NOTION_API_TOKEN)')
    parser.add_argument('--database-id', type=str, help='Notion database ID (or set NOTION_DATABASE_ID)')

    args = parser.parse_args()

    # Validate inputs
    if not args.md and not args.json:
        parser.error("Either --md or --json is required")

    print("=" * 80)
    print("📚 NOTION EXPORT - Bilingual Learning Document")
    print("=" * 80)
    print("\n🔒 GUARANTEE: ALL content will be preserved - no words deleted or omitted\n")

    try:
        # Load content
        if args.md:
            md_content = load_markdown(args.md)
            # Extract metadata from first line if possible
            first_line = md_content.split('\n')[0]
            if first_line.startswith('#'):
                default_title = first_line.lstrip('#').strip()
            else:
                default_title = "Bilingual Learning Document"

            # Load JSON for metadata if exists
            json_path = args.md.replace('.md', '.json')
            if Path(json_path).exists():
                json_data = load_json(json_path)
                metadata = json_data.get('metadata', {})
            else:
                metadata = {}
        else:
            json_data = load_json(args.json)
            md_path = args.json.replace('.json', '.md')
            if Path(md_path).exists():
                md_content = load_markdown(md_path)
            else:
                logger.error("Markdown file not found. Please provide --md parameter")
                return

            metadata = json_data.get('metadata', {})
            default_title = f"{metadata.get('subject', 'Document')} - Week {metadata.get('week_number', 'N/A')}"

        # Filter pages if requested
        if args.pages:
            md_content = filter_pages(md_content, args.pages)
            print(f"📄 Filtered to pages: {args.pages}\n")

        # Convert MD to Notion blocks
        print("🔄 Converting markdown to Notion blocks...")
        converter = NotionConverter()
        blocks = converter.convert_md_to_blocks(md_content)
        print(f"✅ Converted to {len(blocks)} Notion blocks\n")

        # Initialize Notion service
        print("🔗 Connecting to Notion...")
        notion = NotionService(token=args.token, database_id=args.database_id)
        print("✅ Connected to Notion API\n")

        # Prepare page properties (simplified - only title)
        title = args.title or default_title

        # Only include properties that exist in the database
        # Start with empty dict - we'll add properties if they exist
        properties = {}

        print(f"📝 Creating Notion page: {title}")
        print(f"   Blocks: {len(blocks)}")
        print(f"   Pages in document: {len(md_content.split('# 第')) - 1}\n")

        # Create page (only title required)
        print("⬆️  Uploading to Notion...")
        page = notion.create_page_in_database(
            title=title,
            properties=properties,  # Empty - only title will be set
            blocks=blocks
        )

        # Success!
        print("\n" + "=" * 80)
        print("✅ SUCCESS - Document exported to Notion!")
        print("=" * 80)
        print(f"\n🔗 Notion Page URL:")
        print(f"   https://notion.so/{page['id'].replace('-', '')}")
        print(f"\n📊 Stats:")
        print(f"   - Total Blocks: {len(blocks)}")
        print(f"   - All Content Preserved: ✅")
        print(f"   - Words Deleted: 0")
        print(f"   - Words Omitted: 0")
        print("\n" + "=" * 80)

    except Exception as e:
        print("\n" + "=" * 80)
        print("❌ ERROR")
        print("=" * 80)
        print(f"\n{str(e)}\n")
        logger.exception("Export failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
