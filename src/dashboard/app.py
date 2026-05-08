"""Meta Ads Specialist Dashboard — run with: streamlit run src/dashboard/app.py"""

from __future__ import annotations

import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_sources import meta_ads

# ── Page config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Meta Ads — Performance",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Design system ─────────────────────────────────────────────────────────────

ACCENT   = "#2563EB"   # blue-600
POSITIVE = "#16A34A"   # green-600
NEGATIVE = "#DC2626"   # red-600
NEUTRAL  = "#6366F1"   # indigo-500
MUTED    = "#94A3B8"   # slate-400

CHART_COLORS = ["#2563EB", "#7C3AED", "#059669", "#D97706", "#DC2626",
                "#0891B2", "#9333EA", "#65A30D"]

CHART_BASE = dict(
    font=dict(family="Inter, DM Sans, system-ui, sans-serif", size=12, color="#334155"),
    paper_bgcolor="#FFFFFF",
    plot_bgcolor="#FFFFFF",
    margin=dict(t=48, b=24, l=8, r=8),
    xaxis=dict(showgrid=False, zeroline=False,
               tickfont=dict(size=11, color="#64748B"),
               linecolor="#E2E8F0", ticks=""),
    yaxis=dict(showgrid=True, gridcolor="#F1F5F9", zeroline=False,
               tickfont=dict(size=11, color="#64748B"), linecolor="#E2E8F0"),
    hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#CBD5E1",
                    font=dict(size=12, color="#0F172A")),
)

TITLE_STYLE = dict(font=dict(size=13, color="#0F172A", weight="bold"), x=0, pad=dict(b=8))


def layout(title: str, **kwargs) -> dict:
    return {**CHART_BASE, "title": {**TITLE_STYLE, "text": title}, **kwargs}


