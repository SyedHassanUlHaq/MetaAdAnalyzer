"""Meta Marketing API client — full insights for ad specialists."""

from __future__ import annotations

import asyncio
from typing import Any

from src.config import settings

_DATE_PRESETS = {
    "last_7d": "last_7d",
    "last_30d": "last_30d",
    "last_90d": "last_90d",
    "this_month": "this_month",
    "last_month": "last_month",
}

# Core insight fields fetched for every level
_INSIGHT_FIELDS = [
    "campaign_id", "campaign_name",
    "adset_id", "adset_name",
    "ad_id", "ad_name",
    "impressions", "reach", "frequency",
    "clicks", "unique_clicks",
    "ctr", "unique_ctr",
    "cpc", "cpm", "cpp",
    "spend",
    "actions",
    "cost_per_action_type",
    "outbound_clicks",
    "outbound_clicks_ctr",
    "purchase_roas",
    "video_avg_time_watched_actions",
    "video_p25_watched_actions",
    "video_p50_watched_actions",
    "video_p75_watched_actions",
    "video_p100_watched_actions",
    "video_thruplay_watched_actions",
    "inline_link_clicks",
    "inline_link_click_ctr",
]

# Lightweight fields for breakdown queries
_BREAKDOWN_FIELDS = [
    "impressions", "reach", "clicks", "spend",
    "ctr", "cpm", "cpc",
    "actions", "cost_per_action_type", "purchase_roas",
]


def _require_credentials() -> None:
    if not settings.is_configured("meta"):
        raise RuntimeError(
            "Meta Ads not configured. Set META_ACCESS_TOKEN and META_AD_ACCOUNT_ID in .env"
        )


def _parse_actions(actions: list[dict] | None) -> dict[str, float]:
    if not actions:
        return {}
    return {a["action_type"]: float(a.get("value", 0)) for a in actions}


def _extract(actions: dict, key: str) -> float:
    return actions.get(key, 0.0)


def _roas_value(roas_data: Any) -> float:
    if isinstance(roas_data, list) and roas_data:
        return float(roas_data[0].get("value", 0))
    return 0.0


def _to_float(val: Any) -> float:
    """Safely cast Meta API values to float — handles strings, numbers, and action-lists."""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        try:
            return float(val)
        except ValueError:
            return 0.0
    if isinstance(val, list) and val:
        return float(val[0].get("value", 0))
    return 0.0


def _init_api():
    from facebook_business.api import FacebookAdsApi
    from facebook_business.adobjects.adaccount import AdAccount
    FacebookAdsApi.init(access_token=settings.META_ACCESS_TOKEN)
    return AdAccount(f"act_{settings.META_AD_ACCOUNT_ID}")


def _normalize_row(row: dict) -> dict:
    """Parse action lists and cast numeric strings to proper types."""
    row["actions"] = _parse_actions(row.get("actions"))
    row["cost_per_action_type"] = _parse_actions(row.get("cost_per_action_type"))
    row["outbound_clicks"] = _parse_actions(row.get("outbound_clicks"))
    row["video_thruplay_watched_actions"] = _parse_actions(row.get("video_thruplay_watched_actions"))

    # Named conversion metrics
    row["purchases"] = _extract(row["actions"], "purchase")
    row["add_to_cart"] = _extract(row["actions"], "add_to_cart")
    row["initiated_checkout"] = _extract(row["actions"], "initiate_checkout")
    row["landing_page_views"] = _extract(row["actions"], "landing_page_view")
    row["link_clicks"] = _extract(row["actions"], "link_click")
    row["video_views"] = _extract(row["actions"], "video_view")
    row["thruplays"] = sum(row["video_thruplay_watched_actions"].values()) if row["video_thruplay_watched_actions"] else 0.0

    spend = float(row.get("spend", 0) or 0)
    roas = _roas_value(row.get("purchase_roas"))
    row["roas"] = roas
    row["purchase_value"] = round(roas * spend, 2)
    row["cost_per_purchase"] = round(spend / row["purchases"], 2) if row["purchases"] > 0 else None

    # Cast int fields
    for f in ["impressions", "reach", "clicks", "unique_clicks", "inline_link_clicks"]:
        row[f] = int(row[f]) if row.get(f) else 0

    # Cast float fields (some are returned as action-lists by Meta API)
    for f in ["spend", "ctr", "cpc", "cpm", "cpp", "frequency", "unique_ctr",
              "inline_link_click_ctr", "outbound_clicks_ctr"]:
        row[f] = _to_float(row.get(f))

    return row


# ── Public async API ──────────────────────────────────────────────────────────


async def get_insights(
    date_range: str = "last_30d",
    level: str = "campaign",
) -> dict[str, Any]:
    """Campaign / adset / ad level insights with full conversion metrics."""
    _require_credentials()
    return await asyncio.to_thread(_fetch_insights_sync, date_range, level)


async def get_demographic_breakdown(date_range: str = "last_30d") -> dict[str, Any]:
    """Insights broken down by age × gender."""
    _require_credentials()
    return await asyncio.to_thread(_fetch_breakdown_sync, date_range, ["age", "gender"])


