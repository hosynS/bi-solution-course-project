from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.db import (
    get_category_breakdown,
    get_category_month_matrix,
    get_monthly_sales,
)
from utils.theme import COLORS, style_plotly_chart


def render(selected_year: int, municipalities: tuple[str, ...]):
    st.subheader(f"🍊 Product Mix & Seasonality ({selected_year})")

    cat_df = get_category_breakdown(selected_year, municipalities)
    monthly_df = get_monthly_sales(selected_year, municipalities)
    matrix_df = get_category_month_matrix(selected_year, municipalities)

    col_tree, col_monthly = st.columns(2)

    with col_tree:
        if not cat_df.empty:
            fig = px.treemap(
                cat_df,
                path=["category"],
                values="total_revenue",
                color="avg_transaction_value",
                color_continuous_scale=["#B2DFDB", COLORS["primary"], COLORS["primary_dark"]],
                hover_data={
                    "total_revenue": ":€,.0f",
                    "total_transactions": ":,",
                    "avg_transaction_value": ":€,.2f",
                },
                title="<b>Category Revenue Share & Avg Basket</b>",
            )
            fig.update_traces(textinfo="label+percent entry+value")
            st.plotly_chart(style_plotly_chart(fig, height=420), use_container_width=True)
        else:
            st.info("No category data available for the current filter.")

    with col_monthly:
        if not monthly_df.empty:
            monthly_df["month_name"] = monthly_df["month"].apply(
                lambda m: datetime(2000, int(m), 1).strftime("%b")
            )
            fig = px.bar(
                monthly_df,
                x="month_name",
                y="total_revenue",
                color="total_revenue",
                color_continuous_scale=[(0, "#E0F2F1"), (1, COLORS["primary"])],
                hover_data={"total_revenue": ":€,.0f", "total_transactions": ":,"},
                title="<b>Monthly Revenue Seasonality</b>",
            )
            fig.update_layout(
                coloraxis_showscale=False,
                xaxis_title=None,
                yaxis_title="Revenue (€)",
            )
            st.plotly_chart(style_plotly_chart(fig, height=420), use_container_width=True)
        else:
            st.info("No monthly sales data available for the current filter.")

    st.markdown("---")
    st.subheader("🔥 Category × Month Seasonality Heatmap")

    if not matrix_df.empty:
        matrix_df["month_name"] = matrix_df["month"].apply(
            lambda m: datetime(2000, int(m), 1).strftime("%b")
        )
        month_order = [datetime(2000, m, 1).strftime("%b") for m in range(1, 13)]
        pivot = (
            matrix_df.pivot(index="category", columns="month_name", values="total_revenue")
            .reindex(columns=[m for m in month_order if m in matrix_df["month_name"].unique()])
            .fillna(0)
        )

        fig = go.Figure(
            data=go.Heatmap(
                z=pivot.values,
                x=pivot.columns.tolist(),
                y=pivot.index.tolist(),
                colorscale=[[0, "#E0F2F1"], [0.5, "#26A69A"], [1, "#004D40"]],
                hovertemplate="Category: %{y}<br>Month: %{x}<br>Revenue: €%{z:,.0f}<extra></extra>",
            )
        )
        fig.update_layout(
            title=f"<b>Monthly Revenue Intensity by Category ({selected_year})</b>",
            xaxis_title=None,
            yaxis_title=None,
        )
        st.plotly_chart(style_plotly_chart(fig, height=380), use_container_width=True)
    else:
        st.info("No category-month matrix data available.")
