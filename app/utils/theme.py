import plotly.express as px
import streamlit as st
from streamlit_extras.metric_cards import style_metric_cards

COLORS = {
    "primary": "#009688",
    "primary_dark": "#00796B",
    "secondary": "#FF9800",
    "accent": "#26A69A",
    "alert": "#E53935",
    "purple": "#7B1FA2",
    "neutral": "#546E7A",
    "background": "#FFFFFF",
    "palette": px.colors.qualitative.Prism,
}


def apply_theme_css():
    """Apply consistent Modern Teal BI styling across all views."""
    st.markdown(
        """
        <style>
            .main .block-container {
                padding-top: 1.1rem;
                padding-bottom: 2rem;
            }
            h1, h2, h3 {
                color: #009688 !important;
                font-family: 'Segoe UI', sans-serif;
            }
            [data-testid="stSidebar"] {
                background-color: #f8f9fa;
                border-right: 1px solid #e0e0e0;
            }
            .stDownloadButton button {
                background-color: #009688 !important;
                color: white !important;
                border-radius: 20px;
                border: none;
            }
            .stDownloadButton button:hover {
                background-color: #00796b !important;
            }
            [data-testid="stPlotlyChart"] {
                background-color: #ffffff !important;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
                padding: 10px;
                border: 1px solid #e0e0e0;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_metric_card_theme():
    """Style native st.metric cards consistently using streamlit-extras."""
    style_metric_cards(
        background_color="#FFFFFF",
        border_left_color=COLORS["primary"],
        border_color="#E0E0E0",
        border_radius_px=10,
        box_shadow=True,
    )


def style_plotly_chart(fig, height: int | None = None):
    """Apply clean, transparent-canvas executive styling to Plotly figures."""
    layout_kwargs = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#424242"),
        xaxis=dict(gridcolor="#f0f0f0", linecolor="#e0e0e0"),
        yaxis=dict(gridcolor="#f0f0f0", linecolor="#e0e0e0"),
        margin=dict(l=20, r=20, t=44, b=20),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    if height is not None:
        layout_kwargs["height"] = height
    fig.update_layout(**layout_kwargs)
    return fig


def calc_yoy_delta(current: float | None, previous: float | None) -> str | None:
    if previous and previous != 0 and current is not None:
        return f"{((current - previous) / previous) * 100:+.1f}% YoY"
    return None
