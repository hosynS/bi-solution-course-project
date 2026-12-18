from datetime import datetime
import streamlit as st
from streamlit_option_menu import option_menu

from utils.db import get_available_years, get_municipalities
from utils.theme import COLORS, apply_theme_css
from views import (
    data_explorer,
    municipality_deep_dive,
    overview,
    products_seasonality,
    tourism_flow,
)

# ============================================
# PAGE CONFIG & UNIFIED THEME
# ============================================
st.set_page_config(page_title="Åland Grocery BI", layout="wide", page_icon="🥦")
apply_theme_css()

# ============================================
# HEADER
# ============================================
col_title, col_badge = st.columns([4, 1])
with col_title:
    st.markdown("# 🥦 Åland Fresh Market BI")
    st.markdown("### Grocery Sales, Demographics & Tourism Intelligence")

with col_badge:
    st.markdown(
        f"""
        <div style='background-color: {COLORS['primary']}; color: white;
                    padding: 8px 15px; border-radius: 20px; text-align: center;
                    font-weight: bold; box-shadow: 0 4px 6px rgba(0,0,0,0.1);'>
            🟢 LIVE WAREHOUSE
        </div>
        <div style='font-size: 11px; text-align: center; color: #757575; margin-top: 5px;'>
            {datetime.now().strftime('%Y-%m-%d')}
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("---")

# ============================================
# SIDEBAR NAVIGATION & GLOBAL FILTERS
# ============================================
with st.sidebar:
    selected_page = option_menu(
        menu_title="Navigation",
        options=[
            "Executive Overview",
            "Product & Seasonality",
            "Tourism & Flow",
            "Municipality Deep Dive",
            "Regional Explorer",
        ],
        icons=[
            "speedometer2",
            "grid-3x3-gap",
            "airplane",
            "geo-alt",
            "table",
        ],
        menu_icon="bar-chart-line",
        default_index=0,
        styles={
            "container": {"padding": "4px!important", "background-color": "#f8f9fa"},
            "icon": {"color": COLORS["primary"], "font-size": "16px"},
            "nav-link": {
                "font-size": "14px",
                "text-align": "left",
                "margin": "2px 0",
                "--hover-color": "#e0f2f1",
            },
            "nav-link-selected": {
                "background-color": COLORS["primary"],
                "color": "#ffffff",
                "font-weight": "600",
            },
        },
    )

    st.markdown("---")
    st.header("🔍 Global Filters")

    available_years = get_available_years()
    selected_year = st.selectbox("📅 Select Year", available_years)
    previous_year = (
        selected_year - 1 if (selected_year - 1) in available_years else None
    )

    all_municipalities = get_municipalities()
    selected_municipalities = st.multiselect(
        "🏘️ Municipalities",
        all_municipalities,
        default=all_municipalities,
    )
    mun_tuple = tuple(selected_municipalities)

    st.markdown("---")
    st.info(
        f"Active scope: **{len(mun_tuple)}** of **{len(all_municipalities)}** "
        f"municipalities in **{selected_year}**."
    )

# ============================================
# ROUTE TO SELECTED VIEW
# ============================================
if selected_page == "Executive Overview":
    overview.render(selected_year, previous_year, mun_tuple)
elif selected_page == "Product & Seasonality":
    products_seasonality.render(selected_year, mun_tuple)
elif selected_page == "Tourism & Flow":
    tourism_flow.render(selected_year, mun_tuple)
elif selected_page == "Municipality Deep Dive":
    municipality_deep_dive.render(selected_year)
elif selected_page == "Regional Explorer":
    data_explorer.render(selected_year, mun_tuple)

# ============================================
# FOOTER
# ============================================
st.markdown("---")
st.markdown(
    f"""
    <div style='text-align: center; color: {COLORS['neutral']}; font-size: 0.9rem;'>
        📊 Data: Grocery Sales (Local) • Population (ÅSUB API) • Tourism (Local)<br>
        Built with ❤️ by Saddam using Streamlit + DuckDB | BI Solutions Hackathon 2026
    </div>
    """,
    unsafe_allow_html=True,
)
