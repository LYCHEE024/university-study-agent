"""
Alibaba Cloud OSS service for file storage.

When OSS credentials are set in .env, files are stored in OSS.
When credentials are missing (local dev), falls back to local disk silently.
"""

import logging
import os
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class OSSService:
    def __init__(self):
        from app.core.config import settings

        self._enabled = all([
            settings.OSS_ACCESS_KEY_ID,
            settings.OSS_ACCESS_KEY_SECRET,
            settings.OSS_BUCKET_NAME,
            settings.OSS_ENDPOINT,
        ])

        if self._enabled:
            try:
                import oss2
                auth = oss2.Auth(
                    settings.OSS_ACCESS_KEY_ID,
                    settings.OSS_ACCESS_KEY_SECRET,
                )
                self._bucket = oss2.Bucket(
                    auth,
                    f"https://{settings.OSS_ENDPOINT}",
                    settings.OSS_BUCKET_NAME,
                )
                logger.info(f"OSS enabled: bucket={settings.OSS_BUCKET_NAME}, endpoint={settings.OSS_ENDPOINT}")
            except Exception as e:
                logger.warning(f"OSS init failed, falling back to local storage: {e}")
                self._enabled = False
        else:
            logger.info("OSS credentials not set — using local file storage")

    @property
    def enabled(self) -> bool:
        return self._enabled

    def upload_file(self, local_path: str, oss_key: str) -> bool:
        """
        Upload a local file to OSS.
        Returns True on success, False if OSS is disabled or upload fails.
        """
        if not self._enabled:
            return False
        try:
            self._bucket.put_object_from_file(oss_key, local_path)
            logger.info(f"OSS upload: {local_path} → {oss_key}")
            return True
        except Exception as e:
            logger.error(f"OSS upload failed ({oss_key}): {e}")
            return False

    def put_object(self, oss_key: str, content: bytes | str) -> bool:
        """
        Upload in-memory content (bytes or str) directly to OSS.
        Returns True on success.
        """
        if not self._enabled:
            return False
        try:
            if isinstance(content, str):
                content = content.encode("utf-8")
            self._bucket.put_object(oss_key, content)
            logger.info(f"OSS put_object: {oss_key} ({len(content)} bytes)")
            return True
        except Exception as e:
            logger.error(f"OSS put_object failed ({oss_key}): {e}")
            return False

    def get_signed_url(self, oss_key: str, expiry_seconds: int = 3600) -> Optional[str]:
        """
        Generate a temporary signed URL for downloading an OSS object.
        Returns None if OSS is disabled or object doesn't exist.
        """
        if not self._enabled:
            return None
        try:
            import oss2
            url = self._bucket.sign_url("GET", oss_key, expiry_seconds)
            return url
        except Exception as e:
            logger.error(f"OSS sign_url failed ({oss_key}): {e}")
            return None

    def download_file(self, oss_key: str, local_path: str) -> bool:
        """
        Download an OSS object to a local file.
        Returns True on success.
        """
        if not self._enabled:
            return False
        try:
            Path(local_path).parent.mkdir(parents=True, exist_ok=True)
            self._bucket.get_object_to_file(oss_key, local_path)
            logger.info(f"OSS download: {oss_key} → {local_path}")
            return True
        except Exception as e:
            logger.error(f"OSS download failed ({oss_key}): {e}")
            return False

    def object_exists(self, oss_key: str) -> bool:
        """Check if an object exists in OSS."""
        if not self._enabled:
            return False
        try:
            import oss2
            self._bucket.head_object(oss_key)
            return True
        except oss2.exceptions.NoSuchKey:
            return False
        except Exception as e:
            logger.error(f"OSS head_object failed ({oss_key}): {e}")
            return False

    def sync_local_to_oss(self, local_path: str, oss_key: str) -> bool:
        """
        Upload a local file to OSS only if it exists locally.
        Used after generation to sync output files.
        """
        if not self._enabled:
            return False
        if not os.path.exists(local_path):
            logger.warning(f"Sync skipped — local file not found: {local_path}")
            return False
        return self.upload_file(local_path, oss_key)


# Singleton instance
oss_service = OSSService()