st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
    /* ── Global ──────────────────────────────────────────── */
    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, sans-serif !important;
        background: #F8FAFC;
        color: #1E293B;
    }

    /* ── Sidebar ─────────────────────────────────────────── */
    [data-testid="stSidebar"] { background: #0F172A !important; }
    [data-testid="stSidebarContent"] { background: #0F172A; padding-top: 1.5rem; }

    /* All sidebar text light by default */
    [data-testid="stSidebarContent"] p,
    [data-testid="stSidebarContent"] span,
    [data-testid="stSidebarContent"] div { color: #CBD5E1 !important; }

    /* Sidebar form labels (Date Range, Breakdown Level) */
    [data-testid="stSidebarContent"] label,
    [data-testid="stSidebarContent"] .stSelectbox label {
        color: #94A3B8 !important;
        font-size: 0.68rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.08em !important;
        text-transform: uppercase !important;
    }

    /* Sidebar selectbox — dark input with light text */
    [data-testid="stSidebarContent"] .stSelectbox > div > div {
        background: #1E293B !important;
        border: 1px solid #334155 !important;
        border-radius: 6px !important;
        color: #F1F5F9 !important;
    }
    [data-testid="stSidebarContent"] .stSelectbox [data-baseweb="select"] * {
        color: #F1F5F9 !important;
    }

    /* Sidebar button */
    [data-testid="stSidebarContent"] .stButton button {
        background: #2563EB !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
        font-size: 0.8rem !important;
        letter-spacing: 0.02em !important;
        padding: 0.5rem 1rem !important;
    }
    [data-testid="stSidebarContent"] .stButton button:hover {
        background: #1D4ED8 !important;
    }

    /* ── Remove Streamlit chrome ─────────────────────────── */
    #MainMenu, footer, header { visibility: hidden; }

    /* ── Main content area ───────────────────────────────── */
    .main .block-container { padding: 2rem 2.5rem; max-width: 100%; }

    /* ── Page-level text ─────────────────────────────────── */
    h1, h2, h3, h4 { color: #0F172A !important; }
    p, li, span { color: #334155; }

    /* ── KPI metric cards ────────────────────────────────── */
    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1rem 1.25rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    [data-testid="stMetricLabel"] p {
        font-size: 0.68rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.08em !important;
        text-transform: uppercase !important;
        color: #64748B !important;
        margin: 0 !important;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.4rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
        line-height: 1.25 !important;
    }
    [data-testid="stMetricDelta"] { font-size: 0.75rem !important; }

    /* ── Tabs ────────────────────────────────────────────── */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        border-bottom: 2px solid #E2E8F0;
        background: transparent;
        margin-bottom: 0.5rem;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        border: none !important;
        padding: 0.55rem 1.2rem !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
        color: #475569 !important;
        letter-spacing: 0.01em !important;
    }
    .stTabs [data-baseweb="tab"]:hover { color: #1E293B !important; }
    .stTabs [aria-selected="true"] {
        color: #2563EB !important;
        border-bottom: 2px solid #2563EB !important;
        font-weight: 600 !important;
    }

    /* ── Dataframe / table ───────────────────────────────── */
    [data-testid="stDataFrame"] {
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        overflow: hidden;
    }
    /* Table header row */
    [data-testid="stDataFrame"] th {
        background: #F1F5F9 !important;
        color: #334155 !important;
        font-size: 0.75rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.04em !important;
        text-transform: uppercase !important;
        border-bottom: 1px solid #E2E8F0 !important;
    }
    /* Table body cells */
    [data-testid="stDataFrame"] td {
        color: #1E293B !important;
        font-size: 0.82rem !important;
        border-bottom: 1px solid #F1F5F9 !important;
    }

    /* ── Selectbox (main content) ────────────────────────── */
    .stSelectbox label {
        font-size: 0.72rem !important;
        font-weight: 600 !important;
        color: #475569 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.06em !important;
    }
    .stSelectbox > div > div {
        background: #FFFFFF !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 7px !important;
        color: #1E293B !important;
        font-size: 0.83rem !important;
    }

    /* ── Spinner text ────────────────────────────────────── */
    .stSpinner p { color: #64748B !important; font-size: 0.82rem !important; }

    /* ── Info / error / warning boxes ───────────────────── */
    [data-testid="stAlert"] p { color: inherit !important; }

    /* ── Chart cards ─────────────────────────────────────── */
    [data-testid="stPlotlyChart"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 0.25rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }

    /* ── Divider ─────────────────────────────────────────── */
    hr { border-color: #E2E8F0 !important; margin: 1.25rem 0 !important; }
</style>
""", unsafe_allow_html=True)


def chart(fig: go.Figure) -> go.Figure:
    fig.update_layout(**CHART_BASE)
    return fig


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown(
        "<p style='font-size:0.65rem;letter-spacing:0.1em;text-transform:uppercase;"
        "color:#475569;margin-bottom:0.25rem;font-weight:600'>Meta Ads</p>"
        "<p style='font-size:1.15rem;font-weight:700;color:#F1F5F9;margin:0 0 1.5rem'>Performance</p>",
        unsafe_allow_html=True,
    )

    DATE_LABELS = {
        "last_7d": "Last 7 Days",
        "last_30d": "Last 30 Days",
        "last_90d": "Last 90 Days",
        "this_month": "This Month",
        "last_month": "Last Month",
    }
    date_range = st.selectbox("Date Range", options=list(DATE_LABELS.keys()), index=1,
                               format_func=lambda x: DATE_LABELS[x])
    level = st.selectbox("Breakdown Level", ["campaign", "adset", "ad"], index=0,
                          format_func=lambda x: x.replace("adset", "Ad Set").replace("ad", "Ad").replace("campaign", "Campaign"))

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
    if st.button("Refresh Data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown(
        "<p style='margin-top:2rem;font-size:0.65rem;color:#334155;letter-spacing:0.05em'>"
        "META MARKETING API</p>",
        unsafe_allow_html=True,
    )


# ── Data loaders ──────────────────────────────────────────────────────────────

def run(coro):
    return asyncio.run(coro)

@st.cache_data(ttl=300, show_spinner=False)
def load_insights(dr, lvl): return run(meta_ads.get_insights(date_range=dr, level=lvl))

@st.cache_data(ttl=300, show_spinner=False)
def load_daily(dr): return run(meta_ads.get_daily_trends(date_range=dr))

@st.cache_data(ttl=300, show_spinner=False)
def load_demographics(dr): return run(meta_ads.get_demographic_breakdown(date_range=dr))

@st.cache_data(ttl=300, show_spinner=False)
def load_placements(dr): return run(meta_ads.get_placement_breakdown(date_range=dr))

@st.cache_data(ttl=300, show_spinner=False)
def load_devices(dr): return run(meta_ads.get_device_breakdown(date_range=dr))


# ── Load primary data ─────────────────────────────────────────────────────────

with st.spinner("Loading..."):
    try:
        data = load_insights(date_range, level)
        daily_raw = load_daily(date_range)
    except Exception as e:
        st.error(f"Failed to load data: {e}")
        st.info("Check that META_ACCESS_TOKEN and META_AD_ACCOUNT_ID are set in your .env file.")
        st.stop()

summary = data["summary"]
df = pd.DataFrame(data["rows"]) if data["rows"] else pd.DataFrame()
daily_df = pd.DataFrame(daily_raw["rows"]) if daily_raw["rows"] else pd.DataFrame()

# ── Header ────────────────────────────────────────────────────────────────────

st.markdown(
    f"<h1 style='font-size:1.5rem;font-weight:700;color:#0F172A;margin-bottom:0.1rem'>"
    f"Campaign Performance</h1>"
    f"<p style='font-size:0.78rem;color:#94A3B8;margin:0 0 1.25rem'>"
    f"Account {data['account_id']} &nbsp;·&nbsp; {DATE_LABELS[date_range]} &nbsp;·&nbsp; {level.title()} level</p>",
    unsafe_allow_html=True,
)

# ── KPI Cards ─────────────────────────────────────────────────────────────────

cols = st.columns(8)
kpis = [
    ("Spend",       f"Rs. {summary['total_spend_usd']:,.0f}"),
    ("ROAS",        f"{summary['overall_roas']:.2f}x"),
    ("Revenue",     f"Rs. {summary['total_purchase_value']:,.0f}"),
    ("Purchases",   f"{summary['total_purchases']:,}"),
    ("CPA",         f"Rs. {summary['cost_per_purchase']:,.2f}" if summary["cost_per_purchase"] else "—"),
    ("Impressions", f"{summary['total_impressions']:,}"),
    ("CTR",         f"{summary['average_ctr']:.2f}%"),
    ("CPM",         f"Rs. {summary['average_cpm']:.2f}"),
]
for col, (label, value) in zip(cols, kpis):
    col.metric(label, value)

st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────

level_label = {"campaign": "Campaigns", "adset": "Ad Sets", "ad": "Ads"}[level]
tab_trends, tab_campaigns, tab_demo, tab_placement, tab_funnel = st.tabs([
    "Trends",
    level_label,
    "Demographics",
    "Placements & Devices",
    "Conversion Funnel",
])


# ── TRENDS ────────────────────────────────────────────────────────────────────

with tab_trends:
    if daily_df.empty:
        st.info("No daily data available for this period.")
    else:
        daily_df["date"] = pd.to_datetime(daily_df["date_start"])

        r1c1, r1c2 = st.columns(2)
        with r1c1:
            fig = px.area(daily_df, x="date", y="spend",
                          color_discrete_sequence=[ACCENT])
            fig.update_traces(line=dict(width=2), fillcolor="rgba(37,99,235,0.08)")
            fig.update_layout(**layout("Daily Spend (Rs.)", xaxis_title="", yaxis_title="", showlegend=False))
            st.plotly_chart(fig, use_container_width=True)

        with r1c2:
            if "roas" in daily_df.columns:
                fig = px.line(daily_df, x="date", y="roas",
                              color_discrete_sequence=[POSITIVE])
                fig.update_traces(line=dict(width=2))
                fig.add_hline(y=1, line_dash="dot", line_color="#CBD5E1",
                              annotation_text="break-even", annotation_font_color=MUTED, annotation_font_size=10)
                fig.update_layout(**layout("Daily ROAS", xaxis_title="", yaxis_title="", showlegend=False))
                st.plotly_chart(fig, use_container_width=True)

        r2c1, r2c2 = st.columns(2)
        with r2c1:
            fig = px.bar(daily_df, x="date", y="impressions",
                         color_discrete_sequence=["#DBEAFE"])
            fig.update_traces(marker_line_width=0)
            fig.update_layout(**layout("Daily Impressions", xaxis_title="", yaxis_title="", showlegend=False))
            st.plotly_chart(fig, use_container_width=True)

        with r2c2:
            fig = px.line(daily_df, x="date", y="ctr",
                          color_discrete_sequence=[NEUTRAL])
            fig.update_traces(line=dict(width=2))
            fig.update_layout(**layout("Daily CTR (%)", xaxis_title="", yaxis_title="", showlegend=False))
            st.plotly_chart(fig, use_container_width=True)

        r3c1, r3c2 = st.columns(2)
        with r3c1:
            fig = px.line(daily_df, x="date", y="cpm",
                          color_discrete_sequence=["#7C3AED"])
            fig.update_traces(line=dict(width=2))
            fig.update_layout(**layout("Daily CPM (Rs.)", xaxis_title="", yaxis_title="", showlegend=False))
            st.plotly_chart(fig, use_container_width=True)

        with r3c2:
            fig = px.area(daily_df, x="date", y="purchases",
                          color_discrete_sequence=[POSITIVE])
            fig.update_traces(line=dict(width=2), fillcolor="rgba(22,163,74,0.08)")
            fig.update_layout(**layout("Daily Purchases", xaxis_title="", yaxis_title="", showlegend=False))
            st.plotly_chart(fig, use_container_width=True)


# ── CAMPAIGN / ADSET / AD ─────────────────────────────────────────────────────

with tab_campaigns:
    if df.empty:
        st.info(f"No {level} data for this period.")
    else:
        name_col = f"{level}_name"
        df_sorted = df.sort_values("spend", ascending=False).copy()
        df_sorted["cpa"] = df_sorted["cost_per_purchase"]

        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(df_sorted.head(15), x=name_col, y="spend",
                         color_discrete_sequence=[ACCENT])
            fig.update_traces(marker_line_width=0, marker_cornerradius=3)
            fig.update_layout(**layout(f"Spend by {level_label} (Rs.)", xaxis_title="",
                               xaxis_tickangle=-30, showlegend=False))
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            roas_df = df_sorted[df_sorted["roas"] > 0].sort_values("roas", ascending=False)
            if not roas_df.empty:
                fig = px.bar(roas_df.head(15), x=name_col, y="roas",
                             color_discrete_sequence=[POSITIVE])
                fig.update_traces(marker_line_width=0, marker_cornerradius=3)
                fig.add_hline(y=1, line_dash="dot", line_color="#CBD5E1")
                fig.update_layout(**layout(f"ROAS by {level_label}", xaxis_title="",
                                   xaxis_tickangle=-30, showlegend=False))
                st.plotly_chart(fig, use_container_width=True)

        c3, c4 = st.columns(2)
        with c3:
            fig = px.bar(df_sorted.head(15), x=name_col, y="ctr",
                         color_discrete_sequence=[NEUTRAL])
            fig.update_traces(marker_line_width=0, marker_cornerradius=3)
            fig.update_layout(**layout(f"CTR (%) by {level_label}", xaxis_title="",
                               xaxis_tickangle=-30, showlegend=False))
            st.plotly_chart(fig, use_container_width=True)

        with c4:
            cpa_df = df_sorted[df_sorted["cpa"].notna() & (df_sorted["cpa"] > 0)]
            if not cpa_df.empty:
                fig = px.bar(cpa_df.sort_values("cpa").head(15), x=name_col, y="cpa",
                             color_discrete_sequence=["#F59E0B"])
                fig.update_traces(marker_line_width=0, marker_cornerradius=3)
                fig.update_layout(**layout("Cost per Purchase (Rs.) — lower is better",
                                   xaxis_title="", xaxis_tickangle=-30, showlegend=False))
                st.plotly_chart(fig, use_container_width=True)

        scatter_df = df_sorted[df_sorted["roas"] > 0]
        if not scatter_df.empty and "ctr" in scatter_df.columns:
            fig = px.scatter(scatter_df, x="ctr", y="roas", size="spend",
                             color=name_col, hover_name=name_col,
                             color_discrete_sequence=CHART_COLORS,
                             hover_data={"spend": ":,.0f", "purchases": True})
            fig.add_hline(y=1, line_dash="dot", line_color="#CBD5E1",
                          annotation_text="ROAS = 1", annotation_font_color=MUTED)
            fig.update_layout(**layout("CTR vs ROAS  —  bubble size = spend",
                               xaxis_title="CTR (%)", yaxis_title="ROAS",
                               legend=dict(orientation="h", y=-0.25, x=0)))
            st.plotly_chart(fig, use_container_width=True)

        if "frequency" in df_sorted.columns and df_sorted["frequency"].sum() > 0:
            fig = px.scatter(df_sorted[df_sorted["frequency"] > 0],
                             x="frequency", y="ctr", size="spend", color=name_col,
                             hover_name=name_col, color_discrete_sequence=CHART_COLORS)
            fig.update_layout(**layout("Frequency vs CTR  —  high frequency + low CTR signals creative fatigue",
                               xaxis_title="Avg Frequency", yaxis_title="CTR (%)",
                               legend=dict(orientation="h", y=-0.25, x=0)))
            st.plotly_chart(fig, use_container_width=True)

        st.markdown(f"<p style='font-size:0.8rem;font-weight:600;color:#475569;letter-spacing:0.05em;text-transform:uppercase;margin:1rem 0 0.4rem'>{level_label} — Detail</p>", unsafe_allow_html=True)
        table_cols = [c for c in [
            name_col,
            "campaign_name" if level in ("adset", "ad") else None,
            "adset_name" if level == "ad" else None,
            "spend", "impressions", "reach", "frequency",
            "clicks", "ctr", "cpm", "cpc",
            "purchases", "cost_per_purchase", "roas", "purchase_value",
            "add_to_cart", "landing_page_views",
        ] if c and c in df_sorted.columns]

        rename_map = {
            name_col: level_label[:-1],
            "campaign_name": "Campaign", "adset_name": "Ad Set",
            "spend": "Spend (Rs.)", "impressions": "Impressions", "reach": "Reach",
            "frequency": "Freq.", "clicks": "Clicks", "ctr": "CTR %",
            "cpm": "CPM (Rs.)", "cpc": "CPC (Rs.)", "purchases": "Purchases",
            "cost_per_purchase": "CPA (Rs.)", "roas": "ROAS",
            "purchase_value": "Revenue (Rs.)", "add_to_cart": "Add to Cart",
            "landing_page_views": "LP Views",
        }
        st.dataframe(df_sorted[table_cols].rename(columns=rename_map),
                     use_container_width=True, hide_index=True)


# ── DEMOGRAPHICS ──────────────────────────────────────────────────────────────

with tab_demo:
    with st.spinner("Loading..."):
        try:
            demo_raw = load_demographics(date_range)
            demo_df = pd.DataFrame(demo_raw["rows"])
        except Exception as e:
            st.error(f"Could not load demographic data: {e}")
            demo_df = pd.DataFrame()

    if demo_df.empty:
        st.info("No demographic data available.")
    else:
        metric = st.selectbox("Metric", ["spend", "impressions", "clicks", "ctr", "roas", "purchases", "purchase_value"], key="demo_metric")

        c1, c2 = st.columns(2)
        with c1:
            if "age" in demo_df.columns:
                age_df = demo_df.groupby("age", as_index=False)[metric].sum().sort_values("age")
                fig = px.bar(age_df, x="age", y=metric, color_discrete_sequence=[ACCENT])
                fig.update_traces(marker_line_width=0, marker_cornerradius=3)
                fig.update_layout(**layout(f"{metric.upper()} — Age Groups", xaxis_title=""))
                st.plotly_chart(fig, use_container_width=True)

        with c2:
            if "gender" in demo_df.columns:
                gender_df = demo_df.groupby("gender", as_index=False)[metric].sum()
                fig = px.pie(gender_df, names="gender", values=metric,
                             color_discrete_sequence=[ACCENT, POSITIVE, NEUTRAL], hole=0.55)
                fig.update_traces(textposition="outside", textinfo="label+percent")
                fig.update_layout(**layout(f"{metric.upper()} — Gender Split", showlegend=False))
                st.plotly_chart(fig, use_container_width=True)

        if "age" in demo_df.columns and "gender" in demo_df.columns:
            pivot = demo_df.pivot_table(index="age", columns="gender", values=metric, aggfunc="sum")
            fig = px.imshow(pivot, color_continuous_scale=[[0, "#EFF6FF"], [1, "#1D4ED8"]],
                            aspect="auto", text_auto=".1f")
            fig.update_layout(**layout(f"Age × Gender — {metric.upper()}"))
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(fig, use_container_width=True)

            st.markdown("<p style='font-size:0.8rem;font-weight:600;color:#475569;letter-spacing:0.05em;text-transform:uppercase;margin:1rem 0 0.4rem'>Raw Data</p>", unsafe_allow_html=True)
            st.dataframe(demo_df, use_container_width=True, hide_index=True)


# ── PLACEMENTS & DEVICES ──────────────────────────────────────────────────────

with tab_placement:
    with st.spinner("Loading..."):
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

    metric = st.selectbox("Metric", ["spend", "impressions", "clicks", "ctr", "roas", "purchases"], key="place_metric")

    st.markdown("<p style='font-size:0.8rem;font-weight:600;color:#475569;letter-spacing:0.05em;text-transform:uppercase;margin:0.5rem 0 0.4rem'>Platforms & Placements</p>", unsafe_allow_html=True)
    if not place_df.empty and "publisher_platform" in place_df.columns:
        c1, c2 = st.columns(2)
        with c1:
            plat_df = place_df.groupby("publisher_platform", as_index=False)[metric].sum()
            fig = px.pie(plat_df, names="publisher_platform", values=metric,
                         color_discrete_sequence=CHART_COLORS, hole=0.55)
            fig.update_traces(textposition="outside", textinfo="label+percent")
            fig.update_layout(**layout(f"{metric.upper()} by Platform", showlegend=False))
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            if "platform_position" in place_df.columns:
                pos_df = (place_df.groupby("platform_position", as_index=False)[metric]
                          .sum().sort_values(metric, ascending=True).tail(12))
                fig = px.bar(pos_df, x=metric, y="platform_position", orientation="h",
                             color_discrete_sequence=[ACCENT])
                fig.update_traces(marker_line_width=0, marker_cornerradius=3)
                fig.update_layout(**layout(f"{metric.upper()} by Placement", xaxis_title="", yaxis_title=""))
                st.plotly_chart(fig, use_container_width=True)

        if "platform_position" in place_df.columns:
            pivot = place_df.pivot_table(
                index="publisher_platform", columns="platform_position", values=metric, aggfunc="sum"
            ).fillna(0)
            fig = px.imshow(pivot, color_continuous_scale=[[0, "#EFF6FF"], [1, "#1D4ED8"]],
                            aspect="auto", text_auto=".0f")
            fig.update_layout(**layout(f"Platform × Position — {metric.upper()}"))
            fig.update_coloraxes(showscale=False)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("<p style='font-size:0.8rem;font-weight:600;color:#475569;letter-spacing:0.05em;text-transform:uppercase;margin:0.5rem 0 0.4rem'>Placement Detail</p>", unsafe_allow_html=True)
        st.dataframe(place_df.sort_values(metric, ascending=False), use_container_width=True, hide_index=True)
    else:
        st.info("No placement data available.")

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("<p style='font-size:0.8rem;font-weight:600;color:#475569;letter-spacing:0.05em;text-transform:uppercase;margin:0.5rem 0 0.4rem'>Devices</p>", unsafe_allow_html=True)
    if not device_df.empty and "impression_device" in device_df.columns:
        c1, c2 = st.columns(2)
        with c1:
            fig = px.pie(device_df, names="impression_device", values=metric,
                         color_discrete_sequence=CHART_COLORS, hole=0.55)
            fig.update_traces(textposition="outside", textinfo="label+percent")
            fig.update_layout(**layout(f"{metric.upper()} by Device", showlegend=False))
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = px.bar(device_df.sort_values(metric, ascending=True),
                         x=metric, y="impression_device", orientation="h",
                         color_discrete_sequence=[NEUTRAL])
            fig.update_traces(marker_line_width=0, marker_cornerradius=3)
            fig.update_layout(**layout(f"{metric.upper()} by Device", xaxis_title="", yaxis_title=""))
            st.plotly_chart(fig, use_container_width=True)

        st.dataframe(device_df, use_container_width=True, hide_index=True)
    else:
        st.info("No device data available.")


# ── CONVERSION FUNNEL ─────────────────────────────────────────────────────────

with tab_funnel:
    if df.empty:
        st.info("No data to build a funnel.")
    else:
        total_impressions = int(df["impressions"].sum())
        total_reach       = int(df["reach"].sum())
        total_clicks      = int(df["clicks"].sum())
        total_lp_views    = int(df.get("landing_page_views", pd.Series([0])).sum())
        total_atc         = int(df.get("add_to_cart", pd.Series([0])).sum())
        total_checkout    = int(df.get("initiated_checkout", pd.Series([0])).sum())
        total_purchases   = int(df.get("purchases", pd.Series([0])).sum())

        stages, values = [], []
        for label, val in [
            ("Impressions", total_impressions),
            ("Reach", total_reach),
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
            funnel_colors = ["#1D4ED8", "#2563EB", "#3B82F6", "#60A5FA",
                             "#059669", "#10B981", "#34D399"][:len(stages)]
            fig = go.Figure(go.Funnel(
                y=stages, x=values,
                textposition="inside",
                textinfo="value+percent initial",
                marker=dict(color=funnel_colors, line=dict(width=0)),
                connector=dict(line=dict(color="#E2E8F0", width=1)),
            ))
            fig.update_layout(
                title="Conversion Funnel",
                height=480,
                font=dict(family="Inter, sans-serif", size=12),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(t=40, b=20, l=180, r=40),
            )
            st.plotly_chart(fig, use_container_width=True)

        st.markdown("<p style='font-size:0.8rem;font-weight:600;color:#475569;letter-spacing:0.05em;text-transform:uppercase;margin:1rem 0 0.4rem'>Step Conversion Rates</p>", unsafe_allow_html=True)
        rate_cols = st.columns(4)
        if total_impressions and total_clicks:
            rate_cols[0].metric("Impression to Click", f"{total_clicks/total_impressions*100:.2f}%")
        if total_clicks and total_lp_views:
            rate_cols[1].metric("Click to LP View", f"{total_lp_views/total_clicks*100:.1f}%")
        if total_lp_views and total_atc:
            rate_cols[2].metric("LP View to Cart", f"{total_atc/total_lp_views*100:.1f}%")
        if total_atc and total_purchases:
            rate_cols[3].metric("Cart to Purchase", f"{total_purchases/total_atc*100:.1f}%")

        if "thruplays" in df.columns and df["thruplays"].sum() > 0:
            st.markdown("<hr>", unsafe_allow_html=True)
            st.markdown("<p style='font-size:0.8rem;font-weight:600;color:#475569;letter-spacing:0.05em;text-transform:uppercase;margin:0.5rem 0 0.4rem'>Video Performance</p>", unsafe_allow_html=True)
            vcols = st.columns(3)
            vcols[0].metric("Video Views", f"{int(df['video_views'].sum()):,}")
            vcols[1].metric("Thruplays", f"{int(df['thruplays'].sum()):,}")
            if df["video_views"].sum() > 0:
                vcols[2].metric("Thruplay Rate", f"{df['thruplays'].sum()/df['video_views'].sum()*100:.1f}%")
