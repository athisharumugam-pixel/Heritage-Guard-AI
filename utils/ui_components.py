"""Resilient table and coordinate map helpers for SMART HERITAGE GUARD."""

import html
from typing import Dict, List
import streamlit as st


@st.cache_resource
def _load_pandas_and_altair():
    """Safely try importing pandas and altair once per session."""
    try:
        import pandas as pd
        import altair as alt

        return pd, alt
    except Exception:
        return None, None


def render_clean_table(rows: List[Dict]) -> None:
    """Render a list of row dicts as a dataframe or heritage-styled HTML table."""
    if not rows:
        st.info("No surface defects detected in the current image.")
        return

    pd, _ = _load_pandas_and_altair()
    if pd is not None:
        st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        return

    headers = list(rows[0].keys())
    th_html = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body_rows = []
    for row in rows:
        tds = "".join(f"<td>{html.escape(str(row.get(h, '')))}</td>" for h in headers)
        body_rows.append(f"<tr>{tds}</tr>")

    table_html = (
        '<div class="hg-table-wrap">'
        '<table class="hg-table">'
        f"<thead><tr>{th_html}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody>"
        "</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def render_coordinate_map(
    detections: List[Dict],
    surface_width_px: int,
    surface_height_px: int,
) -> None:
    """Render a 2D monument X/Y spatial coordinate map for detected defects."""
    if not detections:
        return

    pd, alt = _load_pandas_and_altair()
    if pd is not None and alt is not None:
        map_df = pd.DataFrame(
            [
                {
                    "Defect": (
                        f"Defect {d['defect_number']} – {d['defect_type']}"
                        if d.get("defect_number") is not None
                        else d["defect_type"]
                    ),
                    "Defect Type": d["defect_type"],
                    "X_Start": d["x1"],
                    "X_End": d["x2"],
                    "Y_Start": d["y1"],
                    "Y_End": d["y2"],
                    "X Coordinate": d["x_coord"],
                    "Y Coordinate": d["y_coord"],
                    "Z Coordinate": d["z_coord"],
                }
                for d in detections
            ]
        )
        rect_chart = (
            alt.Chart(map_df)
            .mark_rect(opacity=0.55, strokeWidth=2)
            .encode(
                x=alt.X("X_Start:Q", scale=alt.Scale(domain=[0, surface_width_px]), title="X Coordinate"),
                x2="X_End:Q",
                y=alt.Y("Y_Start:Q", scale=alt.Scale(domain=[surface_height_px, 0]), title="Y Coordinate"),
                y2="Y_End:Q",
                color=alt.Color(
                    "Defect Type:N",
                    scale=alt.Scale(
                        domain=["Dust", "Algae", "Stains", "Cracks"],
                        range=["#D4BA94", "#729E56", "#D99B26", "#E05A47"],
                    ),
                ),
                stroke=alt.Color(
                    "Defect Type:N",
                    scale=alt.Scale(
                        domain=["Dust", "Algae", "Stains", "Cracks"],
                        range=["#D4BA94", "#729E56", "#D99B26", "#E05A47"],
                    ),
                    legend=None,
                ),
                tooltip=["Defect", "X Coordinate", "Y Coordinate", "Z Coordinate"],
            )
            .properties(height=320)
        )
        st.altair_chart(rect_chart, width="stretch")
        return

    svg_w, svg_h = 720, 320
    pad_l, pad_t, pad_r, pad_b = 52, 22, 24, 38
    plot_w = svg_w - pad_l - pad_r
    plot_h = svg_h - pad_t - pad_b
    color_map = {
        "Dust": "#D4BA94",
        "Algae": "#729E56",
        "Stains": "#D99B26",
        "Cracks": "#E05A47",
    }

    rects = []
    for d in detections:
        x = pad_l + (d["x1"] / max(1, surface_width_px)) * plot_w
        y = pad_t + (d["y1"] / max(1, surface_height_px)) * plot_h
        rw = max(8.0, (d["width_px"] / max(1, surface_width_px)) * plot_w)
        rh = max(8.0, (d["height_px"] / max(1, surface_height_px)) * plot_h)
        c = color_map.get(d["defect_type"], "#C88A3B")
        label = (
            f"Defect {d['defect_number']} - {d['defect_type']}"
            if d.get("defect_number") is not None
            else d["defect_type"]
        )
        rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{rw:.1f}" height="{rh:.1f}" '
            f'fill="{c}" fill-opacity="0.30" stroke="{c}" stroke-width="2.5" rx="4"/>'
            f'<text x="{x + 6:.1f}" y="{y + 18:.1f}" fill="#FFFBF4" font-size="12" font-weight="bold">'
            f'{html.escape(label)}</text>'
        )

    svg = f"""
    <div class="hg-svg-card">
      <svg viewBox="0 0 {svg_w} {svg_h}" style="width:100%;height:auto;display:block;">
        <rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="#16110D" stroke="#47372B" stroke-width="1.5"/>
        {''.join(rects)}
        <text x="{pad_l + plot_w/2:.1f}" y="{svg_h - 10}" fill="#C7B8A5" font-size="12" text-anchor="middle">
          X Coordinate (Image Horizontal Axis)
        </text>
        <text x="16" y="{pad_t + plot_h/2:.1f}" fill="#C7B8A5" font-size="12" text-anchor="middle"
              transform="rotate(-90 16 {pad_t + plot_h/2:.1f})">
          Y Coordinate (Image Vertical Axis)
        </text>
      </svg>
    </div>
    """
    st.markdown(svg, unsafe_allow_html=True)
