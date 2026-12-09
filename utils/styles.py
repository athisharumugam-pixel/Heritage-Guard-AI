"""Custom CSS and SVG branding for SMART HERITAGE GUARD.

Tamil Nadu heritage-inspired stone, bronze, cream, and dark brown palette
with generous spacing and responsive layout for laptop and mobile devices.
"""

import base64
from pathlib import Path
import streamlit as st


SIDEBAR_LOGO_SVG = (
    '<svg width="46" height="46" viewBox="0 0 64 64" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" aria-label="Smart Heritage Guard Logo">'
    '<defs>'
    '<linearGradient id="bronzeGrad" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#E7B874"/>'
    '<stop offset="55%" stop-color="#C88A3B"/>'
    '<stop offset="100%" stop-color="#8C5820"/>'
    '</linearGradient>'
    '<linearGradient id="shieldFill" x1="12" y1="8" x2="52" y2="56" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#2B2118"/>'
    '<stop offset="100%" stop-color="#17110C"/>'
    '</linearGradient>'
    '</defs>'
    '<path d="M32 5L53 13V30C53 43.5 43.8 54 32 59C20.2 54 11 43.5 11 30V13L32 5Z" '
    'fill="url(#shieldFill)" stroke="url(#bronzeGrad)" stroke-width="2.4"/>'
    '<path d="M29 15H35L36.5 19H27.5L29 15Z" fill="#E7B874"/>'
    '<path d="M25.5 21H38.5L40 25.5H24L25.5 21Z" fill="url(#bronzeGrad)"/>'
    '<path d="M22 27.5H42L44 33H20L22 27.5Z" fill="url(#bronzeGrad)"/>'
    '<path d="M18.5 35H45.5V43.5H36V38.5H28V43.5H18.5V35Z" fill="#F5EFE6" fill-opacity="0.92"/>'
    '<circle cx="32" cy="12" r="2" fill="#F5EFE6"/>'
    '<circle cx="17" cy="24" r="1.8" fill="#E7B874"/>'
    '<circle cx="47" cy="24" r="1.8" fill="#E7B874"/>'
    '<path d="M17 24H23M41 24H47" stroke="#E7B874" stroke-width="1.2" stroke-opacity="0.8"/>'
    '<path d="M21 47.5C25 45.5 39 45.5 43 47.5" stroke="#C88A3B" stroke-width="1.8" stroke-linecap="round"/>'
    '</svg>'
)


def get_gopuram_data_uri() -> str:
    """Return a base64 data URI for the local Tamil Nadu gopuram image if present."""
    for candidate in (
        Path("assets/gopuram_bg.png"),
        Path("assets/gopuram_bg.jpg"),
        Path("assets/gopuram_bg.jpeg"),
    ):
        if candidate.exists():
            raw = candidate.read_bytes()
            ext = candidate.suffix.lstrip(".").lower()
            mime = "jpeg" if ext in ("jpg", "jpeg") else ext
            encoded = base64.b64encode(raw).decode("ascii")
            return f"data:image/{mime};base64,{encoded}"
    return ""


CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --hg-bg-dark: #16110D;
    --hg-surface: #221A14;
    --hg-surface-soft: #2B2119;
    --hg-cream: #F5EFE6;
    --hg-sand: #D5C6B3;
    --hg-bronze: #C88A3B;
    --hg-bronze-light: #E6B97A;
    --hg-border: rgba(200, 138, 59, 0.28);
}

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

.block-container {
    padding-top: 1.6rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

/* Sidebar styling */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #120D0A 0%, #1C1510 100%);
    border-right: 1px solid rgba(200, 138, 59, 0.24);
}

section[data-testid="stSidebar"] .stRadio > div {
    gap: 0.35rem;
}

section[data-testid="stSidebar"] label[data-baseweb="radio"] {
    background: rgba(245, 239, 230, 0.03);
    border: 1px solid rgba(200, 138, 59, 0.12);
    border-radius: 10px;
    padding: 0.45rem 0.75rem;
    transition: all 0.18s ease;
}

section[data-testid="stSidebar"] label[data-baseweb="radio"]:hover {
    background: rgba(200, 138, 59, 0.12);
    border-color: rgba(200, 138, 59, 0.42);
}

/* Consistent rounded buttons */
.stButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.2rem !important;
    border: 1px solid rgba(200, 138, 59, 0.45) !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease !important;
}

.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 16px rgba(200, 138, 59, 0.22);
}

/* Home Hero with Tamil Nadu Temple Gopuram Backdrop */
.hg-home-hero {
    position: relative;
    border-radius: 20px;
    overflow: hidden;
    min-height: 520px;
    display: flex;
    align-items: center;
    padding: 3.2rem 3rem;
    background-size: cover;
    background-position: center;
    box-shadow: 0 20px 48px rgba(0, 0, 0, 0.48);
    border: 1px solid rgba(230, 185, 122, 0.35);
}

.hg-home-content {
    position: relative;
    z-index: 2;
    max-width: 720px;
}

.hg-home-title {
    font-family: 'Cinzel', Georgia, serif;
    color: #FFFBF4;
    font-size: 3rem;
    font-weight: 800;
    letter-spacing: 0.06em;
    line-height: 1.15;
    margin: 0 0 1.75rem 0;
    text-shadow: 0 4px 18px rgba(0, 0, 0, 0.65);
}

