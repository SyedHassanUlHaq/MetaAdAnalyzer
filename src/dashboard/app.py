"""Meta Ads Specialist Dashboard — run with: streamlit run src/dashboard/app.py"""

from __future__ import annotations

import asyncio
import sys
import os

# Ensure project root is on the path when run directly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_sources import meta_ads

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Meta Ads Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
    .metric-card {
        background: #f0f2f6;
        border-radius: 8px;
        padding: 16px;
        text-align: center;
    }
    .stMetric label { font-size: 0.75rem !important; color: #666 !important; }
    [data-testid="stSidebarContent"] { background: #1a1a2e; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("⚙️ Controls")
    st.markdown("---")

    DATE_LABELS = {
        "last_7d": "Last 7 Days",
        "last_30d": "Last 30 Days",
        "last_90d": "Last 90 Days",
        "this_month": "This Month",
        "last_month": "Last Month",
    }
    date_range = st.selectbox(
        "Date Range",
        options=list(DATE_LABELS.keys()),
        index=1,
        format_func=lambda x: DATE_LABELS[x],
    )

    level = st.selectbox("Primary Level", ["campaign", "adset", "ad"], index=0)

    st.markdown("---")
    if st.button("🔄 Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.caption("Data from Meta Marketing API")


# ── Data helpers ──────────────────────────────────────────────────────────────

def run(coro):
    return asyncio.run(coro)


@st.cache_data(ttl=300, show_spinner=False)
def load_insights(dr, lvl):
    return run(meta_ads.get_insights(date_range=dr, level=lvl))

@st.cache_data(ttl=300, show_spinner=False)
def load_daily(dr):
    return run(meta_ads.get_daily_trends(date_range=dr))

@st.cache_data(ttl=300, show_spinner=False)
def load_demographics(dr):
    return run(meta_ads.get_demographic_breakdown(date_range=dr))

@st.cache_data(ttl=300, show_spinner=False)
def load_placements(dr):
    return run(meta_ads.get_placement_breakdown(date_range=dr))

@st.cache_data(ttl=300, show_spinner=False)
def load_devices(dr):
    return run(meta_ads.get_device_breakdown(date_range=dr))


# ── Load primary data ─────────────────────────────────────────────────────────

with st.spinner("Fetching Meta Ads data..."):
    try:
        data = load_insights(date_range, level)
        daily_raw = load_daily(date_range)
    except Exception as e:
        st.error(f"**Failed to load data:** {e}")
        st.info("Check that META_ACCESS_TOKEN and META_AD_ACCOUNT_ID are set in your .env file.")
        st.stop()

summary = data["summary"]
df = pd.DataFrame(data["rows"]) if data["rows"] else pd.DataFrame()
daily_df = pd.DataFrame(daily_raw["rows"]) if daily_raw["rows"] else pd.DataFrame()

# ── Header ────────────────────────────────────────────────────────────────────

st.title("📊 Meta Ads Dashboard")
st.caption(
    f"Account: `{data['account_id']}` · {DATE_LABELS[date_range]} · "
    f"Level: {level.title()}"
)
st.markdown("---")

# ── KPI Cards ─────────────────────────────────────────────────────────────────

cols = st.columns(8)
kpis = [
    ("Spend", f"Rs. {summary['total_spend_usd']:,.0f}"),
    ("ROAS", f"{summary['overall_roas']:.2f}×"),
    ("Revenue", f"Rs. {summary['total_purchase_value']:,.0f}"),
    ("Purchases", f"{summary['total_purchases']:,}"),
    ("CPA", f"Rs. {summary['cost_per_purchase']:,.2f}" if summary["cost_per_purchase"] else "—"),
    ("Impressions", f"{summary['total_impressions']:,}"),
    ("CTR", f"{summary['average_ctr']:.2f}%"),
    ("CPM", f"Rs. {summary['average_cpm']:.2f}"),
]
for col, (label, value) in zip(cols, kpis):
    col.metric(label, value)

st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────

tab_trends, tab_campaigns, tab_demo, tab_placement, tab_funnel = st.tabs([
    "📈 Trends",
    f"🏆 {level.title()}s",
    "👥 Demographics",
    "📱 Placements & Devices",
    "🔄 Funnel",
])


# ── TRENDS ────────────────────────────────────────────────────────────────────

with tab_trends:
    if daily_df.empty:
        st.info("No daily data available for this period.")
    else:
        daily_df["date"] = pd.to_datetime(daily_df["date_start"])

        r1c1, r1c2 = st.columns(2)
        with r1c1:
            fig = px.area(
                daily_df, x="date", y="spend",
                title="Daily Spend (Rs. )",
                color_discrete_sequence=["#1877F2"],
            )
            fig.update_layout(xaxis_title="", yaxis_title="Spend (Rs. )", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        with r1c2:
            if "roas" in daily_df.columns:
                fig = px.line(
                    daily_df, x="date", y="roas",
                    title="Daily ROAS",
                    color_discrete_sequence=["#42B72A"],
                )
                fig.update_layout(xaxis_title="", yaxis_title="ROAS", showlegend=False)
                fig.add_hline(y=1, line_dash="dot", line_color="red", annotation_text="Break-even")
                st.plotly_chart(fig, use_container_width=True)

        r2c1, r2c2 = st.columns(2)
        with r2c1:
            fig = px.bar(
                daily_df, x="date", y="impressions",
                title="Daily Impressions",
                color_discrete_sequence=["#F7B731"],
            )
            fig.update_layout(xaxis_title="", yaxis_title="Impressions", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        with r2c2:
            fig = px.line(
                daily_df, x="date", y="ctr",
                title="Daily CTR (%)",
                color_discrete_sequence=["#E74C3C"],
            )
            fig.update_layout(xaxis_title="", yaxis_title="CTR (%)", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        r3c1, r3c2 = st.columns(2)
        with r3c1:
            fig = px.line(
                daily_df, x="date", y="cpm",
                title="Daily CPM (Rs. )",
                color_discrete_sequence=["#8E44AD"],
            )
            fig.update_layout(xaxis_title="", yaxis_title="CPM (Rs. )", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        with r3c2:
            fig = px.line(
                daily_df, x="date", y="purchases",
                title="Daily Purchases",
                color_discrete_sequence=["#E67E22"],
            )
            fig.update_layout(xaxis_title="", yaxis_title="Purchases", showlegend=False)
            st.plotly_chart(fig, use_container_width=True)


# ── CAMPAIGN / ADSET / AD TABLE ───────────────────────────────────────────────

with tab_campaigns:
    if df.empty:
        st.info(f"No {level} data for this period.")
    else:
        name_col = f"{level}_name"
        df_sorted = df.sort_values("spend", ascending=False)

        # Top charts
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(
                df_sorted.head(15),
                x=name_col, y="spend",
                title=f"Spend by {level.title()} (Rs. )",
                color="spend",
                color_continuous_scale="Blues",
            )
            fig.update_layout(xaxis_tickangle=-35, coloraxis_showscale=False, xaxis_title="")
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            roas_sorted = df_sorted[df_sorted["roas"] > 0].sort_values("roas", ascending=False)
            if not roas_sorted.empty:
                fig = px.bar(
                    roas_sorted.head(15),
                    x=name_col, y="roas",
                    title=f"ROAS by {level.title()}",
                    color="roas",
                    color_continuous_scale="Greens",
                )
                fig.update_layout(xaxis_tickangle=-35, coloraxis_showscale=False, xaxis_title="")
                fig.add_hline(y=1, line_dash="dot", line_color="red")
                st.plotly_chart(fig, use_container_width=True)

        c3, c4 = st.columns(2)
        with c3:
            fig = px.bar(
                df_sorted.head(15),
                x=name_col, y="ctr",
                title=f"CTR (%) by {level.title()}",
                color="ctr",
                color_continuous_scale="Oranges",
            )
            fig.update_layout(xaxis_tickangle=-35, coloraxis_showscale=False, xaxis_title="")
            st.plotly_chart(fig, use_container_width=True)

        with c4:
            if "cpa" not in df_sorted.columns:
                df_sorted = df_sorted.copy()
                df_sorted["cpa"] = df_sorted["cost_per_purchase"]
            cpa_df = df_sorted[df_sorted["cpa"].notna() & (df_sorted["cpa"] > 0)]
            if not cpa_df.empty:
                fig = px.bar(
                    cpa_df.sort_values("cpa").head(15),
                    x=name_col, y="cpa",
                    title=f"CPA (Rs. ) by {level.title()} (lower = better)",
                    color="cpa",
                    color_continuous_scale="Reds_r",
                )
                fig.update_layout(xaxis_tickangle=-35, coloraxis_showscale=False, xaxis_title="")
                st.plotly_chart(fig, use_container_width=True)

        # Scatter: CTR vs ROAS
        scatter_df = df_sorted[df_sorted["roas"] > 0].copy()
        if not scatter_df.empty and "ctr" in scatter_df.columns:
            fig = px.scatter(
                scatter_df,
                x="ctr", y="roas",
                size="spend",
                color=name_col,
                hover_name=name_col,
                hover_data={"spend": ":,.0f", "purchases": True, "ctr": ":.2f", "roas": ":.2f"},
                title=f"CTR vs ROAS  (bubble = spend)",
                labels={"ctr": "CTR (%)", "roas": "ROAS"},
            )
            fig.add_hline(y=1, line_dash="dot", line_color="red", annotation_text="ROAS=1")
            st.plotly_chart(fig, use_container_width=True)

        # Frequency vs CTR (ad fatigue signal)
        if "frequency" in df_sorted.columns:
            freq_df = df_sorted[df_sorted["frequency"] > 0]
            if not freq_df.empty:
                fig = px.scatter(
                    freq_df,
                    x="frequency", y="ctr",
                    size="spend",
                    color=name_col,
                    hover_name=name_col,
                    title="Frequency vs CTR — ad fatigue signal (high freq + low CTR = creative fatigue)",
                    labels={"frequency": "Avg Frequency", "ctr": "CTR (%)"},
                )
                st.plotly_chart(fig, use_container_width=True)

        # Detail table
        st.subheader(f"{level.title()} Details")
        table_cols = [c for c in [
            name_col,
            "campaign_name" if level in ("adset", "ad") else None,
            "adset_name" if level == "ad" else None,
            "spend", "impressions", "reach", "frequency",
            "clicks", "ctr", "cpm", "cpc",
            "purchases", "cost_per_purchase", "roas", "purchase_value",
            "add_to_cart", "landing_page_views", "video_views",
        ] if c and c in df_sorted.columns]

        rename_map = {
            name_col: level.title(),
            "campaign_name": "Campaign",
            "adset_name": "Ad Set",
            "spend": "Spend (Rs. )",
            "impressions": "Impressions",
            "reach": "Reach",
            "frequency": "Frequency",
            "clicks": "Clicks",
            "ctr": "CTR (%)",
            "cpm": "CPM (Rs. )",
            "cpc": "CPC (Rs. )",
            "purchases": "Purchases",
            "cost_per_purchase": "CPA (Rs. )",
            "roas": "ROAS",
            "purchase_value": "Revenue (Rs. )",
            "add_to_cart": "Add to Cart",
            "landing_page_views": "LP Views",
            "video_views": "Video Views",
        }
        st.dataframe(
            df_sorted[table_cols].rename(columns=rename_map),
            use_container_width=True,
            hide_index=True,
        )


# ── DEMOGRAPHICS ──────────────────────────────────────────────────────────────

with tab_demo:
    with st.spinner("Loading demographic data..."):
        try:
            demo_raw = load_demographics(date_range)
            demo_df = pd.DataFrame(demo_raw["rows"])
        except Exception as e:
            st.error(f"Could not load demographic data: {e}")
            demo_df = pd.DataFrame()

    if demo_df.empty:
        st.info("No demographic data available.")
    else:
        metric = st.selectbox(
            "Metric",
            ["spend", "impressions", "clicks", "ctr", "roas", "purchases", "purchase_value"],
            key="demo_metric",
        )

        c1, c2 = st.columns(2)
        with c1:
            if "age" in demo_df.columns:
                age_df = (
                    demo_df.groupby("age", as_index=False)[metric]
                    .sum()
                    .sort_values("age")
                )
                fig = px.bar(
                    age_df, x="age", y=metric,
                    title=f"{metric.upper()} by Age Group",
                    color=metric,
                    color_continuous_scale="Blues",
                )
                fig.update_layout(coloraxis_showscale=False, xaxis_title="Age Group")
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            if "gender" in demo_df.columns:
                gender_df = demo_df.groupby("gender", as_index=False)[metric].sum()
                fig = px.pie(
                    gender_df,
                    names="gender",
                    values=metric,
                    title=f"{metric.upper()} by Gender",
                    color_discrete_sequence=["#1877F2", "#42B72A", "#E74C3C"],
                    hole=0.4,
                )
                st.plotly_chart(fig, use_container_width=True)

        if "age" in demo_df.columns and "gender" in demo_df.columns:
            pivot = demo_df.pivot_table(index="age", columns="gender", values=metric, aggfunc="sum")
            fig = px.imshow(
                pivot,
                title=f"Age × Gender Heatmap — {metric.upper()}",
                color_continuous_scale="Blues",
                aspect="auto",
                text_auto=".2f" if metric in ("ctr", "roas", "cpc") else True,
            )
            st.plotly_chart(fig, use_container_width=True)

            st.subheader("Demographic Data Table")
            st.dataframe(demo_df, use_container_width=True, hide_index=True)


# ── PLACEMENTS & DEVICES ──────────────────────────────────────────────────────

with tab_placement:
    with st.spinner("Loading placement and device data..."):
        try:
            place_raw = load_placements(date_range)
            place_df = pd.DataFrame(place_raw["rows"])
        except Exception as e:
            st.error(f"Could not load placement data: {e}")
            place_df = pd.DataFrame()

        try:
            device_raw = load_devices(date_range)
            device_df = pd.DataFrame(device_raw["rows"])
        except Exception as e:
            st.error(f"Could not load device data: {e}")
            device_df = pd.DataFrame()

    metric = st.selectbox(
        "Metric",
        ["spend", "impressions", "clicks", "ctr", "roas", "purchases"],
        key="place_metric",
    )

    st.subheader("By Platform")
    if not place_df.empty and "publisher_platform" in place_df.columns:
        c1, c2 = st.columns(2)
        with c1:
            plat_df = place_df.groupby("publisher_platform", as_index=False)[metric].sum()
            fig = px.pie(
                plat_df,
                names="publisher_platform",
                values=metric,
                title=f"{metric.upper()} by Platform",
                color_discrete_sequence=px.colors.qualitative.Set2,
                hole=0.4,
            )
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            if "platform_position" in place_df.columns:
                pos_df = (
                    place_df.groupby("platform_position", as_index=False)[metric]
                    .sum()
                    .sort_values(metric, ascending=False)
                    .head(12)
                )
                fig = px.bar(
                    pos_df,
                    x="platform_position", y=metric,
                    title=f"{metric.upper()} by Placement Position",
                    color=metric,
                    color_continuous_scale="Purples",
                )
                fig.update_layout(xaxis_tickangle=-30, coloraxis_showscale=False, xaxis_title="")
                st.plotly_chart(fig, use_container_width=True)

        # Platform × Position heatmap
        if "platform_position" in place_df.columns:
            pivot = place_df.pivot_table(
                index="publisher_platform",
                columns="platform_position",
                values=metric,
                aggfunc="sum",
            ).fillna(0)
            fig = px.imshow(
                pivot,
                title=f"Platform × Position Heatmap — {metric.upper()}",
                color_continuous_scale="Blues",
                aspect="auto",
            )
            st.plotly_chart(fig, use_container_width=True)

        st.subheader("Placement Details")
        st.dataframe(place_df.sort_values(metric, ascending=False), use_container_width=True, hide_index=True)
    else:
        st.info("No placement data available.")

    st.markdown("---")
    st.subheader("By Device")
    if not device_df.empty and "impression_device" in device_df.columns:
        c1, c2 = st.columns(2)
        with c1:
            fig = px.pie(
                device_df,
                names="impression_device",
                values=metric,
                title=f"{metric.upper()} by Device",
                color_discrete_sequence=px.colors.qualitative.Pastel,
                hole=0.4,
            )
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            fig = px.bar(
                device_df.sort_values(metric, ascending=False),
                x="impression_device", y=metric,
                title=f"{metric.upper()} by Device",
                color=metric,
                color_continuous_scale="Oranges",
            )
            fig.update_layout(coloraxis_showscale=False, xaxis_title="Device")
            st.plotly_chart(fig, use_container_width=True)

        st.dataframe(device_df, use_container_width=True, hide_index=True)
    else:
        st.info("No device data available.")


# ── CONVERSION FUNNEL ─────────────────────────────────────────────────────────

with tab_funnel:
    if df.empty:
        st.info("No data to build a funnel.")
    else:
        st.subheader("Conversion Funnel")

        # Roll up all rows
        total_impressions = int(df["impressions"].sum())
        total_reach = int(df["reach"].sum())
        total_clicks = int(df["clicks"].sum())
        total_lp_views = int(df.get("landing_page_views", pd.Series([0])).sum())
        total_atc = int(df.get("add_to_cart", pd.Series([0])).sum())
        total_checkout = int(df.get("initiated_checkout", pd.Series([0])).sum())
        total_purchases = int(df.get("purchases", pd.Series([0])).sum())

        stages = []
        values = []
        for label, val in [
            ("Impressions", total_impressions),
            ("Reach (Unique)", total_reach),
            ("Clicks", total_clicks),
            ("Landing Page Views", total_lp_views),
            ("Add to Cart", total_atc),
            ("Initiate Checkout", total_checkout),
            ("Purchases", total_purchases),
        ]:
            if val > 0:
                stages.append(label)
                values.append(val)

        if stages:
            fig = go.Figure(go.Funnel(
                y=stages,
                x=values,
                textposition="inside",
                textinfo="value+percent initial",
                marker=dict(color=["#1877F2", "#2E86AB", "#42B72A", "#F7B731", "#E67E22", "#E74C3C", "#8E44AD"]),
            ))
            fig.update_layout(title="Full Conversion Funnel", height=500)
            st.plotly_chart(fig, use_container_width=True)

        # Step-by-step conversion rates
        st.subheader("Conversion Rates Between Stages")
        rate_cols = st.columns(4)
        if total_impressions:
            rate_cols[0].metric("Impression → Click", f"{total_clicks/total_impressions*100:.2f}%")
        if total_clicks and total_lp_views:
            rate_cols[1].metric("Click → LP View", f"{total_lp_views/total_clicks*100:.1f}%")
        if total_lp_views and total_atc:
            rate_cols[2].metric("LP View → Add to Cart", f"{total_atc/total_lp_views*100:.1f}%")
        if total_atc and total_purchases:
            rate_cols[3].metric("Add to Cart → Purchase", f"{total_purchases/total_atc*100:.1f}%")

        # Video performance (if any)
        if "thruplays" in df.columns and df["thruplays"].sum() > 0:
            st.markdown("---")
            st.subheader("Video Performance")
            video_cols = st.columns(4)
            video_cols[0].metric("Video Views", f"{int(df['video_views'].sum()):,}")
            video_cols[1].metric("Thruplays (100%)", f"{int(df['thruplays'].sum()):,}")
            if df["video_views"].sum() > 0:
                video_cols[2].metric(
                    "Thruplay Rate",
                    f"{df['thruplays'].sum()/df['video_views'].sum()*100:.1f}%"
                )
