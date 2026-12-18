import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder, GridUpdateMode

from utils.db import get_full_municipality_export, get_municipality_metrics
from utils.theme import COLORS


def render(selected_year: int, municipalities: tuple[str, ...]):
    st.subheader(f"📋 Regional Data Explorer ({selected_year})")
    st.caption(
        "Sort, filter, paginate, and click any row to spotlight a municipality across the dashboard."
    )

    df_table = get_municipality_metrics(selected_year, municipalities)
    if df_table.empty:
        st.warning("No records match the current sidebar filters.")
        return

    display_df = df_table[
        [
            "municipality",
            "population",
            "total_revenue",
            "revenue_per_capita",
            "total_transactions",
            "transactions_per_capita",
        ]
    ].copy()
    display_df.columns = [
        "Municipality",
        "Population",
        "Total Revenue (€)",
        "Rev / Capita (€)",
        "Transactions",
        "Tx / Capita",
    ]

    gb = GridOptionsBuilder.from_dataframe(display_df)
    gb.configure_default_column(
        sortable=True, filter=True, resizable=True, floatingFilter=True
    )
    gb.configure_selection(selection_mode="single", use_checkbox=False)
    gb.configure_pagination(paginationAutoPageSize=False, paginationPageSize=12)
    gb.configure_column(
        "Total Revenue (€)",
        type=["numericColumn"],
        valueFormatter="value != null ? '€' + Math.round(value).toLocaleString() : ''",
    )
    gb.configure_column(
        "Rev / Capita (€)",
        type=["numericColumn"],
        valueFormatter="value != null ? '€' + Number(value).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2}) : ''",
    )
    gb.configure_column(
        "Population",
        type=["numericColumn"],
        valueFormatter="value != null ? Math.round(value).toLocaleString() : ''",
    )
    gb.configure_column(
        "Transactions",
        type=["numericColumn"],
        valueFormatter="value != null ? Math.round(value).toLocaleString() : ''",
    )

    grid_resp = AgGrid(
        display_df,
        gridOptions=gb.build(),
        update_mode=GridUpdateMode.SELECTION_CHANGED,
        height=440,
        theme="streamlit",
        fit_columns_on_grid_load=True,
    )

    selected_rows = grid_resp.get("selected_rows")
    if selected_rows is not None and len(selected_rows) > 0:
        if hasattr(selected_rows, "iloc"):
            chosen_mun = selected_rows.iloc[0]["Municipality"]
            chosen_rev = selected_rows.iloc[0]["Total Revenue (€)"]
            chosen_rpc = selected_rows.iloc[0]["Rev / Capita (€)"]
        else:
            chosen_mun = selected_rows[0]["Municipality"]
            chosen_rev = selected_rows[0]["Total Revenue (€)"]
            chosen_rpc = selected_rows[0]["Rev / Capita (€)"]

        st.session_state["spotlight_municipality"] = chosen_mun
        st.success(
            f"🎯 **{chosen_mun}** selected — Revenue: **€{chosen_rev:,.0f}** | "
            f"Rev/Capita: **€{chosen_rpc:,.2f}**. Open **Municipality Deep Dive** to inspect its multi-year trajectory."
        )

    st.markdown("---")
    c_exp1, c_exp2, _ = st.columns([1, 1, 3])
    with c_exp1:
        st.download_button(
            "📄 Download Filtered Report (CSV)",
            df_table.to_csv(index=False),
            file_name=f"aland_grocery_report_{selected_year}.csv",
            mime="text/csv",
        )
    with c_exp2:
        full_df = get_full_municipality_export(municipalities)
        st.download_button(
            "📊 Download Full History (CSV)",
            full_df.to_csv(index=False),
            file_name="aland_grocery_full_history.csv",
            mime="text/csv",
        )