.hg-home-points {
    list-style: none;
    padding: 0;
    margin: 0;
    display: flex;
    flex-direction: column;
    gap: 0.95rem;
}

.hg-home-points li {
    background: rgba(24, 18, 13, 0.72);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border-left: 4px solid #C88A3B;
    border-radius: 12px;
    padding: 0.9rem 1.2rem;
    color: #F7F1E5;
    font-size: 1.04rem;
    font-weight: 500;
    line-height: 1.45;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
}

.hg-home-points li span.hg-pt-num {
    color: #E6B97A;
    font-weight: 700;
    margin-right: 0.55rem;
}

/* Section Headers */
.hg-section-header {
    margin-bottom: 1.6rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid rgba(200, 138, 59, 0.28);
}

.hg-section-header h2 {
    font-family: 'Cinzel', Georgia, serif;
    color: #F7F1E5;
    font-size: 1.75rem;
    font-weight: 700;
    letter-spacing: 0.03em;
    margin: 0;
}

.hg-section-header p {
    color: #C7B8A5;
    font-size: 0.96rem;
    margin: 0.35rem 0 0 0;
}

/* Surface / Heritage Cards */
.hg-surface-card {
    background: linear-gradient(145deg, #251C15 0%, #1D1610 100%);
    border-radius: 16px;
    padding: 1.4rem 1.5rem;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28);
    margin-bottom: 1.1rem;
}

.hg-cream-banner {
    background: #F5EFE6;
    color: #2A1E15;
    border-radius: 14px;
    padding: 1rem 1.35rem;
    margin-bottom: 1.35rem;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.22);
    border-left: 5px solid #B07428;
}

/* AI Analysis Defect Pill Cards */
.hg-defect-badge {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #241B14;
    border-radius: 14px;
    padding: 0.95rem 1.2rem;
    margin-bottom: 0.75rem;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.22);
}

.hg-defect-name {
    font-size: 1.08rem;
    font-weight: 700;
    color: #F7F1E5;
}

/* Cleaning Recommendation Cards */
.hg-clean-card {
    background: linear-gradient(145deg, #261D16 0%, #1E1711 100%);
    border-radius: 16px;
    padding: 1.35rem 1.5rem;
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.28);
    margin-bottom: 1.25rem;
}

.hg-clean-title {
    font-family: 'Cinzel', Georgia, serif;
    font-size: 1.35rem;
    font-weight: 700;
    color: #FFFBF4;
    margin: 0 0 0.6rem 0;
}

.hg-clean-field {
    color: #E8DFD1;
    font-size: 0.96rem;
    line-height: 1.55;
    margin: 0.4rem 0;
}

.hg-clean-field strong {
    color: #E6B97A;
}

.hg-clean-danger {
    background: linear-gradient(145deg, #351916 0%, #241210 100%);
    border-left: 5px solid #E05A47;
}

.hg-clean-danger .hg-clean-field strong {
    color: #FCA5A5;
}

/* Pill tags */
.hg-pill {
    display: inline-block;
    padding: 0.24rem 0.75rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.02em;
}

.hg-pill-bronze { background: rgba(200, 138, 59, 0.22); color: #F0C98D; }
.hg-pill-moss   { background: rgba(114, 158, 86, 0.22); color: #B8DF9E; }
.hg-pill-sand   { background: rgba(212, 186, 148, 0.20); color: #EAE0D0; }
.hg-pill-amber  { background: rgba(217, 155, 38, 0.22); color: #FAD07A; }
.hg-pill-danger { background: rgba(224, 90, 71, 0.22); color: #FCA5A5; }

/* Heritage styled fallback table */
.hg-table-wrap {
    width: 100%;
    overflow-x: auto;
    border-radius: 14px;
    background: #221A14;
    box-shadow: 0 10px 26px rgba(0, 0, 0, 0.28);
    margin-bottom: 1.25rem;
}

.hg-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.94rem;
    color: #F5EFE6;
    min-width: 540px;
}

.hg-table thead th {
    background: #1A130E;
    color: #E6B97A;
    text-align: left;
    padding: 0.85rem 1rem;
    font-weight: 700;
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.hg-table tbody td {
    padding: 0.82rem 1rem;
    border-bottom: 1px solid rgba(245, 239, 230, 0.07);
    color: #EFE6D8;
}

.hg-table tbody tr:hover {
    background: rgba(200, 138, 59, 0.10);
}

.hg-svg-card {
    background: #221A14;
    border-radius: 16px;
    padding: 1.15rem;
    box-shadow: 0 10px 24px rgba(0, 0, 0, 0.25);
    margin-bottom: 1.25rem;
}

/* Responsive adjustments for mobile */
@media (max-width: 768px) {
    .block-container {
        padding-top: 1rem;
        padding-left: 0.85rem;
        padding-right: 0.85rem;
    }
    .stButton > button {
        min-height: 44px !important;
        width: 100%;
    }
    .hg-home-hero {
        min-height: 400px;
        padding: 1.75rem 1.25rem;
    }
    .hg-home-title {
        font-size: 1.85rem;
    }
    .hg-home-points li {
        font-size: 0.95rem;
        padding: 0.78rem 1rem;
    }
    .hg-section-header h2 {
        font-size: 1.4rem;
    }
    .hg-clean-card, .hg-surface-card {
        padding: 1.1rem 1.1rem;
    }
}
</style>
"""


def inject_styles() -> None:
    """Inject heritage CSS styling into the Streamlit page."""
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
