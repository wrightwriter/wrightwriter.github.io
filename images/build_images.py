import os
import json
import math
import pathlib
from pathlib import Path
import sys

from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')


THRESHOLD_PIXELS = 1_500_000      # PNGs above this get a JPEG thumb
THUMB_TARGET_PIXELS = 4_000_000   # thumbs are shown fitted to the viewport, so keep them large
THUMB_QUALITY = 90

# Function to get dimensions for image or video
def get_media_dimensions(media_path):
    if media_path.lower().endswith(('.png', '.jpeg', '.jpg', '.gif', '.webp')):
        with Image.open(media_path) as img:
            return img.width, img.height
    else:
        import cv2
        cap = cv2.VideoCapture(media_path)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
        return width, height
def generate_thumbnail(image_path, filename, width, height):
    folder_path = Path(image_path).parent

    pixel_count = width * height

    if pixel_count > THRESHOLD_PIXELS:
        thumbnail_path = str(folder_path) + '/_thumb_' + os.path.splitext(filename)[0] + '.jpg'
        # Scale is per-axis, so take the sqrt of the pixel-count ratio.
        scale = min(1.0, math.sqrt(THUMB_TARGET_PIXELS / pixel_count))
        target_w = max(1, round(width * scale))
        target_h = max(1, round(height * scale))
        needs_build = True
        if Path(thumbnail_path).exists():
            with Image.open(thumbnail_path) as existing:
                # Rebuild stale thumbs made by older, smaller settings.
                needs_build = existing.width < target_w - 2 or existing.height < target_h - 2
        if needs_build:
            img = Image.open(image_path)
            img = img.convert('RGB')
            img.thumbnail((target_w, target_h), getattr(Image, 'Resampling', Image).LANCZOS)
            img.save(thumbnail_path, format='JPEG', quality=THUMB_QUALITY, optimize=True, progressive=True)
        else:
            print("--------------- THUMB ALREADY EXISTS")
        return thumbnail_path
    else:
        return None


# Function to generate JSON file with media sizes object
def generate_json_file(folder_path, media_sizes):
    data = {'media_sizes': media_sizes}
    json_path = os.path.join(folder_path, 'image_sizes.json')
    with open(json_path, 'w') as json_file:
        json.dump(data, json_file, indent=4)

# Supported media formats
supported_formats = ['.webp', '.png', '.jpeg', '.jpg', '.gif', '.mp4', '.webm']

# Function to process folders recursively
def process_folders(root_folder):
    for root, dirs, files in os.walk(root_folder):
        media_sizes = {}
        for file in files:
            if file.startswith('_thumb_'):
                continue
            print(file)
            if any(file.lower().endswith(format) for format in supported_formats):
                media_path = os.path.join(root, file)
                width, height = get_media_dimensions(media_path)
                has_thumbnail = False
                lower = file.lower()
                # PNGs above THRESHOLD_PIXELS get a JPEG thumb. JPEGs only when they're well above the
                # thumb size; re-encoding a smaller JPEG wouldn't make it any lighter.
                wants_thumb = lower.endswith('.png') or (
                    lower.endswith(('.jpg', '.jpeg')) and width * height > THUMB_TARGET_PIXELS * 1.25
                )
                if wants_thumb:
                    if generate_thumbnail(media_path, file, width, height):
                        has_thumbnail = True
                media_sizes[file] = {'width': width, 'height': height, 'has_thumb': has_thumbnail}

        if media_sizes:
            generate_json_file(root, media_sizes)

# Get the directory where the script is located
script_dir = Path(__file__).resolve().parent
# script_dir = os.getcwd()
print(script_dir)

# Set the root folder to the script directory
root_folder = script_dir
process_folders(root_folder)