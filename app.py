"""SMART HERITAGE GUARD – AI-Powered Monument Inspection & Conservation Platform."""

from io import BytesIO
from typing import Dict, List, Optional, Tuple
import streamlit as st
from PIL import Image

from ai.detector import ALLOWED_DEFECTS, MonumentDefectDetector
from data.demo_data import CLEANING_RULES
from hardware.esp32_interface import (
    check_esp32_connection,
    request_clean_all,
    request_single_defect_clean,
)
from utils.image_utils import (
    create_wipe_comparison,
    crop_defect_region,
    draw_detected_regions,
    fit_card_thumbnail,
)
from utils.styles import SIDEBAR_LOGO_SVG, get_gopuram_data_uri, inject_styles
from utils.ui_components import render_clean_table, render_coordinate_map


st.set_page_config(
    page_title="SMART HERITAGE GUARD",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_styles()

SECTIONS = [
    "Home",
    "Live Inspection",
    "AI Analysis",
    "Defect Analysis",
    "Cleaning Recommendation",
    "Before and After",
]

MATERIAL_OPTIONS = [
    "Wood",
    "Granite",
    "Sandstone",
    "Limestone",
    "Marble",
    "Brick",
    "Terracotta",
    "Other",
]


def _init_session_state() -> None:
    """Initialize shared state across navigation pages."""
    if "uploaded_photos" not in st.session_state:
        st.session_state["uploaded_photos"] = {}
    if "detected_defects" not in st.session_state:
        st.session_state["detected_defects"] = []
    if "active_filter_types" not in st.session_state:
        st.session_state["active_filter_types"] = list(ALLOWED_DEFECTS)
    if "default_material" not in st.session_state:
        st.session_state["default_material"] = "Wood"
    if "defect_materials" not in st.session_state:
        st.session_state["defect_materials"] = {}
    if "show_analysis_popup" not in st.session_state:
        st.session_state["show_analysis_popup"] = False
    if "selected_defect_number" not in st.session_state:
        st.session_state["selected_defect_number"] = None
    if "cleaning_statuses" not in st.session_state:
        st.session_state["cleaning_statuses"] = {}
    if "clean_all_result" not in st.session_state:
        st.session_state["clean_all_result"] = None
    if "uploader_key_1" not in st.session_state:
        st.session_state["uploader_key_1"] = 0
    if "uploader_key_2" not in st.session_state:
        st.session_state["uploader_key_2"] = 0


@st.cache_resource
def _get_detector() -> MonumentDefectDetector:
    """Create and cache the monument defect detector instance."""
    return MonumentDefectDetector()


def _get_photo_image(photo_index: int) -> Optional[Image.Image]:
    """Return the PIL Image for uploaded photo 1 or 2, if present."""
    entry = st.session_state.get("uploaded_photos", {}).get(photo_index)
    if not entry:
        return None
    return Image.open(BytesIO(entry["bytes"])).convert("RGB")


def _get_uploaded_image() -> Optional[Image.Image]:
    """Return the primary uploaded monument image (Photo 1, else Photo 2)."""
    photos = st.session_state.get("uploaded_photos", {})
    for idx in sorted(photos.keys()):
        return _get_photo_image(idx)
    return None


def _analyze_uploaded_photos(trigger_popup: bool = True) -> List[Dict]:
    """Run AI surface analysis across all uploaded photos with unique defect numbering."""
    detector = _get_detector()
    photos = st.session_state.get("uploaded_photos", {})
    default_mat = st.session_state.get("default_material", "Wood")
    mat_overrides = st.session_state.get("defect_materials", {})

    all_detections: List[Dict] = []
    next_number = 1

    for idx in sorted(photos.keys()):
        entry = photos[idx]
        img = Image.open(BytesIO(entry["bytes"])).convert("RGB")
        photo_dets = detector.detect(img)
        for det in photo_dets:
            dtype = det["defect_type"]
            rule = CLEANING_RULES.get(dtype, {})
            recommended_action = (
                "Human Inspection Required."
                if dtype == "Cracks"
                else rule.get("recommended_method", "")
            )
            enriched = dict(det)
            enriched["defect_number"] = next_number
            enriched["defect_name"] = dtype
            enriched["defect_label"] = f"Defect {next_number} – {dtype}"
            enriched["photo_index"] = idx
            enriched["photo_name"] = entry["name"]
            enriched["monument_material"] = mat_overrides.get(next_number, default_mat)
            enriched["defect_location"] = f"Photo {idx} (X={det['x_coord']}, Y={det['y_coord']})"
            enriched["recommended_action"] = recommended_action
            all_detections.append(enriched)
            next_number += 1

    st.session_state["detected_defects"] = all_detections
    st.session_state["cleaning_statuses"] = {}
    st.session_state["clean_all_result"] = None
    if all_detections:
        valid_nums = [d["defect_number"] for d in all_detections]
        if st.session_state.get("selected_defect_number") not in valid_nums:
            st.session_state["selected_defect_number"] = valid_nums[0]
    else:
        st.session_state["selected_defect_number"] = None

    if trigger_popup and photos:
        st.session_state["show_analysis_popup"] = True

    return all_detections


def _get_filtered_detections() -> Tuple[Optional[Image.Image], List[Dict]]:
    """Return the primary uploaded image and filtered consistent detections."""
    img = _get_uploaded_image()
    if img is None:
        return None, []
    allowed = set(st.session_state.get("active_filter_types", ALLOWED_DEFECTS))
    mat_overrides = st.session_state.get("defect_materials", {})
    default_mat = st.session_state.get("default_material", "Wood")

    detections: List[Dict] = []
    for d in st.session_state.get("detected_defects", []):
        if d["defect_type"] in allowed:
            d["monument_material"] = mat_overrides.get(d["defect_number"], default_mat)
            detections.append(d)
    return img, detections


def _render_section_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="hg-section-header"><h2>{title}</h2><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def _render_missing_image_notice() -> None:
    """Prompt the user to upload a monument image in Live Inspection."""
    st.markdown(
        '<div class="hg-surface-card">'
        '<h4 style="margin:0 0 0.4rem 0;color:#F7F1E5;">No Monument Image Uploaded</h4>'
        '<p style="margin:0;color:#C7B8A5;">'
        'Open <strong>Live Inspection</strong> from the sidebar to upload one or two monument photographs. '
        'The uploaded images will automatically appear here for analysis and conservation guidance.'
        '</p></div>',
        unsafe_allow_html=True,
    )


@st.dialog("AI INSPECTION COMPLETED")
def _show_completion_dialog(total_count: int, category_counts: Dict[str, int]) -> None:
    """Display the AI inspection completion modal pop-up with actual counts."""
    st.markdown(f"### Total defects detected: {total_count}")
    if category_counts:
        st.markdown("**Defects found by category:**")
        for cat, count in category_counts.items():
            st.markdown(f"- **{cat}:** {count}")
    else:
        st.info("No Dust, Algae, Stains, or Cracks were detected in the uploaded photographs.")

    if st.button("Close", type="primary", width="stretch"):
        st.rerun()


# ---------------------------------------------------------------------------
# 1. Home
# ---------------------------------------------------------------------------
def render_home() -> None:
    bg_uri = get_gopuram_data_uri()
    if bg_uri:
        bg_style = (
            f"background-image: linear-gradient(105deg, rgba(18, 13, 9, 0.86) 0%, "
            f"rgba(22, 16, 11, 0.72) 55%, rgba(16, 12, 8, 0.56) 100%), url('{bg_uri}');"
        )
    else:
        bg_style = (
            "background: linear-gradient(135deg, #1E1610 0%, #2C2017 55%, #16110D 100%);"
        )

    hero_html = (
        f'<div class="hg-home-hero" style="{bg_style}">'
        '<div class="hg-home-content">'
        '<h1 class="hg-home-title">SMART HERITAGE GUARD</h1>'
        '<ul class="hg-home-points">'
        '<li><span class="hg-pt-num">1.</span> Uses camera vision and artificial intelligence to inspect monument surfaces.</li>'
        '<li><span class="hg-pt-num">2.</span> Detects different surface conditions.</li>'
        '<li><span class="hg-pt-num">3.</span> Measures defect sizes and coordinates.</li>'
        '<li><span class="hg-pt-num">4.</span> Recommends suitable cleaning methods.</li>'
        '</ul>'
        '</div>'
        '</div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 2. Live Inspection
# ---------------------------------------------------------------------------
def render_live_inspection() -> None:
    _render_section_header(
        "Live Inspection",
        "Upload up to two monument surface photographs to begin inspection.",
    )

    upload_col, preview_col = st.columns([1.0, 1.5], gap="large")

    with upload_col:
        st.markdown(
            '<div class="hg-surface-card">'
            '<h4 style="margin:0 0 0.35rem 0;color:#E6B97A;">Monument Image Upload (Two Photos)</h4>'
            '<p style="margin:0;color:#D5C6B3;font-size:0.93rem;">'
            'Select up to two monument photographs in one inspection. Both photos are '
            'processed together with consistent defect numbering across AI Analysis, '
            'Defect Analysis, and Cleaning Recommendation.'
            '</p></div>',
            unsafe_allow_html=True,
        )

        photos = st.session_state["uploaded_photos"]
        changed = False

        st.markdown("**Monument Photograph 1**")
        file_1 = st.file_uploader(
            "Upload Monument Photograph 1",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"uploader_photo_1_{st.session_state['uploader_key_1']}",
            label_visibility="collapsed",
        )
        if file_1 is not None:
            raw_1 = file_1.getvalue()
            sig_1 = f"{file_1.name}:{len(raw_1)}"
            if photos.get(1, {}).get("hash") != sig_1:
                photos[1] = {"index": 1, "name": file_1.name, "bytes": raw_1, "hash": sig_1}
                changed = True

        st.markdown("**Monument Photograph 2**")
        file_2 = st.file_uploader(
            "Upload Monument Photograph 2",
            type=["jpg", "jpeg", "png", "webp"],
            key=f"uploader_photo_2_{st.session_state['uploader_key_2']}",
            label_visibility="collapsed",
        )
        if file_2 is not None:
            raw_2 = file_2.getvalue()
            sig_2 = f"{file_2.name}:{len(raw_2)}"
            if photos.get(2, {}).get("hash") != sig_2:
                photos[2] = {"index": 2, "name": file_2.name, "bytes": raw_2, "hash": sig_2}
                changed = True

        if changed:
            _analyze_uploaded_photos(trigger_popup=True)

        if photos:
            count_photos = len(photos)
            st.success(f"{count_photos} monument photograph(s) uploaded and analyzed.")
            btn_c1, btn_c2 = st.columns(2)
            with btn_c1:
                if 1 in photos and st.button("Clear Photo 1", width="stretch"):
                    photos.pop(1, None)
                    st.session_state["uploader_key_1"] += 1
                    _analyze_uploaded_photos(trigger_popup=False)
                    st.rerun()
            with btn_c2:
                if 2 in photos and st.button("Clear Photo 2", width="stretch"):
                    photos.pop(2, None)
                    st.session_state["uploader_key_2"] += 1
                    _analyze_uploaded_photos(trigger_popup=False)
                    st.rerun()

            if st.button("Clear All Uploaded Images", width="stretch"):
                st.session_state["uploaded_photos"] = {}
                st.session_state["detected_defects"] = []
                st.session_state["selected_defect_number"] = None
                st.session_state["show_analysis_popup"] = False
                st.session_state["uploader_key_1"] += 1
                st.session_state["uploader_key_2"] += 1
                st.rerun()

    with preview_col:
        photos = st.session_state.get("uploaded_photos", {})
        if photos:
            if len(photos) == 2:
                p_col1, p_col2 = st.columns(2, gap="medium")
                with p_col1:
                    img_1 = _get_photo_image(1)
                    if img_1 is not None:
                        st.image(img_1, caption=f"Photo 1: {photos[1]['name']}", width="stretch")
                with p_col2:
                    img_2 = _get_photo_image(2)
                    if img_2 is not None:
                        st.image(img_2, caption=f"Photo 2: {photos[2]['name']}", width="stretch")
            else:
                only_idx = sorted(photos.keys())[0]
                only_img = _get_photo_image(only_idx)
                if only_img is not None:
                    st.image(
                        only_img,
                        caption=f"Photo {only_idx}: {photos[only_idx]['name']}",
                        width="stretch",
                    )
        else:
            st.markdown(
                '<div class="hg-surface-card" style="min-height:280px;display:flex;align-items:center;justify-content:center;text-align:center;">'
                '<div>'
                '<p style="color:#E6B97A;font-size:1.08rem;font-weight:600;margin-bottom:0.35rem;">'
                'Awaiting Monument Photographs</p>'
                '<p style="color:#C7B8A5;font-size:0.92rem;margin:0;">'
                'Upload one or two monument images on the left to preview them here.</p>'
                '</div></div>',
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# 3. AI Analysis
# ---------------------------------------------------------------------------
def render_ai_analysis() -> None:
    _render_section_header(
        "AI Analysis",
        "Surface condition detection across Dust, Algae, Stains, and Cracks.",
    )

    photos = st.session_state.get("uploaded_photos", {})
    if not photos:
        _render_missing_image_notice()
        return

    if not st.session_state.get("detected_defects") and photos:
        _analyze_uploaded_photos(trigger_popup=True)

    all_detections = st.session_state.get("detected_defects", [])
    _, detections = _get_filtered_detections()

    # Show completion pop-up only right after analysis finishes
    if st.session_state.get("show_analysis_popup"):
        st.session_state["show_analysis_popup"] = False
        cat_counts: Dict[str, int] = {}
        for d in all_detections:
            cat = d["defect_type"]
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
        _show_completion_dialog(len(all_detections), cat_counts)

    img_col, panel_col = st.columns([1.65, 1.0], gap="large")

    with panel_col:
        st.markdown("#### Surface Condition Filter")
        selected_types = st.multiselect(
            "Surface Conditions",
            options=list(ALLOWED_DEFECTS),
            default=st.session_state["active_filter_types"],
            label_visibility="collapsed",
        )
        st.session_state["active_filter_types"] = selected_types

        if st.button("Re-run Surface Analysis", type="primary", width="stretch"):
            _analyze_uploaded_photos(trigger_popup=True)
            st.rerun()

        st.markdown("#### Detected Defects")
        if detections:
            pill_styles = {
                "Dust": "hg-pill-sand",
                "Algae": "hg-pill-moss",
                "Stains": "hg-pill-amber",
                "Cracks": "hg-pill-danger",
            }
            for det in detections:
                dtype = det["defect_type"]
                rule = CLEANING_RULES[dtype]
                label = f"Defect {det['defect_number']} – {dtype}"
                photo_tag = f"Photo {det['photo_index']}"
                st.markdown(
                    f'<div class="hg-defect-badge" style="border-left: 4px solid {rule["color_hex"]};">'
                    f'<span class="hg-defect-name">{label}</span>'
                    f'<span class="hg-pill {pill_styles[dtype]}">{photo_tag}</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("No Dust, Algae, Stains, or Cracks regions detected under the active filter.")

    with img_col:
        photo_indices = sorted(photos.keys())
        if len(photo_indices) == 2:
            p1_col, p2_col = st.columns(2, gap="medium")
            for col_box, idx in zip((p1_col, p2_col), photo_indices):
                with col_box:
                    p_img = _get_photo_image(idx)
                    p_dets = [d for d in detections if d["photo_index"] == idx]
                    if p_img is not None:
                        if p_dets:
                            annotated = draw_detected_regions(p_img, p_dets)
                            st.image(annotated, caption=f"Photo {idx}: {photos[idx]['name']}", width="stretch")
                        else:
                            st.image(p_img, caption=f"Photo {idx}: No matching defects", width="stretch")
        else:
            idx = photo_indices[0]
            p_img = _get_photo_image(idx)
            p_dets = [d for d in detections if d["photo_index"] == idx]
            if p_img is not None:
                if p_dets:
                    annotated = draw_detected_regions(p_img, p_dets)
                    st.image(annotated, caption=f"Photo {idx}: Detected Surface Conditions", width="stretch")
                else:
                    st.image(p_img, caption=f"Photo {idx}: Uploaded Monument Image", width="stretch")


# ---------------------------------------------------------------------------
# 4. Defect Analysis
# ---------------------------------------------------------------------------
def render_defect_analysis() -> None:
    _render_section_header(
        "Defect Analysis",
        "Measured bounding dimensions, material details, and individual defect inspection.",
    )

    active_img, detections = _get_filtered_detections()
    if active_img is None:
        _render_missing_image_notice()
        return

    if not detections:
        st.info("No defects detected for the selected surface conditions.")
        return

    # Monument Material Configuration (Default: Wood, editable per defect or globally)
    mat_c1, mat_c2, mat_c3 = st.columns([1.0, 1.2, 1.0], gap="medium")
    with mat_c1:
        chosen_default_mat = st.selectbox(
            "Default Monument Material",
            options=MATERIAL_OPTIONS,
            index=MATERIAL_OPTIONS.index(st.session_state.get("default_material", "Wood")),
        )
        if chosen_default_mat != st.session_state["default_material"]:
            st.session_state["default_material"] = chosen_default_mat
            st.rerun()

    with mat_c2:
        defect_choices = [d["defect_number"] for d in detections]
        edit_num = st.selectbox(
            "Edit Material for Defect",
            options=defect_choices,
            format_func=lambda n: next(
                (f"Defect {d['defect_number']} – {d['defect_type']}" for d in detections if d["defect_number"] == n),
                f"Defect {n}",
            ),
        )
    with mat_c3:
        current_mat = st.session_state["defect_materials"].get(
            edit_num, st.session_state["default_material"]
        )
        new_mat = st.selectbox(
            "Selected Defect Material",
            options=MATERIAL_OPTIONS,
            index=MATERIAL_OPTIONS.index(current_mat) if current_mat in MATERIAL_OPTIONS else 0,
            key=f"mat_override_{edit_num}",
        )
        if new_mat != current_mat:
            st.session_state["defect_materials"][edit_num] = new_mat
            st.rerun()

    # Re-fetch detections with updated material values
    _, detections = _get_filtered_detections()

    rows = []
    for det in detections:
        rows.append(
            {
                "Defect Number": det["defect_number"],
                "Defect Name": det["defect_name"],
                "Monument Material": det["monument_material"],
                "Defect Location": det["defect_location"],
                "Defect Width": f"{det['width_px']} px",
                "Defect Height": f"{det['height_px']} px",
                "X Coordinate (px)": det["x_coord"],
                "Y Coordinate (px)": det["y_coord"],
                "Z Coordinate": det["z_coord"],
                "Confidence": f"{int(round(det['confidence'] * 100))}%",
                "Severity": det["severity"],
                "Recommended Action": det["recommended_action"],
            }
        )

    render_clean_table(rows)
    st.caption(
        "Note: X and Y coordinates are measured directly from the image analysis. "
        "Z Coordinate displays N/A because depth or calibrated 3D measurement data is unavailable."
    )

    # Individual Defect Image Display
    st.markdown("#### Individual Defect Inspection")
    st.caption("Click any defect number below to view its source inspection photograph and highlighted defect region.")

    btn_cols = st.columns(min(len(detections), 6))
    for i, det in enumerate(detections):
        col = btn_cols[i % len(btn_cols)]
        num = det["defect_number"]
        is_selected = st.session_state.get("selected_defect_number") == num
        btn_type = "primary" if is_selected else "secondary"
        with col:
            if st.button(
                f"Defect {num} – {det['defect_type']}",
                key=f"select_defect_btn_{num}",
                type=btn_type,
                width="stretch",
            ):
                st.session_state["selected_defect_number"] = num
                st.rerun()

    selected_num = st.session_state.get("selected_defect_number")
    selected_det = next((d for d in detections if d["defect_number"] == selected_num), detections[0])
    source_photo_idx = selected_det["photo_index"]
    source_img = _get_photo_image(source_photo_idx)

    if source_img is not None:
        highlighted_full = draw_detected_regions(source_img, [selected_det])
        cropped_det = crop_defect_region(source_img, selected_det)

        view_c1, view_c2 = st.columns([1.4, 1.0], gap="large")
        with view_c1:
            st.image(
                highlighted_full,
                caption=(
                    f"Photo {source_photo_idx} ({selected_det['photo_name']}) — "
                    f"Defect {selected_det['defect_number']} Highlighted"
                ),
                width="stretch",
            )
        with view_c2:
            st.image(
                fit_card_thumbnail(cropped_det),
                caption=f"Cropped Region: Defect {selected_det['defect_number']} – {selected_det['defect_name']}",
                width="stretch",
            )
            st.markdown(
                f'<div class="hg-surface-card">'
                f'<h4 style="margin:0 0 0.45rem 0;color:#E6B97A;">Defect {selected_det["defect_number"]} – {selected_det["defect_name"]}</h4>'
                f'<p class="hg-clean-field"><strong>Source:</strong> Photo {source_photo_idx} ({selected_det["photo_name"]})</p>'
                f'<p class="hg-clean-field"><strong>Material:</strong> {selected_det["monument_material"]}</p>'
                f'<p class="hg-clean-field"><strong>Location:</strong> {selected_det["defect_location"]}</p>'
                f'<p class="hg-clean-field"><strong>Dimensions:</strong> {selected_det["width_px"]} px × {selected_det["height_px"]} px</p>'
                f'<p class="hg-clean-field"><strong>Confidence:</strong> {int(round(selected_det["confidence"] * 100))}% | <strong>Severity:</strong> {selected_det["severity"]}</p>'
                f'<p class="hg-clean-field"><strong>Recommended Action:</strong> {selected_det["recommended_action"]}</p>'
                '</div>',
                unsafe_allow_html=True,
            )

    st.markdown("#### Spatial Coordinate Map")
    photos = st.session_state.get("uploaded_photos", {})
    for idx in sorted(photos.keys()):
        p_dets = [d for d in detections if d["photo_index"] == idx]
        p_img = _get_photo_image(idx)
        if p_dets and p_img is not None:
            if len(photos) > 1:
                st.markdown(f"**Photo {idx}: {photos[idx]['name']}**")
            img_w, img_h = p_img.size
            render_coordinate_map(p_dets, surface_width_px=img_w, surface_height_px=img_h)


# ---------------------------------------------------------------------------
# 5. Cleaning Recommendation
# ---------------------------------------------------------------------------
def render_cleaning_recommendation() -> None:
    _render_section_header(
        "Cleaning Recommendation",
        "Conservation-safe cleaning methods and hardware-guarded actions for each detected defect.",
    )

    active_img, detections = _get_filtered_detections()
    if active_img is None:
        _render_missing_image_notice()
        return

    if not detections:
        st.info("No surface defects detected in the current inspection images.")
        return

    # ESP32 Hardware Readiness & CLEAN ALL Control
    esp_conn = check_esp32_connection()
    eligible_dets = [d for d in detections if d["defect_type"] != "Cracks"]
    crack_dets = [d for d in detections if d["defect_type"] == "Cracks"]

    st.markdown(
        f'<div class="hg-surface-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">'
        f'<span style="color:#E6B97A;font-weight:700;">ESP32 Cleaning Controller Status: '
        f'<span style="color:#FFFBF4;">{esp_conn["status"]}</span></span>'
        f'<span class="hg-pill hg-pill-bronze">Eligible: {len(eligible_dets)} | Cracks Skipped: {len(crack_dets)}</span>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    if crack_dets:
        crack_labels = ", ".join(f"Defect {c['defect_number']}" for c in crack_dets)
        st.error(
            f"Structural cracks detected ({crack_labels}): **Human Inspection Required.** "
            "Do not automatically clean cracks."
        )

    # CLEAN ALL with explicit confirmation
    ca_c1, ca_c2 = st.columns([1.8, 0.8], gap="medium")
    with ca_c1:
        confirm_clean_all = st.checkbox(
            "Confirm initiating automatic cleaning for all eligible defects (cracks are automatically skipped)",
            key="confirm_clean_all_checkbox",
        )
    with ca_c2:
        if st.button("CLEAN ALL", type="primary", width="stretch", disabled=not eligible_dets):
            if not confirm_clean_all:
                st.session_state["clean_all_result"] = {
                    "type": "warning",
                    "text": "Please confirm the checkbox before starting CLEAN ALL.",
                }
            else:
                res = request_clean_all(detections)
                st.session_state["clean_all_result"] = {
                    "type": "error" if not res["started"] else "info",
                    "text": f"Status: {res['esp32_status']} — {res['message']}",
                }

    if st.session_state.get("clean_all_result"):
        msg_obj = st.session_state["clean_all_result"]
        if msg_obj["type"] == "warning":
            st.warning(msg_obj["text"])
        else:
            st.warning(msg_obj["text"])

    st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)

    # Individual Defect Recommendation Cards (consistent numbering + aligned image & text)
    for det in detections:
        num = det["defect_number"]
        dtype = det["defect_type"]
        rule = CLEANING_RULES[dtype]
        src_img = _get_photo_image(det["photo_index"]) or active_img
        cropped_img = crop_defect_region(src_img, det)
        thumb_img = fit_card_thumbnail(cropped_img)
        danger_cls = "hg-clean-danger" if dtype == "Cracks" else ""

        pill_map = {
            "Dust": "hg-pill-sand",
            "Algae": "hg-pill-moss",
            "Stains": "hg-pill-amber",
            "Cracks": "hg-pill-danger",
        }

        img_col, detail_col = st.columns([1.0, 1.85], gap="large")
        with img_col:
            st.image(
                thumb_img,
                caption=f"Defect {num} – {dtype} (Photo {det['photo_index']})",
                width="stretch",
            )

        with detail_col:
            extra_html = ""
            if rule["alternative_method"]:
                extra_html += (
                    f"<p class='hg-clean-field'><strong>Alternative:</strong> "
                    f"{rule['alternative_method']}</p>"
                )
            if rule["action_note"]:
                extra_html += (
                    f"<p class='hg-clean-field'><strong>Recommended action:</strong> "
                    f"{rule['action_note']} Do not automatically clean cracks.</p>"
                )

            method_line = (
                f'<p class="hg-clean-field"><strong>Recommended cleaning method:</strong> {rule["recommended_method"]}</p>'
                if dtype != "Cracks"
                else '<p class="hg-clean-field"><strong>Status:</strong> Human Inspection Required.</p>'
            )

            card_html = (
                f'<div class="hg-clean-card {danger_cls}" style="border-left: 5px solid {rule["color_hex"]};margin-bottom:0.65rem;">'
                '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">'
                f'<h3 class="hg-clean-title" style="margin:0;">DEFECT {num} – {dtype.upper()}</h3>'
                f'<span class="hg-pill {pill_map[dtype]}">{rule["safety_level"]}</span>'
                '</div>'
                f'<p class="hg-clean-field"><strong>Location:</strong> {det["defect_location"]} | '
                f'<strong>Material:</strong> {det["monument_material"]}</p>'
                f'{method_line}'
                f'{extra_html}'
                f'<p class="hg-clean-field"><strong>Explanation:</strong> {rule["explanation"]}</p>'
                '</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            if dtype == "Cracks":
                st.warning(f"Defect {num} (Cracks): Human Inspection Required.")
            else:
                if st.button(f"CLEAN Defect {num}", key=f"clean_btn_{num}"):
                    clean_res = request_single_defect_clean(det)
                    st.session_state["cleaning_statuses"][num] = clean_res

                status_obj = st.session_state.get("cleaning_statuses", {}).get(num)
                if status_obj:
                    st.warning(
                        f"Status: {status_obj['esp32_status']} — {status_obj['message']}"
                    )

        st.markdown("<div style='height: 0.4rem;'></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# 6. Before and After
# ---------------------------------------------------------------------------
def render_before_after() -> None:
    _render_section_header(
        "Before and After",
        "Compare monument condition photographs before and after conservation treatment.",
    )

    up1, up2 = st.columns(2, gap="large")
    before_img: Optional[Image.Image] = None
    after_img: Optional[Image.Image] = None

    with up1:
        use_active = False
        active_img = _get_uploaded_image()
        if active_img is not None:
            use_active = st.checkbox("Use current Live Inspection image as BEFORE", value=True)
        if use_active and active_img is not None:
            before_img = active_img
        else:
            f_before = st.file_uploader("Upload BEFORE Image", type=["jpg", "jpeg", "png", "webp"], key="ba_before")
            if f_before:
                before_img = Image.open(f_before).convert("RGB")

    with up2:
        f_after = st.file_uploader("Upload AFTER Image", type=["jpg", "jpeg", "png", "webp"], key="ba_after")
        if f_after:
            after_img = Image.open(f_after).convert("RGB")

    if before_img is None or after_img is None:
        st.info("Provide both a Before image and an After image to compare them.")
        return

    view_style = st.radio(
        "Comparison Layout",
        options=["Interactive Wipe Slider", "Side-by-Side View"],
        horizontal=True,
    )

    if view_style == "Interactive Wipe Slider":
        split_pct = st.slider(
            "Slide to compare Before (left) vs After (right)",
            min_value=0,
            max_value=100,
            value=50,
            format="%d%% Before",
        )
        wipe_img = create_wipe_comparison(before_img, after_img, split_pct=split_pct)
        st.image(wipe_img, caption="Before & After Comparison", width="stretch")
    else:
        c1, c2 = st.columns(2, gap="large")
        with c1:
            st.image(before_img, caption="Before Treatment", width="stretch")
        with c2:
            st.image(after_img, caption="After Treatment", width="stretch")


# ---------------------------------------------------------------------------
# Sidebar & Router
# ---------------------------------------------------------------------------
def main() -> None:
    _init_session_state()

    with st.sidebar:
        sidebar_brand_html = (
            '<div style="display:flex;align-items:center;gap:12px;padding:0.4rem 0 1.15rem 0;">'
            f'<div style="flex-shrink:0;display:flex;align-items:center;">{SIDEBAR_LOGO_SVG}</div>'
            '<div style="min-width:0;">'
            '<div style="font-family:\'Cinzel\',Georgia,serif;font-size:1.05rem;font-weight:800;'
            'color:#FFFBF4;line-height:1.2;letter-spacing:0.04em;">SMART HERITAGE<br>GUARD</div>'
            '<div style="font-size:0.74rem;color:#E6B97A;margin-top:3px;letter-spacing:0.03em;">'
            'Monument Conservation AI</div>'
            '</div>'
            '</div>'
        )
        st.markdown(sidebar_brand_html, unsafe_allow_html=True)

        page = st.radio("Navigation", SECTIONS, label_visibility="collapsed")

    if page == SECTIONS[0]:
        render_home()
    elif page == SECTIONS[1]:
        render_live_inspection()
    elif page == SECTIONS[2]:
        render_ai_analysis()
    elif page == SECTIONS[3]:
        render_defect_analysis()
    elif page == SECTIONS[4]:
        render_cleaning_recommendation()
    elif page == SECTIONS[5]:
        render_before_after()


if __name__ == "__main__":
    main()
