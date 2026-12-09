"""Surface defect detection engine for SMART HERITAGE GUARD.

Provides a clean detector interface ready for plugging in a trained object-detection
model (e.g., YOLO / ONNX / PyTorch), while currently running honest computer-vision
pixel and texture segmentation directly on the actual uploaded monument image.

Allowed defect classes: Dust, Algae, Stains, Cracks.
Does NOT fabricate fake coordinates, fake IDs, or fake depth (Z) values.
"""

from typing import Dict, List, Optional, Tuple
import numpy as np
from PIL import Image, ImageFilter


ALLOWED_DEFECTS = ("Dust", "Algae", "Stains", "Cracks")


class MonumentDefectDetector:
    """Pluggable defect detector supporting trained weights or CV segmentation."""

    def __init__(self, model_path: Optional[str] = None) -> None:
        self.model_path = model_path
        self.trained_model = None
        if model_path:
            self.load_trained_model(model_path)

    def load_trained_model(self, model_path: str) -> None:
        """Placeholder hook for loading a trained object-detection model later."""
        self.model_path = model_path
        self.trained_model = None

    def detect(self, image: Image.Image) -> List[Dict]:
        """Run surface condition analysis on the actual uploaded PIL image."""
        if self.trained_model is not None:
            # Future integration point for trained model inference.
            pass
        return analyze_surface_image(image)


def _extract_mask_boxes(
    mask: np.ndarray,
    defect_type: str,
    orig_w: int,
    orig_h: int,
    work_w: int,
    work_h: int,
    min_area_frac: float = 0.004,
    max_boxes: int = 3,
) -> List[Dict]:
    """Find connected component bounding boxes from a boolean mask."""
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    min_pixels = max(18, int(h * w * min_area_frac))

    # For thin linear cracks, allow slightly smaller pixel footprint
    if defect_type == "Cracks":
        min_pixels = max(14, int(h * w * 0.0018))

    components: List[Tuple[int, int, int, int, int]] = []

    ys, xs = np.where(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if visited[sy, sx]:
            continue
        stack = [(sy, sx)]
        visited[sy, sx] = True
        min_x = max_x = sx
        min_y = max_y = sy
        area = 0

        while stack:
            cy, cx = stack.pop()
            area += 1
            if cx < min_x:
                min_x = cx
            if cx > max_x:
                max_x = cx
            if cy < min_y:
                min_y = cy
            if cy > max_y:
                max_y = cy

            for ny in range(max(0, cy - 1), min(h, cy + 2)):
                for nx in range(max(0, cx - 1), min(w, cx + 2)):
                    if mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))

        if area >= min_pixels:
            components.append((area, min_x, min_y, max_x + 1, max_y + 1))

    # Keep the largest distinct regions first
    components.sort(key=lambda item: item[0], reverse=True)

    scale_x = orig_w / float(work_w)
    scale_y = orig_h / float(work_h)

    results: List[Dict] = []
    frame_work_area = float(max(1, h * w))
    for area, gx1, gy1, gx2, gy2 in components[:max_boxes]:
        x1 = max(0, int(round(gx1 * scale_x)))
        y1 = max(0, int(round(gy1 * scale_y)))
        x2 = min(orig_w, int(round(gx2 * scale_x)))
        y2 = min(orig_h, int(round(gy2 * scale_y)))

        bw = max(1, x2 - x1)
        bh = max(1, y2 - y1)
        x_center = round(x1 + bw / 2.0, 1)
        y_center = round(y1 + bh / 2.0, 1)

        # Deterministic confidence derived from component pixel density inside its box
        box_work_area = float(max(1, (gx2 - gx1) * (gy2 - gy1)))
        fill_ratio = min(1.0, area / box_work_area)
        area_ratio = area / frame_work_area
        confidence = round(min(0.98, max(0.45, 0.48 + 0.42 * fill_ratio + min(0.10, area_ratio * 2.5))), 2)

        if defect_type == "Cracks":
            severity = "High (Human Check)"
        elif area_ratio >= 0.08:
            severity = "High"
        elif area_ratio >= 0.025:
            severity = "Moderate"
        else:
            severity = "Low"

        results.append(
            {
                "defect_type": defect_type,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "width_px": bw,
                "height_px": bh,
                "x_coord": x_center,
                "y_coord": y_center,
                "z_coord": "N/A",
                "confidence": confidence,
                "severity": severity,
            }
        )
    return results


def _dilate_mask(mask: np.ndarray, radius: int = 2) -> np.ndarray:
    """Simple binary dilation using PIL MaxFilter to join nearby fragmented pixels."""
    pil_mask = Image.fromarray((mask.astype(np.uint8)) * 255, mode="L")
    size = radius * 2 + 1
    dilated = pil_mask.filter(ImageFilter.MaxFilter(size=size))
    return np.asarray(dilated) > 127


