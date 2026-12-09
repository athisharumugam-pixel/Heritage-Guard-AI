"""Image visualization and region-cropping utilities for SMART HERITAGE GUARD."""

from typing import Dict, List
from PIL import Image, ImageDraw, ImageFont

from data.demo_data import CLEANING_RULES


def _get_font(size: int = 16) -> ImageFont.ImageFont:
    """Load a clean TrueType font if available, otherwise fall back safely."""
    for font_name in ("arial.ttf", "DejaVuSans.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_detected_regions(
    image: Image.Image,
    detections: List[Dict],
) -> Image.Image:
    """Draw bounding boxes and defect names (Dust, Algae, Stains, Cracks) on the uploaded image."""
    annotated = image.convert("RGBA")
    w, h = annotated.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    label_font = _get_font(max(13, int(w * 0.022)))
    box_thickness = max(2, int(w * 0.004))

    for det in detections:
        dtype = det["defect_type"]
        rule = CLEANING_RULES.get(dtype, CLEANING_RULES["Dust"])
        rgb = rule["rgb"]

        x1 = int(det["x1"])
        y1 = int(det["y1"])
        x2 = int(det["x2"])
        y2 = int(det["y2"])

        draw.rectangle([x1, y1, x2, y2], fill=(*rgb, 34), outline=(*rgb, 245), width=box_thickness)

        defect_num = det.get("defect_number")
        tag = f"Defect {defect_num} - {dtype}" if defect_num is not None else dtype
        text_bbox = draw.textbbox((0, 0), tag, font=label_font)
        tw = text_bbox[2] - text_bbox[0]
        th = text_bbox[3] - text_bbox[1]

        pill_y1 = max(4, y1 - th - 10)
        pill_y2 = pill_y1 + th + 8
        pill_x1 = max(4, min(x1, w - tw - 16))
        pill_x2 = pill_x1 + tw + 14

        draw.rectangle([pill_x1, pill_y1, pill_x2, pill_y2], fill=(*rgb, 240))
        text_color = (255, 251, 244, 255) if dtype == "Cracks" else (24, 18, 13, 255)
        draw.text((pill_x1 + 7, pill_y1 + 3), tag, fill=text_color, font=label_font)

    result = Image.alpha_composite(annotated, overlay)
    return result.convert("RGB")


def crop_defect_region(
    image: Image.Image,
    det: Dict,
    padding_ratio: float = 0.14,
) -> Image.Image:
    """Crop the actual detected defect region from the uploaded monument image."""
    w, h = image.size
    x1 = int(det["x1"])
    y1 = int(det["y1"])
    x2 = int(det["x2"])
    y2 = int(det["y2"])

    pad_x = int((x2 - x1) * padding_ratio)
    pad_y = int((y2 - y1) * padding_ratio)

    cx1 = max(0, x1 - pad_x)
    cy1 = max(0, y1 - pad_y)
    cx2 = min(w, x2 + pad_x)
    cy2 = min(h, y2 + pad_y)

    if cx2 <= cx1 or cy2 <= cy1:
        return image.copy()

    return image.crop((cx1, cy1, cx2, cy2))


def fit_card_thumbnail(
    image: Image.Image,
    target_size: tuple[int, int] = (420, 260),
    bg_rgb: tuple[int, int, int] = (26, 19, 14),
) -> Image.Image:
    """Fit a cropped defect image cleanly inside a uniform thumbnail frame."""
    tw, th = target_size
    frame = Image.new("RGB", (tw, th), bg_rgb)
    copy = image.convert("RGB")
    copy.thumbnail((tw - 12, th - 12), Image.Resampling.LANCZOS)
    ox = (tw - copy.width) // 2
    oy = (th - copy.height) // 2
    frame.paste(copy, (ox, oy))
    return frame


def create_wipe_comparison(
    before_img: Image.Image,
    after_img: Image.Image,
    split_pct: int = 50,
) -> Image.Image:
    """Create a Before/After split-view comparison image at split_pct (0..100)."""
    target_size = before_img.size
    after_resized = after_img.resize(target_size, Image.Resampling.LANCZOS)
    w, h = target_size

    split_x = int((split_pct / 100.0) * w)
    composite = after_resized.copy()
    if split_x > 0:
        left_crop = before_img.crop((0, 0, split_x, h))
        composite.paste(left_crop, (0, 0))

    draw = ImageDraw.Draw(composite)
    font = _get_font(max(14, int(w * 0.02)))

    # Heritage bronze divider line
    draw.line([(split_x, 0), (split_x, h)], fill=(200, 138, 59), width=4)

    if split_x > 95:
        draw.rectangle([14, 14, 126, 44], fill=(28, 21, 16))
        draw.text((24, 20), "BEFORE", fill=(247, 241, 229), font=font)
    if w - split_x > 95:
        draw.rectangle([w - 118, 14, w - 14, 44], fill=(176, 116, 40))
        draw.text((w - 104, 20), "AFTER", fill=(255, 251, 244), font=font)

    return composite
