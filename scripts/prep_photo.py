"""
Image preprocessing pipeline for converting assets/rikash-avatar.png
into a clean, contrast-enhanced grayscale matrix and foreground mask
suitable for monochrome ASCII portrait generation.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Tuple

import cv2
import numpy as np
from PIL import Image


DEFAULT_INPUT = Path(__file__).resolve().parent.parent / "assets" / "rikash-avatar.png"


def extract_foreground_mask(bgr: np.ndarray) -> np.ndarray:
    """
    Separate the portrait head/neck from the uniform light circular backdrop
    using flood-fill from image corners on bright, low-saturation pixels.
    """
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    # Backdrop is white or warm cream: high value, low-to-moderate saturation
    # Keep saturation threshold conservative so skin/hair are not flooded.
    bg_candidate = ((hsv[:, :, 2] > 215) & (hsv[:, :, 1] < 45)).astype(np.uint8) * 255

    # Flood-fill from all four corners on the candidate mask
    flood = bg_candidate.copy()
    ff_mask = np.zeros((h + 2, w + 2), dtype=np.uint8)
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if flood[seed[1], seed[0]] == 255:
            cv2.floodFill(flood, ff_mask, seed, 128)

    # Background is pixels reached by flood fill (value == 128)
    fg_mask = (flood != 128).astype(np.uint8) * 255

    # Clean up tiny isolated speckles while preserving facial/hair edges
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel, iterations=1)
    fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel, iterations=1)

    # Keep only the largest connected component (the portrait)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(fg_mask, connectivity=8)
    if num_labels > 1:
        largest_label = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg_mask = (labels == largest_label).astype(np.uint8) * 255

    return fg_mask


def crop_to_foreground(
    gray: np.ndarray, mask: np.ndarray, pad_ratio: float = 0.04
) -> Tuple[np.ndarray, np.ndarray]:
    """Crop grayscale image and mask tightly around the foreground bounding box."""
    ys, xs = np.where(mask > 0)
    if len(ys) == 0 or len(xs) == 0:
        return gray, mask

    y_min, y_max = int(ys.min()), int(ys.max())
    x_min, x_max = int(xs.min()), int(xs.max())

    h, w = gray.shape
    pad_y = int((y_max - y_min) * pad_ratio)
    pad_x = int((x_max - x_min) * pad_ratio)

    y0 = max(0, y_min - pad_y)
    y1 = min(h, y_max + pad_y + 1)
    x0 = max(0, x_min - pad_x)
    x1 = min(w, x_max + pad_x + 1)

    return gray[y0:y1, x0:x1], mask[y0:y1, x0:x1]


def enhance_contrast(gray: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """
    Improve local and global contrast on the portrait while preserving
    facial details (eyes, eyebrows, mustache, smile, hair texture).
    """
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Subtle unsharp mask for crisp facial lines
    blurred = cv2.GaussianBlur(enhanced, (0, 0), sigmaX=1.4)
    sharpened = cv2.addWeighted(enhanced, 1.35, blurred, -0.35, 0)

    # Normalize within foreground bounds (2nd to 98th percentile)
    fg_pixels = sharpened[mask > 0]
    if fg_pixels.size > 0:
        p_low, p_high = np.percentile(fg_pixels, (2, 98))
        if p_high > p_low:
            scaled = (sharpened.astype(np.float32) - p_low) * (255.0 / (p_high - p_low))
            sharpened = np.clip(scaled, 0, 255).astype(np.uint8)

    return sharpened


def prepare_portrait(
    image_path: Path | str = DEFAULT_INPUT,
    cols: int = 64,
    char_aspect: float = 0.52,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Load the supplied avatar, preserve facial appearance, enhance contrast,
    and resize to an ASCII character grid.

    Returns:
        gray_grid: uint8 array of shape (rows, cols) with brightness 0..255
        mask_grid: bool array of shape (rows, cols) where True is portrait foreground
    """
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Avatar image not found: {path}")

    # Load via Pillow first to handle any format quirks cleanly, then convert to BGR
    pil_img = Image.open(path).convert("RGB")
    rgb = np.array(pil_img)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    fg_mask = extract_foreground_mask(bgr)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

    gray_cropped, mask_cropped = crop_to_foreground(gray, fg_mask)
    gray_enhanced = enhance_contrast(gray_cropped, mask_cropped)

    src_h, src_w = gray_enhanced.shape
    rows = max(16, int(round((src_h / src_w) * cols * char_aspect)))

    gray_grid = cv2.resize(gray_enhanced, (cols, rows), interpolation=cv2.INTER_AREA)
    mask_resized = cv2.resize(mask_cropped, (cols, rows), interpolation=cv2.INTER_AREA)
    mask_grid = mask_resized > 110

    return gray_grid, mask_grid


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess avatar image for ASCII conversion.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Path to source avatar.")
    parser.add_argument("--cols", type=int, default=64, help="Target ASCII column count.")
    parser.add_argument("--preview", action="store_true", help="Print a quick terminal preview.")
    args = parser.parse_args()

    gray_grid, mask_grid = prepare_portrait(args.input, cols=args.cols)
    print(f"Prepared portrait grid: {gray_grid.shape[1]}x{gray_grid.shape[0]} (fg pixels: {int(mask_grid.sum())})")

    if args.preview:
        ramp = " .:-=+*#%@"
        for r in range(gray_grid.shape[0]):
            line = []
            for c in range(gray_grid.shape[1]):
                if not mask_grid[r, c]:
                    line.append(" ")
                else:
                    idx = int(gray_grid[r, c] / 255 * (len(ramp) - 1))
                    line.append(ramp[idx])
            print("".join(line))


if __name__ == "__main__":
    main()