def analyze_surface_image(image: Image.Image) -> List[Dict]:
    """Segment Dust, Algae, Stains, and Cracks directly from the uploaded image.

    Returns real bounding boxes and X/Y image coordinates derived from the
    actual pixels of the uploaded image. Z coordinate is always 'N/A' unless
    a calibrated depth source is provided.
    """
    rgb_img = image.convert("RGB")
    orig_w, orig_h = rgb_img.size

    # Work on a manageable analysis grid (~240px max side) for clean, fast components
    max_side = 240
    scale = min(1.0, max_side / float(max(orig_w, orig_h)))
    work_w = max(48, int(round(orig_w * scale)))
    work_h = max(48, int(round(orig_h * scale)))

    work_img = rgb_img.resize((work_w, work_h), Image.Resampling.BILINEAR)
    arr = np.asarray(work_img, dtype=np.float32)

    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    luma = 0.299 * r + 0.587 * g + 0.114 * b
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = max_c - min_c

    # Local background luminance using a blurred copy of luma
    luma_img = Image.fromarray(np.clip(luma, 0, 255).astype(np.uint8), mode="L")
    bg_img = luma_img.filter(ImageFilter.GaussianBlur(radius=9))
    local_bg = np.asarray(bg_img, dtype=np.float32)

    # Edge gradient magnitude for cracks / texture
    dx = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1]))
    dy = np.abs(np.diff(luma, axis=0, prepend=luma[:1, :]))
    grad = dx + dy

    # Exclude crisp white/black outer photo borders if present (e.g. collage frames)
    border_margin = max(2, int(min(work_w, work_h) * 0.02))
    interior = np.zeros((work_h, work_w), dtype=bool)
    interior[border_margin : work_h - border_margin, border_margin : work_w - border_margin] = True

    # 1. Algae: greenish biological growth on stone
    algae_mask = (
        interior
        & (g > r + 9.0)
        & (g > b + 12.0)
        & (luma >= 25.0)
        & (luma <= 195.0)
        & (sat >= 18.0)
    )
    algae_mask = _dilate_mask(algae_mask, radius=1)

    # 2. Cracks: sharp dark fissures relative to surrounding stone with strong edge gradient
    crack_mask = (
        interior
        & ~algae_mask
        & ((local_bg - luma) > 34.0)
        & (luma < 95.0)
        & (grad > 52.0)
    )

    # 3. Stains: darker discolored patches not classified as algae or sharp cracks
    median_luma = float(np.median(luma[interior])) if np.any(interior) else float(np.median(luma))
    stain_mask = (
        interior
        & ~algae_mask
        & ~crack_mask
        & (((local_bg - luma) > 26.0) | (luma < median_luma - 42.0))
        & (luma > 20.0)
        & (grad < 45.0)
    )
    stain_mask = _dilate_mask(stain_mask, radius=1)

    # 4. Dust: light, low-saturation hazy/powdery deposits brighter than surrounding stone
    dust_mask = (
        interior
        & ~algae_mask
        & ~crack_mask
        & ~stain_mask
        & ((luma - local_bg) > 22.0)
        & (luma > max(165.0, median_luma + 26.0))
        & (luma < 245.0)
        & (sat < 22.0)
        & (grad < 28.0)
    )
    dust_mask = _dilate_mask(dust_mask, radius=1)

    detections: List[Dict] = []
    detections.extend(_extract_mask_boxes(algae_mask, "Algae", orig_w, orig_h, work_w, work_h, min_area_frac=0.006, max_boxes=2))
    detections.extend(_extract_mask_boxes(crack_mask, "Cracks", orig_w, orig_h, work_w, work_h, min_area_frac=0.002, max_boxes=2))
    detections.extend(_extract_mask_boxes(stain_mask, "Stains", orig_w, orig_h, work_w, work_h, min_area_frac=0.008, max_boxes=2))
    detections.extend(_extract_mask_boxes(dust_mask, "Dust", orig_w, orig_h, work_w, work_h, min_area_frac=0.008, max_boxes=2))

    # Filter out degenerate boxes covering almost the entire frame (>55% area)
    # or thin 1D frame/divider lines spanning top-to-bottom or left-to-right.
    frame_area = float(orig_w * orig_h)
    filtered: List[Dict] = []
    for d in detections:
        box_area = d["width_px"] * d["height_px"]
        if box_area >= 0.50 * frame_area:
            continue
        is_vertical_divider = d["width_px"] < max(8, int(orig_w * 0.02)) and d["height_px"] > int(orig_h * 0.85)
        is_horizontal_divider = d["height_px"] < max(8, int(orig_h * 0.02)) and d["width_px"] > int(orig_w * 0.85)
        if is_vertical_divider or is_horizontal_divider:
            continue
        filtered.append(d)

    return filtered
