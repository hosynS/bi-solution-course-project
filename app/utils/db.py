from pathlib import Path
import duckdb
import pandas as pd
import streamlit as st


@st.cache_resource
def get_connection():
    """Return a cached read-only DuckDB connection to the project warehouse."""
    project_root = Path(__file__).resolve().parents[2]
    return duckdb.connect(
        str(project_root / "warehouse" / "warehouse.duckdb"), read_only=True
    )


def _in_clause(items: tuple[str, ...]) -> tuple[str, list]:
    """Build a parameterized SQL IN-clause and parameter list."""
    placeholders = ", ".join(["?"] * len(items))
    return f"({placeholders})", list(items)


@st.cache_data(ttl=600)
def get_available_years() -> list[int]:
    con = get_connection()
    return (
        con.execute(
            """
            SELECT DISTINCT year
            FROM gold_sales_by_municipality
            WHERE population IS NOT NULL
            ORDER BY year DESC
            """
        )
        .df()["year"]
        .tolist()
    )


@st.cache_data(ttl=600)
def get_municipalities() -> list[str]:
    con = get_connection()
    return (
        con.execute(
            "SELECT DISTINCT municipality FROM gold_sales_by_municipality ORDER BY municipality"
        )
        .df()["municipality"]
        .tolist()
    )


@st.cache_data(ttl=600)
def get_municipality_metrics(year: int, municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame()
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        SELECT
            municipality,
            population,
            total_revenue,
            revenue_per_capita,
            total_transactions,
            transactions_per_capita,
            total_quantity
        FROM gold_sales_by_municipality
        WHERE year = ? AND municipality IN {clause}
        ORDER BY total_revenue DESC
        """,
        [year, *params],
    ).df()


@st.cache_data(ttl=600)
def get_kpi_totals(year: int, municipalities: tuple[str, ...]) -> dict:
    if not municipalities:
        return {
            "revenue": 0.0,
            "transactions": 0,
            "population": 0,
            "top_municipality": "N/A",
            "top_rpc": 0.0,
        }
    con = get_connection()
    clause, params = _in_clause(municipalities)
    row = con.execute(
        f"""
        SELECT
            COALESCE(SUM(total_revenue), 0) AS revenue,
            COALESCE(SUM(total_transactions), 0) AS transactions,
            COALESCE(SUM(population), 0) AS population
        FROM gold_sales_by_municipality
        WHERE year = ? AND municipality IN {clause}
        """,
        [year, *params],
    ).fetchone()

    top_row = con.execute(
        f"""
        SELECT municipality, revenue_per_capita
        FROM gold_sales_by_municipality
        WHERE year = ? AND municipality IN {clause} AND revenue_per_capita IS NOT NULL
        ORDER BY revenue_per_capita DESC
        LIMIT 1
        """,
        [year, *params],
    ).fetchone()

    return {
        "revenue": float(row[0] or 0),
        "transactions": int(row[1] or 0),
        "population": int(row[2] or 0),
        "top_municipality": top_row[0] if top_row else "N/A",
        "top_rpc": float(top_row[1]) if top_row else 0.0,
    }


@st.cache_data(ttl=600)
def get_revenue_trend(municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame(columns=["year", "revenue"])
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        SELECT year, SUM(total_revenue) AS revenue
        FROM gold_sales_by_municipality
        WHERE municipality IN {clause} AND population IS NOT NULL
        GROUP BY year
        ORDER BY year
        """,
        params,
    ).df()


@st.cache_data(ttl=600)
def get_category_breakdown(year: int, municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame()
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        SELECT
            category,
            SUM(total_revenue) AS total_revenue,
            SUM(total_quantity) AS total_quantity,
            SUM(total_transactions) AS total_transactions,
            ROUND(SUM(total_revenue) / NULLIF(SUM(total_transactions), 0), 2) AS avg_transaction_value
        FROM gold_monthly_sales
        WHERE year = ? AND municipality IN {clause}
        GROUP BY category
        ORDER BY total_revenue DESC
        """,
        [year, *params],
    ).df()


@st.cache_data(ttl=600)
def get_monthly_sales(year: int, municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame()
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        SELECT
            month,
            SUM(total_revenue) AS total_revenue,
            SUM(total_transactions) AS total_transactions
        FROM gold_monthly_sales
        WHERE year = ? AND municipality IN {clause}
        GROUP BY month
        ORDER BY month
        """,
        [year, *params],
    ).df()


@st.cache_data(ttl=600)
def get_category_month_matrix(year: int, municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame()
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        SELECT
            month,
            category,
            SUM(total_revenue) AS total_revenue
        FROM gold_monthly_sales
        WHERE year = ? AND municipality IN {clause}
        GROUP BY month, category
        ORDER BY month, category
        """,
        [year, *params],
    ).df()


@st.cache_data(ttl=600)
def get_tourism_impact(year: int, municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame()
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        WITH sales AS (
            SELECT month, SUM(total_revenue) AS total_revenue
            FROM gold_monthly_sales
            WHERE year = ? AND municipality IN {clause}
            GROUP BY month
        ),
        tourism AS (
            SELECT
                month,
                SUM(visitor_count) AS total_visitors,
                SUM(revenue) AS total_tourism_revenue
            FROM silver_tourism
            WHERE year = ? AND municipality_name IN {clause}
            GROUP BY month
        )
        SELECT
            s.month,
            s.total_revenue,
            COALESCE(t.total_visitors, 0) AS total_visitors,
            COALESCE(t.total_tourism_revenue, 0) AS total_tourism_revenue
        FROM sales s
        LEFT JOIN tourism t ON s.month = t.month
        ORDER BY s.month
        """,
        [year, *params, year, *params],
    ).df()


@st.cache_data(ttl=600)
def get_tourism_flows(year: int, municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame()
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        SELECT
            origin_country,
            accommodation_type,
            municipality_name,
            SUM(visitor_count) AS visitors
        FROM silver_tourism
        WHERE year = ? AND municipality_name IN {clause}
        GROUP BY origin_country, accommodation_type, municipality_name
        HAVING SUM(visitor_count) > 0
        """,
        [year, *params],
    ).df()


@st.cache_data(ttl=600)
def get_municipality_history(municipality: str) -> pd.DataFrame:
    con = get_connection()
    return con.execute(
        """
        SELECT *
        FROM gold_sales_by_municipality
        WHERE municipality = ?
        ORDER BY year
        """,
        [municipality],
    ).df()


@st.cache_data(ttl=600)
def get_full_municipality_export(municipalities: tuple[str, ...]) -> pd.DataFrame:
    if not municipalities:
        return pd.DataFrame()
    con = get_connection()
    clause, params = _in_clause(municipalities)
    return con.execute(
        f"""
        SELECT *
        FROM gold_sales_by_municipality
        WHERE municipality IN {clause}
        ORDER BY year DESC, total_revenue DESC
        """,
        params,
    ).df()
