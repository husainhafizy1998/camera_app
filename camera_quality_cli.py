#!/usr/bin/env python3
"""
Camera Quality Analyzer - CLI Tool
Analyzes image quality metrics and ranks cameras based on photo quality.

Usage:
    python camera_quality_cli.py image.jpg
    python camera_quality_cli.py *.jpg --rank
    python camera_quality_cli.py folder/ --rank --output results.csv
"""

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ExifTags


# ─────────────────────────────────────────────
# Core analysis functions
# ─────────────────────────────────────────────

def get_exif_info(image: Image.Image) -> dict:
    """Extract EXIF metadata from a PIL image."""
    try:
        exif = image._getexif()
        if exif:
            info = {}
            for tag_id, value in exif.items():
                tag = ExifTags.TAGS.get(tag_id, tag_id)
                if tag in ['Make', 'Model', 'ISOSpeedRatings', 'FNumber', 'ExposureTime']:
                    if tag == 'ExposureTime' and isinstance(value, tuple):
                        value = f"{value[0]}/{value[1]}"
                    info[tag] = value
            return info
    except Exception:
        pass
    return {}


def analyze_image_quality(image_path: str) -> dict:
    """
    Analyze image quality and return a dict of metrics.

    Metrics:
        sharpness  – gradient magnitude (edge detail),  weight 35%
        contrast   – pixel std-dev (tonal range),        weight 25%
        color      – RG/YB chrominance energy,           weight 20%
        exposure   – fraction of clipped pixels,         weight 20%
        noise      – inverse of local variation          (informational)
    """
    image = Image.open(image_path).convert("RGB")
    exif = get_exif_info(image)

    # Resize large images for speed
    w, h = image.size
    if max(h, w) > 800:
        scale = 800 / max(h, w)
        image = image.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)

    img_np = np.array(image, dtype=np.float32)
    gray = img_np @ np.array([0.299, 0.587, 0.114])  # luminance

    # Sharpness
    gy, gx = np.gradient(gray)
    sharpness = float(min(np.mean(np.sqrt(gx ** 2 + gy ** 2)) * 15, 100))

    # Contrast
    contrast = float(min(gray.std() / 80 * 100, 100))

    # Color vibrancy
    r, g, b = img_np[:, :, 0], img_np[:, :, 1], img_np[:, :, 2]
    rg = np.abs(r - g)
    yb = np.abs(0.5 * (r + g) - b)
    color = float(min(np.sqrt(np.mean(rg ** 2) + np.mean(yb ** 2)) / 60 * 100, 100))

    # Exposure (clipping)
    over  = float(np.sum(gray > 250) / gray.size * 100)
    under = float(np.sum(gray < 5)   / gray.size * 100)
    exposure = float(max(0.0, 100 - (over + under) * 1.5))

    # Noise (inverse local variance)
    noise = float(max(0.0, 100 - gray.std() / 10))

    overall = (sharpness * 0.35 + contrast * 0.25 + color * 0.20 + exposure * 0.20)

    return {
        "file":          os.path.basename(image_path),
        "overall":       round(overall, 1),
        "sharpness":     round(sharpness, 1),
        "contrast":      round(contrast, 1),
        "color":         round(color, 1),
        "exposure":      round(exposure, 1),
        "noise":         round(noise, 1),
        "overexposed%":  round(over, 1),
        "underexposed%": round(under, 1),
        "camera_make":   exif.get("Make",  "Unknown"),
        "camera_model":  exif.get("Model", "Unknown"),
        "iso":           exif.get("ISOSpeedRatings", "N/A"),
        "fnumber":       exif.get("FNumber", "N/A"),
        "exposure_time": exif.get("ExposureTime", "N/A"),
    }


def get_rating(score: float) -> tuple[str, str]:
    if score >= 90: return "EXCELLENT", "🏆"
    if score >= 80: return "VERY GOOD", "👍"
    if score >= 70: return "GOOD",      "✅"
    if score >= 60: return "FAIR",      "🟡"
    if score >= 50: return "AVERAGE",   "⚠️"
    return "POOR", "🔴"


# ─────────────────────────────────────────────
# Output helpers
# ─────────────────────────────────────────────

