from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import duckdb  # type: ignore[import-not-found]
import pandas as pd
import plotly.express as px  # type: ignore[import-not-found]
import streamlit as st  # type: ignore[import-not-found]


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "data" / "processed" / "crypto.duckdb"


st.set_page_config(
    page_title="Crypto Pipeline Dashboard",
    page_icon="🪙",
    layout="wide",
)


@st.cache_data(ttl=300)
def load_data() -> pd.DataFrame:
    if not DB_PATH.exists():
        return pd.DataFrame()

    con = duckdb.connect(str(DB_PATH), read_only=True)
    df = con.execute(
        """
        SELECT source, coin_id, symbol, timestamp, price_usd, target_up_1h
        FROM crypto_prices
        ORDER BY timestamp DESC
        """
    ).df()
    con.close()
    return df


@st.cache_data(ttl=300)
def load_stats() -> dict:
    if not DB_PATH.exists():
        return {}

    con = duckdb.connect(str(DB_PATH), read_only=True)
    stats = {
        "total_records": con.execute("SELECT COUNT(*) FROM crypto_prices").fetchone()[0],
        "unique_sources": con.execute("SELECT COUNT(DISTINCT source) FROM crypto_prices").fetchone()[0],
        "unique_coins": con.execute("SELECT COUNT(DISTINCT coin_id) FROM crypto_prices").fetchone()[0],
        "latest_update": con.execute("SELECT MAX(timestamp) FROM crypto_prices").fetchone()[0],
    }
    con.close()
    return stats


def main() -> None:
    st.title("🪙 Crypto Data Pipeline Dashboard")
    st.caption("Multi-sources crypto dataset for ML (direction t+1h)")

    df = load_data()
    stats = load_stats()

    if df.empty:
        st.warning("No data available. Run the pipeline first.")
        st.stop()

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Records", f"{stats.get('total_records', 0):,}")
    with col2:
        st.metric("Sources", stats.get("unique_sources", 0))
    with col3:
        st.metric("Coins", stats.get("unique_coins", 0))
    with col4:
        latest = stats.get("latest_update")
        latest_ts = pd.to_datetime(latest) if latest else None
        st.metric("Latest Update", latest_ts.strftime("%Y-%m-%d %H:%M") if latest_ts else "N/A")

    st.divider()

    with st.sidebar:
        st.header("Filters")
        sources = sorted(df["source"].unique().tolist())
        coins = sorted(df["coin_id"].unique().tolist())

        selected_sources = st.multiselect("Sources", sources, default=sources)
        selected_coins = st.multiselect("Coins", coins, default=coins)

        time_range = st.selectbox(
            "Time Range",
            ["Last 24h", "Last 7d", "Last 30d", "All"],
            index=1,
        )

    df_filtered = pd.DataFrame(
        df[df["source"].isin(selected_sources) & df["coin_id"].isin(selected_coins)]
    )

    if time_range != "All":
        now = df_filtered["timestamp"].max()
        if time_range == "Last 24h":
            cutoff = now - timedelta(hours=24)
        elif time_range == "Last 7d":
            cutoff = now - timedelta(days=7)
        else:
            cutoff = now - timedelta(days=30)
        df_filtered = df_filtered[df_filtered["timestamp"] >= cutoff]

    st.subheader("Price Trends (hourly)")
    fig = px.line(
        df_filtered,
        x="timestamp",
        y="price_usd",
        color="source",
        line_group="coin_id",
        hover_data=["coin_id", "symbol"],
        labels={"price_usd": "Price (USD)", "timestamp": "Time"},
    )
    fig.update_layout(height=450)
    st.plotly_chart(fig, use_container_width=True)
    col_a, col_b = st.columns([2, 1])
    with col_a:
        st.subheader("Latest Snapshot")
        latest_ts = df_filtered["timestamp"].max()
        latest_df = pd.DataFrame(df_filtered[df_filtered["timestamp"] == latest_ts])
        row_count = len(latest_df)
        table_height = min(320, 35 * (row_count + 1))
        st.dataframe(
            latest_df.sort_values("price_usd", ascending=False),
            use_container_width=True,
            hide_index=True,
            height=table_height,
        )

    with col_b:
        st.subheader("Target Up 1h")
        if "target_up_1h" in df_filtered.columns:
            label_df = pd.DataFrame(df_filtered.loc[pd.notna(df_filtered["target_up_1h"])].copy())
            label_df = label_df.groupby("target_up_1h", as_index=False).size()
            fig2 = px.bar(
                label_df,
                x="target_up_1h",
                y="size",
                text_auto=True,
                labels={"target_up_1h": "Up in 1h", "size": "Rows"},
            )
            fig2.update_layout(height=320)
            st.plotly_chart(fig2, use_container_width=True)

    spread_col, dq_col = st.columns([2, 1])
    with spread_col:
        st.subheader("Source Spread (Latest)")
        latest_ts = df_filtered["timestamp"].max()
        spread_df = pd.DataFrame(df_filtered[df_filtered["timestamp"] == latest_ts])
        if not spread_df.empty:
            spread_df = spread_df.groupby(["coin_id", "source"], as_index=False)["price_usd"].mean()
            fig3 = px.bar(
                spread_df,
                x="coin_id",
                y="price_usd",
                color="source",
                barmode="group",
                labels={"price_usd": "Price (USD)", "coin_id": "Coin"},
            )
            fig3.update_layout(height=320)
            st.plotly_chart(fig3, use_container_width=True)

    with dq_col:
        st.subheader("Data Quality")
        total_rows = len(df_filtered)
        missing_target = (
            pd.isna(df_filtered["target_up_1h"]).sum()
            if "target_up_1h" in df_filtered.columns
            else 0
        )
        duplicates = pd.DataFrame(df_filtered).duplicated(
            subset=["source", "coin_id", "symbol", "timestamp"]
        ).sum()

        st.metric("Rows", f"{total_rows:,}")
        st.metric("Missing target_up_1h", f"{missing_target:,}")
        st.metric("Duplicate rows", f"{duplicates:,}")

    st.divider()
    st.caption(f"Last refreshed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    main()
