#!/usr/bin/env python3
"""
Publish a generated Xiaohongshu post using xiaohongshu-skills CLI.

Usage:
    # Publish the latest generated post folder
    venv/bin/python publish_xiaohongshu.py

    # Publish a specific folder
    venv/bin/python publish_xiaohongshu.py --folder data/xiaohongshu_posts/2026-03-26_...

    # Generate AND publish in one step
    venv/bin/python publish_xiaohongshu.py --upload-id ad612f2d --week 2 --university "Applied Corporate Finance"

Requires xiaohongshu-skills installed at: ~/xiaohongshu-skills/
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

# Path to the xiaohongshu-skills repo (adjust if you cloned elsewhere)
XHS_SKILLS_DIR = Path.home() / "xiaohongshu-skills"
XHS_CLI = XHS_SKILLS_DIR / "scripts" / "cli.py"

DATA_DIR = Path(__file__).parent / "data"
POSTS_DIR = DATA_DIR / "xiaohongshu_posts"


def find_latest_post_folder() -> Path:
    folders = sorted(POSTS_DIR.glob("*/"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not folders:
        print("No post folders found in data/xiaohongshu_posts/")
        sys.exit(1)
    return folders[0]


def split_caption(caption_path: Path) -> tuple[str, str]:
    """Split caption.txt → (title, content).
    First non-empty line = title. Rest = content.
    """
    text = caption_path.read_text(encoding="utf-8").strip()
    lines = text.split("\n")
    title = lines[0].strip()
    content = "\n".join(lines[1:]).strip()
    return title, content


def publish(folder: Path, dry_run: bool = False) -> None:
    if not folder.exists():
        print(f"Folder not found: {folder}")
        sys.exit(1)

    caption_path = folder / "caption.txt"
    if not caption_path.exists():
        print(f"caption.txt not found in {folder}")
        sys.exit(1)

    # Get all images in order
    images = sorted(folder.glob("*.png"))
    if not images:
        print(f"No PNG images found in {folder}")
        sys.exit(1)

    title, content = split_caption(caption_path)

    # Write temp files with absolute paths (required by xiaohongshu-skills)
    title_file = folder / "_title.txt"
    content_file = folder / "_content.txt"
    title_file.write_text(title, encoding="utf-8")
    content_file.write_text(content, encoding="utf-8")

    # Build CLI command
    image_args = [str(img.absolute()) for img in images]
    cmd = [
        "python", str(XHS_CLI),
        "publish",
        "--title-file", str(title_file.absolute()),
        "--content-file", str(content_file.absolute()),
        "--images", *image_args,
    ]

    print(f"\n📂 Post folder : {folder.name}")
    print(f"📝 Title       : {title[:60]}...")
    print(f"🖼  Images      : {len(images)} images")
    print(f"🏷  Tags in content")

    if dry_run:
        print("\n[DRY RUN] Would run:")
        print(" ".join(cmd))
        return

    if not XHS_CLI.exists():
        print(f"\n❌ xiaohongshu-skills not found at {XHS_SKILLS_DIR}")
        print("Follow the installation instructions in XHS_PUBLISH_SETUP.md")
        sys.exit(1)

    print("\n🚀 Publishing to Xiaohongshu...")
    result = subprocess.run(cmd, cwd=XHS_SKILLS_DIR)

    if result.returncode == 0:
        print("\n✅ Published successfully!")
    elif result.returncode == 1:
        print("\n⚠️  Not logged in. Run: python scripts/cli.py login")
        sys.exit(1)
    else:
        print(f"\n❌ Publish failed (exit code {result.returncode})")
        sys.exit(1)


def generate_and_publish(upload_id: str, week: int, university: str, dry_run: bool) -> None:
    """Generate post images then publish."""
    from generate_xiaohongshu_post import generate_post

    print(f"Generating post for upload_id={upload_id}, week={week}...")
    out_dir = generate_post(
        upload_id=upload_id,
        week_number=week,
        university=university,
    )
    publish(out_dir, dry_run=dry_run)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publish Xiaohongshu post")
    parser.add_argument("--folder", help="Path to post folder (default: latest)")
    parser.add_argument("--upload-id", help="Generate from this upload_id then publish")
    parser.add_argument("--week", type=int, default=1, help="Week number for generation")
    parser.add_argument("--university", default="", help="University name for generation")
    parser.add_argument("--dry-run", action="store_true", help="Print command without publishing")
    args = parser.parse_args()

    if args.upload_id:
        generate_and_publish(args.upload_id, args.week, args.university, args.dry_run)
    elif args.folder:
        publish(Path(args.folder), dry_run=args.dry_run)
    else:
        folder = find_latest_post_folder()
        print(f"Using latest folder: {folder.name}")
        publish(folder, dry_run=args.dry_run)