def print_single(result: dict) -> None:
    label, emoji = get_rating(result["overall"])
    print()
    print("=" * 50)
    print(f"  {emoji}  {result['file']}")
    print(f"  Overall score : {result['overall']}/100  [{label}]")
    print("=" * 50)
    print(f"  Sharpness     : {result['sharpness']:>5.1f}/100")
    print(f"  Contrast      : {result['contrast']:>5.1f}/100")
    print(f"  Color         : {result['color']:>5.1f}/100")
    print(f"  Exposure      : {result['exposure']:>5.1f}/100")
    print(f"  Noise         : {result['noise']:>5.1f}/100")
    if result["camera_make"] != "Unknown":
        print(f"  Camera        : {result['camera_make']} {result['camera_model']}")
        print(f"  ISO / f / t   : {result['iso']} / f{result['fnumber']} / {result['exposure_time']}s")
    print()


def print_ranking(results: list[dict]) -> None:
    ranked = sorted(results, key=lambda x: x["overall"], reverse=True)
    print()
    print("╔══════════════════════════════════════════════════════════════════╗")
    print("║               CAMERA QUALITY RANKING                            ║")
    print("╚══════════════════════════════════════════════════════════════════╝")
    print(f"  {'#':<3} {'File':<30} {'Overall':>7}  {'Sharp':>6}  {'Contrast':>8}  {'Color':>5}  {'Rating'}")
    print("  " + "─" * 62)
    for i, r in enumerate(ranked, 1):
        label, emoji = get_rating(r["overall"])
        print(f"  {i:<3} {r['file']:<30} {r['overall']:>7.1f}  "
              f"{r['sharpness']:>6.1f}  {r['contrast']:>8.1f}  "
              f"{r['color']:>5.1f}  {emoji} {label}")
    print()


def save_csv(results: list[dict], path: str) -> None:
    ranked = sorted(results, key=lambda x: x["overall"], reverse=True)
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    fieldnames = ["rank", "file", "overall", "sharpness", "contrast", "color",
                  "exposure", "noise", "overexposed%", "underexposed%",
                  "camera_make", "camera_model", "iso", "fnumber", "exposure_time"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(ranked)
    print(f"  ✅  Results saved to: {path}")


def save_json(results: list[dict], path: str) -> None:
    ranked = sorted(results, key=lambda x: x["overall"], reverse=True)
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    with open(path, "w", encoding="utf-8") as f:
        json.dump(ranked, f, ensure_ascii=False, indent=2)
    print(f"  ✅  JSON saved to: {path}")


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────

def collect_images(inputs: list[str]) -> list[str]:
    """Expand directories and glob patterns into a flat list of image paths."""
    exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}
    paths = []
    for item in inputs:
        p = Path(item)
        if p.is_dir():
            for ext in exts:
                paths.extend(p.glob(f"*{ext}"))
                paths.extend(p.glob(f"*{ext.upper()}"))
        elif p.exists():
            paths.append(p)
        else:
            print(f"  ⚠️  Not found: {item}", file=sys.stderr)
    return [str(p) for p in paths]


def main():
    parser = argparse.ArgumentParser(
        description="Camera Quality Analyzer CLI – score images and rank cameras",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python camera_quality_cli.py photo.jpg
  python camera_quality_cli.py img1.jpg img2.jpg img3.jpg --rank
  python camera_quality_cli.py ./samples/ --rank --output ranking.csv
  python camera_quality_cli.py ./samples/ --rank --output ranking.json
        """
    )
    parser.add_argument("images", nargs="+",
                        help="Image files, directories, or glob patterns")
    parser.add_argument("--rank", action="store_true",
                        help="Print a ranked comparison table")
    parser.add_argument("--output", metavar="FILE",
                        help="Save results to CSV or JSON (detected by extension)")
    parser.add_argument("--json", action="store_true",
                        help="Print results as JSON (stdout)")

    args = parser.parse_args()

    paths = collect_images(args.images)
    if not paths:
        print("❌  No valid image files found.", file=sys.stderr)
        sys.exit(1)

    print(f"\n  Analyzing {len(paths)} image(s)…")
    results = []
    for path in paths:
        try:
            result = analyze_image_quality(path)
            results.append(result)
            if not args.rank and not args.json:
                print_single(result)
        except Exception as e:
            print(f"  ❌  Error processing {path}: {e}", file=sys.stderr)

    if args.rank:
        print_ranking(results)

    if args.json:
        print(json.dumps(sorted(results, key=lambda x: x["overall"], reverse=True),
                         ensure_ascii=False, indent=2))

    if args.output:
        ext = Path(args.output).suffix.lower()
        if ext == ".json":
            save_json(results, args.output)
        else:
            save_csv(results, args.output)


if __name__ == "__main__":
    main()
