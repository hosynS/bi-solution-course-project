import plotly.express as px
import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder

from utils.db import (
    get_category_breakdown,
    get_municipalities,
    get_municipality_history,
)
from utils.theme import (
    COLORS,
    apply_metric_card_theme,
    calc_yoy_delta,
    style_plotly_chart,
)


def render(selected_year: int):
    all_muns = get_municipalities()
    default_mun = st.session_state.get("spotlight_municipality")
    default_idx = all_muns.index(default_mun) if default_mun in all_muns else 0

    col_sel, col_note = st.columns([2, 3])
    with col_sel:
        selected_mun = st.selectbox(
            "🏘️ Choose Municipality for Deep Dive",
            all_muns,
            index=default_idx,
            key="deep_dive_municipality",
        )
        st.session_state["spotlight_municipality"] = selected_mun
    with col_note:
        st.caption(
            f"Showing full historical performance for **{selected_mun}** alongside "
            f"its **{selected_year}** category mix."
        )

    df = get_municipality_history(selected_mun)
    if df.empty:
        st.error(f"No data found for {selected_mun}.")
        return

    latest_year = int(df["year"].max())
    latest = df[df["year"] == latest_year].iloc[0]
    prev_rows = df[df["year"] == (latest_year - 1)]
    prev = prev_rows.iloc[0] if not prev_rows.empty else None

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("📅 Latest Year", latest_year)
    with c2:
        st.metric(
            "💰 Revenue",
            f"€{latest['total_revenue']:,.0f}",
            calc_yoy_delta(latest["total_revenue"], prev["total_revenue"] if prev is not None else None),
        )
    with c3:
        pop_val = latest["population"]
        prev_pop = prev["population"] if prev is not None else None
        st.metric(
            "👥 Population",
            f"{int(pop_val):,}" if pop_val == pop_val else "N/A",
            calc_yoy_delta(pop_val, prev_pop) if pop_val == pop_val else None,
        )
    with c4:
        rpc_val = latest["revenue_per_capita"]
        st.metric(
            "💳 Rev / Capita",
            f"€{rpc_val:,.2f}" if rpc_val == rpc_val else "N/A",
        )

    apply_metric_card_theme()
    st.markdown("---")

    col_hist, col_cat = st.columns(2)
    with col_hist:
        fig = px.line(
            df,
            x="year",
            y="total_revenue",
            markers=True,
            title=f"<b>{selected_mun} Revenue History ({int(df['year'].min())}–{latest_year})</b>",
        )
        fig.update_traces(line_color=COLORS["primary"], line_width=3)
        fig.update_layout(xaxis_title=None, yaxis_title="Revenue (€)")
        st.plotly_chart(style_plotly_chart(fig, height=380), use_container_width=True)

    with col_cat:
        cat_df = get_category_breakdown(selected_year, (selected_mun,))
        if not cat_df.empty:
            fig_cat = px.bar(
                cat_df,
                x="total_revenue",
                y="category",
                orientation="h",
                color="total_revenue",
                color_continuous_scale=[(0, "#E0F2F1"), (1, COLORS["primary"])],
                title=f"<b>Category Mix in {selected_mun} ({selected_year})</b>",
            )
            fig_cat.update_layout(
                coloraxis_showscale=False,
                yaxis={"categoryorder": "total ascending"},
                xaxis_title="Revenue (€)",
                yaxis_title=None,
            )
            st.plotly_chart(style_plotly_chart(fig_cat, height=380), use_container_width=True)
        else:
            st.info(f"No category breakdown for {selected_mun} in {selected_year}.")

    col_tx, col_pop = st.columns(2)
    with col_tx:
        fig_tx = px.bar(
            df.dropna(subset=["transactions_per_capita"]),
            x="year",
            y="transactions_per_capita",
            title="<b>Transactions per Capita</b>",
            color_discrete_sequence=[COLORS["secondary"]],
        )
        fig_tx.update_layout(xaxis_title=None, yaxis_title="Transactions / Person")
        st.plotly_chart(style_plotly_chart(fig_tx, height=340), use_container_width=True)

    with col_pop:
        fig_pop = px.area(
            df.dropna(subset=["population"]),
            x="year",
            y="population",
            title="<b>Population Trend</b>",
            color_discrete_sequence=[COLORS["accent"]],
        )
        fig_pop.update_layout(xaxis_title=None, yaxis_title="Population")
        st.plotly_chart(style_plotly_chart(fig_pop, height=340), use_container_width=True)

    with st.expander("📄 Full Yearly History (Interactive Table)"):
        gb = GridOptionsBuilder.from_dataframe(df)
        gb.configure_default_column(sortable=True, filter=True, resizable=True)
        gb.configure_column("total_revenue", type=["numericColumn"], valueFormatter="'€' + value.toLocaleString(undefined, {maximumFractionDigits: 0})")
        gb.configure_column("revenue_per_capita", type=["numericColumn"], valueFormatter="'€' + value.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})")
        gb.configure_pagination(paginationAutoPageSize=False, paginationPageSize=10)
        AgGrid(df, gridOptions=gb.build(), height=320, theme="streamlit")
