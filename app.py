"""SMART HERITAGE GUARD – AI-Powered Monument Inspection & Conservation Platform."""

from io import BytesIO
from typing import Dict, List, Optional, Tuple
import streamlit as st
from PIL import Image

from ai.detector import ALLOWED_DEFECTS, MonumentDefectDetector
from data.demo_data import CLEANING_RULES
from utils.image_utils import (
    create_wipe_comparison,
    crop_defect_region,
    draw_detected_regions,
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


def _init_session_state() -> None:
    """Initialize shared state across navigation pages."""
    if "uploaded_image_bytes" not in st.session_state:
        st.session_state["uploaded_image_bytes"] = None
    if "uploaded_image_name" not in st.session_state:
        st.session_state["uploaded_image_name"] = None
    if "uploaded_image_hash" not in st.session_state:
        st.session_state["uploaded_image_hash"] = None
    if "detected_defects" not in st.session_state:
        st.session_state["detected_defects"] = []
    if "active_filter_types" not in st.session_state:
        st.session_state["active_filter_types"] = list(ALLOWED_DEFECTS)


@st.cache_resource
def _get_detector() -> MonumentDefectDetector:
    """Create and cache the monument defect detector instance."""
    return MonumentDefectDetector()


def _get_uploaded_image() -> Optional[Image.Image]:
    """Return the active uploaded monument image from session state, if present."""
    raw_bytes = st.session_state.get("uploaded_image_bytes")
    if raw_bytes is None:
        return None
    return Image.open(BytesIO(raw_bytes)).convert("RGB")


def _analyze_uploaded_image(image: Image.Image) -> List[Dict]:
    """Run real surface analysis on the uploaded image and store results."""
    detector = _get_detector()
    detections = detector.detect(image)
    st.session_state["detected_defects"] = detections
    return detections


def _get_filtered_detections() -> Tuple[Optional[Image.Image], List[Dict]]:
    """Return the active uploaded image and filtered detections."""
    img = _get_uploaded_image()
    if img is None:
        return None, []
    allowed = set(st.session_state.get("active_filter_types", ALLOWED_DEFECTS))
    detections = [
        d for d in st.session_state.get("detected_defects", []) if d["defect_type"] in allowed
    ]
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
        'Open <strong>Live Inspection</strong> from the sidebar to upload a monument photograph. '
        'The same uploaded image will automatically appear here for analysis and conservation guidance.'
        '</p></div>',
        unsafe_allow_html=True,
    )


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
        "Upload a monument surface photograph to begin inspection.",
    )

    upload_col, preview_col = st.columns([1.0, 1.5], gap="large")

    with upload_col:
        st.markdown(
            '<div class="hg-surface-card">'
            '<h4 style="margin:0 0 0.35rem 0;color:#E6B97A;">Monument Image Upload</h4>'
            '<p style="margin:0;color:#D5C6B3;font-size:0.93rem;">'
            'Select a clear photograph of a stone or heritage structure. Once uploaded, '
            'it is carried across AI Analysis, Defect Analysis, and Cleaning Recommendation.'
            '</p></div>',
            unsafe_allow_html=True,
        )

        uploaded_file = st.file_uploader(
            "Upload Monument Image",
            type=["jpg", "jpeg", "png", "webp"],
            label_visibility="collapsed",
        )

        if uploaded_file is not None:
            raw_bytes = uploaded_file.getvalue()
            file_sig = f"{uploaded_file.name}:{len(raw_bytes)}"
            if st.session_state["uploaded_image_hash"] != file_sig:
                st.session_state["uploaded_image_bytes"] = raw_bytes
                st.session_state["uploaded_image_name"] = uploaded_file.name
                st.session_state["uploaded_image_hash"] = file_sig
                img = Image.open(BytesIO(raw_bytes)).convert("RGB")
                _analyze_uploaded_image(img)
            st.success("Monument image uploaded and ready for inspection.")

        if st.session_state["uploaded_image_bytes"] is not None:
            if st.button("Clear Uploaded Image", width="stretch"):
                st.session_state["uploaded_image_bytes"] = None
                st.session_state["uploaded_image_name"] = None
                st.session_state["uploaded_image_hash"] = None
                st.session_state["detected_defects"] = []
                st.rerun()

    with preview_col:
        active_img = _get_uploaded_image()
        if active_img is not None:
            caption_name = st.session_state.get("uploaded_image_name") or "Uploaded Monument Image"
            st.image(active_img, caption=caption_name, width="stretch")
        else:
            st.markdown(
                '<div class="hg-surface-card" style="min-height:280px;display:flex;align-items:center;justify-content:center;text-align:center;">'
                '<div>'
                '<p style="color:#E6B97A;font-size:1.08rem;font-weight:600;margin-bottom:0.35rem;">'
                'Awaiting Monument Photograph</p>'
                '<p style="color:#C7B8A5;font-size:0.92rem;margin:0;">'
                'Upload an image on the left to preview it here.</p>'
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

    active_img = _get_uploaded_image()
    if active_img is None:
        _render_missing_image_notice()
        return

    if not st.session_state.get("detected_defects") and st.session_state.get("uploaded_image_bytes"):
        _analyze_uploaded_image(active_img)

    _, detections = _get_filtered_detections()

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
            _analyze_uploaded_image(active_img)
            st.rerun()

        st.markdown("#### Detected Conditions")
        present_types = []
        for dtype in ALLOWED_DEFECTS:
            if any(d["defect_type"] == dtype for d in detections):
                present_types.append(dtype)

        if present_types:
            pill_styles = {
                "Dust": "hg-pill-sand",
                "Algae": "hg-pill-moss",
                "Stains": "hg-pill-amber",
                "Cracks": "hg-pill-danger",
            }
            for dtype in present_types:
                rule = CLEANING_RULES[dtype]
                st.markdown(
                    f'<div class="hg-defect-badge" style="border-left: 4px solid {rule["color_hex"]};">'
                    f'<span class="hg-defect-name">{dtype}</span>'
                    f'<span class="hg-pill {pill_styles[dtype]}">{rule["safety_level"]}</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.info("No Dust, Algae, Stains, or Cracks regions detected under the active filter.")

    with img_col:
        if detections:
            annotated = draw_detected_regions(active_img, detections)
            st.image(annotated, caption="Detected Surface Conditions", width="stretch")
        else:
            st.image(active_img, caption="Uploaded Monument Image", width="stretch")


# ---------------------------------------------------------------------------
# 4. Defect Analysis
# ---------------------------------------------------------------------------
def render_defect_analysis() -> None:
    _render_section_header(
        "Defect Analysis",
        "Measured bounding dimensions and spatial coordinates extracted from the uploaded image.",
    )

    active_img, detections = _get_filtered_detections()
    if active_img is None:
        _render_missing_image_notice()
        return

    if not detections:
        st.info("No defects detected for the selected surface conditions.")
        return

    rows = []
    for det in detections:
        rows.append(
            {
                "Defect Type": det["defect_type"],
                "Width (px)": det["width_px"],
                "Height (px)": det["height_px"],
                "X Coordinate (px)": det["x_coord"],
                "Y Coordinate (px)": det["y_coord"],
                "Z Coordinate": det["z_coord"],
            }
        )

    render_clean_table(rows)
    st.caption(
        "Note: X and Y coordinates are measured directly from the image analysis. "
        "Z Coordinate displays N/A because depth or calibrated 3D measurement data is unavailable."
    )

    st.markdown("#### Spatial Coordinate Map")
    img_w, img_h = active_img.size
    render_coordinate_map(detections, surface_width_px=img_w, surface_height_px=img_h)


# ---------------------------------------------------------------------------
# 5. Cleaning Recommendation
# ---------------------------------------------------------------------------
def render_cleaning_recommendation() -> None:
    _render_section_header(
        "Cleaning Recommendation",
        "Conservation-safe cleaning methods tailored to each detected defect region.",
    )

    active_img, detections = _get_filtered_detections()
    if active_img is None:
        _render_missing_image_notice()
        return

    if not detections:
        st.info("No surface defects detected in the current inspection image.")
        return

    cracks_present = any(d["defect_type"] == "Cracks" for d in detections)
    if cracks_present:
        st.error(
            "Structural cracks detected: **No automatic cleaning.** "
            "Never send cracks to automatic cleaning — flagged for human inspection and conservation expert assessment."
        )

    for det in detections:
        dtype = det["defect_type"]
        rule = CLEANING_RULES[dtype]
        cropped_img = crop_defect_region(active_img, det)
        danger_cls = "hg-clean-danger" if dtype == "Cracks" else ""

        pill_map = {
            "Dust": "hg-pill-sand",
            "Algae": "hg-pill-moss",
            "Stains": "hg-pill-amber",
            "Cracks": "hg-pill-danger",
        }

        img_col, detail_col = st.columns([0.9, 1.8], gap="large")
        with img_col:
            st.image(cropped_img, caption=f"Detected Region: {dtype}", width="stretch")

        with detail_col:
            extra_html = ""
            if rule["alternative_method"]:
                extra_html += (
                    f"<p class='hg-clean-field'><strong>Alternative:</strong> "
                    f"{rule['alternative_method']}</p>"
                )
            if rule["action_note"]:
                extra_html += (
                    f"<p class='hg-clean-field'><strong>Action:</strong> "
                    f"{rule['action_note']}</p>"
                )

            card_html = (
                f'<div class="hg-clean-card {danger_cls}" style="border-left: 5px solid {rule["color_hex"]};">'
                '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">'
                f'<h3 class="hg-clean-title" style="margin:0;">{dtype}</h3>'
                f'<span class="hg-pill {pill_map[dtype]}">{rule["safety_level"]}</span>'
                '</div>'
                f'<p class="hg-clean-field"><strong>Method:</strong> {rule["recommended_method"]}</p>'
                f'{extra_html}'
                f'<p class="hg-clean-field"><strong>Explanation:</strong> {rule["explanation"]}</p>'
                '</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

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
