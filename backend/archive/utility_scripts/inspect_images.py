"""
Quick image viewer to see what's in the extracted images
"""
from PIL import Image
from pathlib import Path

image_dir = Path("/Users/yuzhe/Desktop/sun/课件 2/extracted_images")
images = list(image_dir.glob("*.png"))

for img_path in images:
    img = Image.open(img_path)
    print(f"\n{img_path.name}:")
    print(f"  Size: {img.size}")
    print(f"  Mode: {img.mode}")
    print(f"  Format: {img.format}")

# Try opening one image for display
if images:
    print(f"\nOpening first image for inspection...")
    img = Image.open(images[0])

    # Save info
    print(f"Image details:")
    print(f"  Size: {img.width} x {img.height}")
    print(f"  Has alpha: {img.mode in ['RGBA', 'LA', 'PA']}")

    # Get pixel data sample
    pixels = list(img.getdata())[:100]
    print(f"  First 10 pixel values: {pixels[:10]}")

    # Check if mostly solid color (might be icon/logo)
    unique_colors = len(set(pixels))
    print(f"  Unique colors in first 100 pixels: {unique_colors}")

    if unique_colors < 5:
        print("  → Likely a solid color or icon (no text)")
    elif unique_colors > 50:
        print("  → Complex image, might contain text")