async def get_placement_breakdown(date_range: str = "last_30d") -> dict[str, Any]:
    """Insights broken down by publisher platform and placement position."""
    _require_credentials()
    return await asyncio.to_thread(_fetch_breakdown_sync, date_range, ["publisher_platform", "platform_position"])


async def get_device_breakdown(date_range: str = "last_30d") -> dict[str, Any]:
    """Insights broken down by device."""
    _require_credentials()
    return await asyncio.to_thread(_fetch_breakdown_sync, date_range, ["impression_device"])


async def get_daily_trends(date_range: str = "last_30d") -> dict[str, Any]:
    """Day-by-day account-level performance time series."""
    _require_credentials()
    return await asyncio.to_thread(_fetch_daily_trends_sync, date_range)


# ── Sync workers (run in thread pool) ────────────────────────────────────────


def _fetch_insights_sync(date_range: str, level: str) -> dict[str, Any]:
    account = _init_api()
    preset = _DATE_PRESETS.get(date_range, "last_30d")

    insights = account.get_insights(
        fields=_INSIGHT_FIELDS,
        params={"date_preset": preset, "level": level, "limit": 500},
    )

    rows: list[dict] = [_normalize_row(dict(i)) for i in insights]

    total_spend = sum(r["spend"] for r in rows)
    total_impressions = sum(r["impressions"] for r in rows)
    total_clicks = sum(r["clicks"] for r in rows)
    total_reach = sum(r["reach"] for r in rows)
    total_purchases = sum(r["purchases"] for r in rows)
    total_purchase_value = sum(r["purchase_value"] for r in rows)

    return {
        "platform": "meta_ads",
        "date_range": date_range,
        "level": level,
        "account_id": settings.META_AD_ACCOUNT_ID,
        "summary": {
            "total_spend_usd": round(total_spend, 2),
            "total_impressions": total_impressions,
            "total_reach": total_reach,
            "total_clicks": total_clicks,
            "total_purchases": int(total_purchases),
            "total_purchase_value": round(total_purchase_value, 2),
            "overall_roas": round(total_purchase_value / total_spend, 2) if total_spend else 0,
            "cost_per_purchase": round(total_spend / total_purchases, 2) if total_purchases else 0,
            "average_ctr": round(total_clicks / total_impressions * 100, 2) if total_impressions else 0,
            "average_cpm": round(total_spend / total_impressions * 1000, 2) if total_impressions else 0,
            "average_cpc": round(total_spend / total_clicks, 2) if total_clicks else 0,
            "average_frequency": round(sum(r["frequency"] for r in rows) / len(rows), 2) if rows else 0,
        },
        "rows": rows,
    }


def _fetch_breakdown_sync(date_range: str, breakdowns: list[str]) -> dict[str, Any]:
    account = _init_api()
    preset = _DATE_PRESETS.get(date_range, "last_30d")

    insights = account.get_insights(
        fields=_BREAKDOWN_FIELDS,
        params={
            "date_preset": preset,
            "level": "account",
            "breakdowns": breakdowns,
            "limit": 500,
        },
    )

    rows = []
    for insight in insights:
        row = dict(insight)
        actions = _parse_actions(row.pop("actions", None))
        row.pop("cost_per_action_type", None)
        roas_data = row.pop("purchase_roas", None)

        row["purchases"] = _extract(actions, "purchase")
        row["add_to_cart"] = _extract(actions, "add_to_cart")
        spend = float(row.get("spend", 0) or 0)
        roas = _roas_value(roas_data)
        row["roas"] = roas
        row["purchase_value"] = round(roas * spend, 2)
        row["cost_per_purchase"] = round(spend / row["purchases"], 2) if row["purchases"] > 0 else None

        for f in ["impressions", "reach", "clicks"]:
            row[f] = int(row.get(f) or 0)
        for f in ["spend", "ctr", "cpm", "cpc"]:
            row[f] = _to_float(row.get(f))

        rows.append(row)

    return {"breakdowns": breakdowns, "date_range": date_range, "rows": rows}


def _fetch_daily_trends_sync(date_range: str) -> dict[str, Any]:
    account = _init_api()
    preset = _DATE_PRESETS.get(date_range, "last_30d")

    insights = account.get_insights(
        fields=_BREAKDOWN_FIELDS + ["date_start", "date_stop"],
        params={
            "date_preset": preset,
            "level": "account",
            "time_increment": 1,
            "limit": 500,
        },
    )

    rows = []
    for insight in insights:
        row = dict(insight)
        actions = _parse_actions(row.pop("actions", None))
        row.pop("cost_per_action_type", None)
        roas_data = row.pop("purchase_roas", None)

        row["purchases"] = _extract(actions, "purchase")
        row["add_to_cart"] = _extract(actions, "add_to_cart")
        spend = float(row.get("spend", 0) or 0)
        roas = _roas_value(roas_data)
        row["roas"] = roas
        row["purchase_value"] = round(roas * spend, 2)

        for f in ["impressions", "reach", "clicks"]:
            row[f] = int(row.get(f) or 0)
        for f in ["spend", "ctr", "cpm", "cpc"]:
            row[f] = _to_float(row.get(f))

        rows.append(row)

    return {
        "date_range": date_range,
        "rows": sorted(rows, key=lambda x: x.get("date_start", "")),
    }
