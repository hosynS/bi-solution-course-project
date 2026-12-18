import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.db import (
    get_kpi_totals,
    get_municipality_metrics,
    get_revenue_trend,
)
from utils.theme import (
    COLORS,
    apply_metric_card_theme,
    calc_yoy_delta,
    style_plotly_chart,
)


def _simple_forecast(df: pd.DataFrame, value_col: str, periods: int = 3):
    if len(df) < 2:
        return None, None
    work = df.copy()
    work["x"] = range(len(work))
    x_mean = work["x"].mean()
    y_mean = work[value_col].mean()

    num = ((work["x"] - x_mean) * (work[value_col] - y_mean)).sum()
    den = ((work["x"] - x_mean) ** 2).sum()
    if den == 0:
        return None, None

    slope = num / den
    intercept = y_mean - slope * x_mean
    future_x = range(len(work), len(work) + periods)
    return [slope * x + intercept for x in future_x], slope


def render(selected_year: int, previous_year: int | None, municipalities: tuple[str, ...]):
    st.subheader("📊 Executive KPIs")
    curr = get_kpi_totals(selected_year, municipalities)
    prev = (
        get_kpi_totals(previous_year, municipalities)
        if previous_year is not None
        else None
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric(
            "💰 Total Revenue",
            f"€{curr['revenue']:,.0f}",
            calc_yoy_delta(curr["revenue"], prev["revenue"] if prev else None),
        )
    with c2:
        st.metric(
            "🧾 Transactions",
            f"{curr['transactions']:,}",
            calc_yoy_delta(curr["transactions"], prev["transactions"] if prev else None),
        )
    with c3:
        st.metric(
            "👥 Tracked Population",
            f"{curr['population']:,}",
            calc_yoy_delta(curr["population"], prev["population"] if prev else None),
        )
    with c4:
        st.metric(
            "🏆 Top Per-Capita Region",
            curr["top_municipality"],
            f"€{curr['top_rpc']:,.0f} / capita" if curr["top_rpc"] else None,
        )

    apply_metric_card_theme()
    st.markdown("---")

    # Row 1: Growth Trajectory & Revenue vs Population (Interactive Selection)
    st.subheader("📈 Revenue Trends & Market Penetration")
    col_trend, col_scatter = st.columns(2)

    with col_trend:
        trend_data = get_revenue_trend(municipalities)
        if not trend_data.empty:
            fig = go.Figure()
            fig.add_trace(
                go.Scatter(
                    x=trend_data["year"],
                    y=trend_data["revenue"],
                    mode="lines+markers",
                    name="Actual",
                    line=dict(color=COLORS["primary"], width=4, shape="spline"),
                    marker=dict(
                        size=8, color="white", line=dict(width=2, color=COLORS["primary"])
                    ),
                )
            )
            max_rev = trend_data["revenue"].max()
            max_year = trend_data.loc[trend_data["revenue"].idxmax(), "year"]
            fig.add_annotation(
                x=max_year,
                y=max_rev,
                text=f"Peak: €{max_rev / 1e6:.1f}M",
                showarrow=True,
                arrowhead=2,
                ax=0,
                ay=-36,
                font=dict(color=COLORS["primary"], size=12),
                bgcolor="rgba(255,255,255,0.85)",
                bordercolor=COLORS["primary"],
            )
            forecast, slope = _simple_forecast(trend_data, "revenue")
            trend_label = ""
            if forecast:
                future_years = list(
                    range(int(trend_data["year"].max()) + 1, int(trend_data["year"].max()) + 4)
                )
                fig.add_trace(
                    go.Scatter(
                        x=future_years,
                        y=forecast,
                        mode="lines",
                        name="Linear Forecast",
                        line=dict(color=COLORS["secondary"], dash="dot", width=3),
                    )
                )
                trend_label = "📈 Upward" if slope > 0 else "📉 Downward"

            fig.update_layout(
                title=f"<b>Revenue Growth Trajectory</b> {trend_label}",
                xaxis_title=None,
                yaxis_title="Revenue (€)",
                hovermode="x unified",
            )
            st.plotly_chart(style_plotly_chart(fig, height=400), use_container_width=True)
        else:
            st.info("Select at least one municipality to view the revenue trajectory.")

    with col_scatter:
        mun_df = get_municipality_metrics(selected_year, municipalities).dropna(
            subset=["revenue_per_capita"]
        )
        if not mun_df.empty:
            fig = px.scatter(
                mun_df,
                x="population",
                y="total_revenue",
                size="revenue_per_capita",
                color="municipality",
                color_discrete_sequence=COLORS["palette"],
                hover_data={
                    "population": ":,",
                    "total_revenue": ":€,.0f",
                    "revenue_per_capita": ":€,.2f",
                    "total_transactions": ":,",
                },
                title=f"<b>Revenue vs. Population ({selected_year})</b> — click a bubble to spotlight",
            )
            fig.update_layout(clickmode="event+select", showlegend=False)
            event = st.plotly_chart(
                style_plotly_chart(fig, height=400),
                use_container_width=True,
                on_select="rerun",
                selection_mode="points",
            )
            if event and event.selection.get("points"):
                idx = event.selection["points"][0]["point_index"]
                if 0 <= idx < len(mun_df):
                    st.session_state["spotlight_municipality"] = mun_df.iloc[idx][
                        "municipality"
                    ]
        else:
            st.warning("No municipality metrics available for the current filter.")

    # Interactive Spotlight Banner when a municipality is selected
    spotlight = st.session_state.get("spotlight_municipality")
    if spotlight and not mun_df.empty and spotlight in mun_df["municipality"].values:
        row = mun_df[mun_df["municipality"] == spotlight].iloc[0]
        st.info(
            f"🎯 **Spotlight — {spotlight} ({selected_year})**: "
            f"Revenue **€{row['total_revenue']:,.0f}** | "
            f"Population **{int(row['population']):,}** | "
            f"Rev/Capita **€{row['revenue_per_capita']:,.2f}** | "
            f"Transactions **{int(row['total_transactions']):,}** "
            f"*(Switch to 'Municipality Deep Dive' in the sidebar for full multi-year history)*"
        )

    st.markdown("---")

    # Row 2: Revenue Per Capita Ranking with Average Benchmark
    st.subheader("🏅 Per-Capita Spending Benchmark")
    if not mun_df.empty:
        ranking_df = mun_df.sort_values("revenue_per_capita", ascending=True)
        avg_rpc = ranking_df["revenue_per_capita"].mean()
        bar_colors = [
            COLORS["primary"] if v >= avg_rpc else COLORS["alert"]
            for v in ranking_df["revenue_per_capita"]
        ]
        fig = go.Figure(
            go.Bar(
                x=ranking_df["revenue_per_capita"],
                y=ranking_df["municipality"],
                orientation="h",
                marker_color=bar_colors,
                text=[f"€{v:,.0f}" for v in ranking_df["revenue_per_capita"]],
                textposition="outside",
            )
        )
        fig.add_vline(
            x=avg_rpc,
            line_dash="dash",
            line_color=COLORS["neutral"],
            annotation_text=f"Regional Avg: €{avg_rpc:,.0f}",
            annotation_position="top right",
        )
        fig.update_layout(
            title=f"<b>Revenue Per Capita by Municipality ({selected_year})</b>",
            xaxis_title="Revenue per Capita (€)",
            yaxis_title=None,
        )
        st.plotly_chart(style_plotly_chart(fig, height=430), use_container_width=True)
