"""
Notion API Service

Handles all interactions with Notion API for uploading learning documents
"""

import os
import logging
from typing import List, Dict, Optional
from notion_client import Client
from notion_client.errors import APIResponseError
import time

logger = logging.getLogger(__name__)


class NotionService:
    """Service for interacting with Notion API"""

    def __init__(self, token: Optional[str] = None, database_id: Optional[str] = None):
        """
        Initialize Notion service

        Args:
            token: Notion integration token (or set NOTION_API_TOKEN env var)
            database_id: Notion database ID (or set NOTION_DATABASE_ID env var)
        """
        self.token = token or os.getenv('NOTION_API_TOKEN')
        self.database_id = database_id or os.getenv('NOTION_DATABASE_ID')

        if not self.token:
            raise ValueError("Notion API token required. Set NOTION_API_TOKEN or pass token parameter")

        self.client = Client(auth=self.token)
        logger.info("NotionService initialized")

    def create_page_in_database(
        self,
        title: str,
        properties: Dict,
        blocks: List[Dict] = None
    ) -> Dict:
        """
        Create a new page in the Notion database

        Args:
            title: Page title
            properties: Page properties (subject, week, etc.)
            blocks: Content blocks (optional, can add later)

        Returns:
            Created page object with page_id
        """
        logger.info(f"Creating Notion page: {title}")

        # Build page properties
        page_properties = {
            "Name": {"title": [{"text": {"content": title}}]}
        }

        # Add custom properties
        for key, value in properties.items():
            if key == "Subject" and isinstance(value, str):
                page_properties["Subject"] = {"rich_text": [{"text": {"content": value}}]}
            elif key == "Week" and isinstance(value, int):
                page_properties["Week"] = {"number": value}
            elif key == "Language":
                page_properties["Language"] = {"select": {"name": value}}
            elif key == "Status":
                page_properties["Status"] = {"select": {"name": value}}
            elif key == "Generated At":
                page_properties["Generated At"] = {"date": {"start": value}}
            elif key == "Page Count" and isinstance(value, int):
                page_properties["Page Count"] = {"number": value}
            elif key == "Coverage" and isinstance(value, (int, float)):
                page_properties["Coverage"] = {"number": value}

        try:
            # Create page
            page_data = {
                "parent": {"database_id": self.database_id},
                "properties": page_properties
            }

            # Add initial blocks if provided (max 100 per create call)
            if blocks:
                page_data["children"] = blocks[:100]

            page = self.client.pages.create(**page_data)
            logger.info(f"Page created successfully: {page['id']}")

            # If more than 100 blocks, append the rest
            if blocks and len(blocks) > 100:
                self.append_blocks_in_batches(page['id'], blocks[100:])

            return page

        except APIResponseError as e:
            logger.error(f"Failed to create Notion page: {e}")
            raise

    def append_blocks_in_batches(
        self,
        page_id: str,
        blocks: List[Dict],
        batch_size: int = 100
    ):
        """
        Append blocks to a page in batches (Notion limit: 100 blocks per request)

        Args:
            page_id: Notion page ID
            blocks: List of block objects
            batch_size: Blocks per request (max 100)
        """
        total_blocks = len(blocks)
        logger.info(f"Appending {total_blocks} blocks in batches of {batch_size}")

        for i in range(0, total_blocks, batch_size):
            batch = blocks[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (total_blocks + batch_size - 1) // batch_size

            try:
                self.client.blocks.children.append(
                    block_id=page_id,
                    children=batch
                )
                logger.info(f"Batch {batch_num}/{total_batches} uploaded ({len(batch)} blocks)")

                # Rate limiting: Notion has 3 requests/second limit
                time.sleep(0.35)  # Sleep to avoid rate limit

            except APIResponseError as e:
                logger.error(f"Failed to append batch {batch_num}: {e}")
                # Retry once after 1 second
                time.sleep(1)
                try:
                    self.client.blocks.children.append(
                        block_id=page_id,
                        children=batch
                    )
                    logger.info(f"Batch {batch_num} uploaded on retry")
                except APIResponseError as e2:
                    logger.error(f"Batch {batch_num} failed after retry: {e2}")
                    raise

    def update_page_properties(self, page_id: str, properties: Dict):
        """
        Update page properties (metadata)

        Args:
            page_id: Notion page ID
            properties: Properties to update
        """
        logger.info(f"Updating page properties: {page_id}")

        try:
            self.client.pages.update(
                page_id=page_id,
                properties=properties
            )
            logger.info("Properties updated successfully")

        except APIResponseError as e:
            logger.error(f"Failed to update properties: {e}")
            raise

    def get_page(self, page_id: str) -> Dict:
        """
        Retrieve a page by ID

        Args:
            page_id: Notion page ID

        Returns:
            Page object
        """
        try:
            return self.client.pages.retrieve(page_id=page_id)
        except APIResponseError as e:
            logger.error(f"Failed to retrieve page: {e}")
            raise

    def query_database(self, filter_params: Optional[Dict] = None) -> List[Dict]:
        """
        Query database for pages

        Args:
            filter_params: Optional filter parameters

        Returns:
            List of page objects
        """
        try:
            query_params = {"database_id": self.database_id}
            if filter_params:
                query_params["filter"] = filter_params

            response = self.client.databases.query(**query_params)
            return response.get("results", [])

        except APIResponseError as e:
            logger.error(f"Failed to query database: {e}")
            raise

    def delete_page(self, page_id: str):
        """
        Archive (delete) a page

        Args:
            page_id: Notion page ID
        """
        logger.info(f"Archiving page: {page_id}")

        try:
            self.client.pages.update(
                page_id=page_id,
                archived=True
            )
            logger.info("Page archived successfully")

        except APIResponseError as e:
            logger.error(f"Failed to archive page: {e}")
            raise


if __name__ == "__main__":
    print("NotionService loaded successfully")
    print("Handles Notion API interactions for uploading content")
