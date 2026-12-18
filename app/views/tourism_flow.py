from datetime import datetime
import plotly.graph_objects as go
import streamlit as st

from utils.db import get_tourism_flows, get_tourism_impact
from utils.theme import COLORS, style_plotly_chart


def render(selected_year: int, municipalities: tuple[str, ...]):
    st.subheader(f"🏖️ Tourism Impact & Visitor Flows ({selected_year})")

    tourism_df = get_tourism_impact(selected_year, municipalities)
    if not tourism_df.empty:
        tourism_df["month_name"] = tourism_df["month"].apply(
            lambda m: datetime(2000, int(m), 1).strftime("%b")
        )
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=tourism_df["month_name"],
                y=tourism_df["total_visitors"],
                name="Tourists",
                yaxis="y",
                marker_color=COLORS["secondary"],
                opacity=0.65,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=tourism_df["month_name"],
                y=tourism_df["total_revenue"],
                name="Grocery Revenue (€)",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color=COLORS["primary"], width=3),
            )
        )
        fig.update_layout(
            title="<b>Monthly Tourist Arrivals vs. Grocery Revenue</b>",
            yaxis=dict(title="Tourist Visitors", side="left", showgrid=False),
            yaxis2=dict(title="Grocery Revenue (€)", side="right", overlaying="y"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            hovermode="x unified",
        )
        st.plotly_chart(style_plotly_chart(fig, height=400), use_container_width=True)
    else:
        st.info("No tourism impact data available for the current filter.")

    st.markdown("---")
    st.subheader("🔀 Visitor Flow: Origin Country → Accommodation → Municipality")

    flows_df = get_tourism_flows(selected_year, municipalities)
    if not flows_df.empty:
        origins = sorted(flows_df["origin_country"].unique().tolist())
        accoms = sorted(flows_df["accommodation_type"].unique().tolist())
        muns = sorted(flows_df["municipality_name"].unique().tolist())

        # Prefix labels internally to avoid collisions if names overlap across tiers
        nodes = (
            [f"Origin: {o}" for o in origins]
            + [f"Stay: {a}" for a in accoms]
            + [f"Region: {m}" for m in muns]
        )
        display_labels = origins + accoms + muns
        idx_map = {name: i for i, name in enumerate(nodes)}

        # Aggregate Origin -> Accommodation and Accommodation -> Municipality
        tier1 = flows_df.groupby(["origin_country", "accommodation_type"], as_index=False)[
            "visitors"
        ].sum()
        tier2 = flows_df.groupby(["accommodation_type", "municipality_name"], as_index=False)[
            "visitors"
        ].sum()

        sources = [idx_map[f"Origin: {r['origin_country']}"] for _, r in tier1.iterrows()] + [
            idx_map[f"Stay: {r['accommodation_type']}"] for _, r in tier2.iterrows()
        ]
        targets = [idx_map[f"Stay: {r['accommodation_type']}"] for _, r in tier1.iterrows()] + [
            idx_map[f"Region: {r['municipality_name']}"] for _, r in tier2.iterrows()
        ]
        values = tier1["visitors"].tolist() + tier2["visitors"].tolist()

        node_colors = (
            [COLORS["secondary"]] * len(origins)
            + [COLORS["accent"]] * len(accoms)
            + [COLORS["primary"]] * len(muns)
        )

        fig_sankey = go.Figure(
            data=[
                go.Sankey(
                    node=dict(
                        pad=15,
                        thickness=18,
                        line=dict(color="#ffffff", width=0.5),
                        label=display_labels,
                        color=node_colors,
                    ),
                    link=dict(
                        source=sources,
                        target=targets,
                        value=values,
                        color="rgba(0, 150, 136, 0.22)",
                    ),
                )
            ]
        )
        fig_sankey.update_layout(
            title=f"<b>Tourist Distribution Flow ({selected_year})</b>",
            font=dict(size=12, color="#424242"),
        )
        st.plotly_chart(style_plotly_chart(fig_sankey, height=520), use_container_width=True)
    else:
        st.info("No tourism flow records found for the current filter.")
