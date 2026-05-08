"""Meta Marketing API client — full insights for ad specialists."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta
from typing import Any

from src.config import settings

_DATE_PRESETS = {
    "last_7d": "last_7d",
    "last_30d": "last_30d",
    "last_90d": "last_90d",
    "this_month": "this_month",
    "last_month": "last_month",
}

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

_BREAKDOWN_FIELDS = [
    "impressions", "reach", "clicks", "spend",
    "ctr", "cpm", "cpc",
    "actions", "cost_per_action_type", "purchase_roas",
]


# ── Helpers ───────────────────────────────────────────────────────────────────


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
    row["actions"] = _parse_actions(row.get("actions"))
    row["cost_per_action_type"] = _parse_actions(row.get("cost_per_action_type"))
    row["outbound_clicks"] = _parse_actions(row.get("outbound_clicks"))
    row["video_thruplay_watched_actions"] = _parse_actions(row.get("video_thruplay_watched_actions"))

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

    for f in ["impressions", "reach", "clicks", "unique_clicks", "inline_link_clicks"]:
        row[f] = int(row[f]) if row.get(f) else 0
    for f in ["spend", "ctr", "cpc", "cpm", "cpp", "frequency", "unique_ctr",
              "inline_link_click_ctr", "outbound_clicks_ctr"]:
        row[f] = _to_float(row.get(f))

    return row


def _make_summary(rows: list[dict], date_range: str, level: str) -> dict[str, Any]:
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


def _get_actual_date_range(preset: str) -> tuple[date, date]:
    """Return (since, until) dates for the given preset."""
    today = date.today()
    yesterday = today - timedelta(days=1)
    if preset == "last_7d":
        return yesterday - timedelta(days=6), yesterday
    if preset == "last_30d":
        return yesterday - timedelta(days=29), yesterday
    if preset == "last_90d":
        return yesterday - timedelta(days=89), yesterday
    if preset == "this_month":
        return today.replace(day=1), yesterday
    if preset == "last_month":
        first_of_this = today.replace(day=1)
        last_of_prev = first_of_this - timedelta(days=1)
        first_of_prev = last_of_prev.replace(day=1)
        return first_of_prev, last_of_prev
    return yesterday - timedelta(days=29), yesterday


def _get_previous_date_range(preset: str) -> tuple[date, date]:
    """Return the equivalent period immediately before the given preset."""
    since, until = _get_actual_date_range(preset)
    span = (until - since).days + 1
    prev_until = since - timedelta(days=1)
    prev_since = prev_until - timedelta(days=span - 1)
    return prev_since, prev_until


def _days_elapsed(preset: str) -> int:
    since, _ = _get_actual_date_range(preset)
    return (date.today() - since).days


def _period_total_days(preset: str) -> int:
    since, until = _get_actual_date_range(preset)
    return (until - since).days + 1


# ── Public async API ──────────────────────────────────────────────────────────


async def get_insights(date_range: str = "last_30d", level: str = "campaign") -> dict[str, Any]:
    _require_credentials()
    return await asyncio.to_thread(_fetch_insights_sync, date_range, level)


async def get_previous_period_insights(date_range: str = "last_30d", level: str = "campaign") -> dict[str, Any]:
    """Same metrics for the period immediately preceding the given preset."""
    _require_credentials()
    since, until = _get_previous_date_range(date_range)
    return await asyncio.to_thread(_fetch_by_date_range_sync, str(since), str(until), level)


async def get_demographic_breakdown(date_range: str = "last_30d") -> dict[str, Any]:
    _require_credentials()
    return await asyncio.to_thread(_fetch_breakdown_sync, date_range, ["age", "gender"])


async def get_placement_breakdown(date_range: str = "last_30d") -> dict[str, Any]:
    _require_credentials()
    return await asyncio.to_thread(_fetch_breakdown_sync, date_range, ["publisher_platform", "platform_position"])


async def get_device_breakdown(date_range: str = "last_30d") -> dict[str, Any]:
    _require_credentials()
    return await asyncio.to_thread(_fetch_breakdown_sync, date_range, ["impression_device"])


async def get_hourly_breakdown(date_range: str = "last_7d") -> dict[str, Any]:
    """Spend/CTR/impressions broken down by hour of day (account timezone)."""
    _require_credentials()
    return await asyncio.to_thread(
        _fetch_breakdown_sync, date_range,
        ["hourly_stats_aggregated_by_advertiser_time_zone"]
    )


async def get_daily_trends(date_range: str = "last_30d") -> dict[str, Any]:
    _require_credentials()
    return await asyncio.to_thread(_fetch_daily_trends_sync, date_range)


async def get_campaign_budgets() -> dict[str, Any]:
    """Campaign names, status, daily/lifetime budgets, and objective."""
    _require_credentials()
    return await asyncio.to_thread(_fetch_campaign_budgets_sync)


# ── Sync workers ──────────────────────────────────────────────────────────────


def _fetch_insights_sync(date_range: str, level: str) -> dict[str, Any]:
    account = _init_api()
    preset = _DATE_PRESETS.get(date_range, "last_30d")
    insights = account.get_insights(
        fields=_INSIGHT_FIELDS,
        params={"date_preset": preset, "level": level, "limit": 500},
    )
    rows = [_normalize_row(dict(i)) for i in insights]
    return _make_summary(rows, date_range, level)


def _fetch_by_date_range_sync(since: str, until: str, level: str) -> dict[str, Any]:
    account = _init_api()
    insights = account.get_insights(
        fields=_INSIGHT_FIELDS,
        params={
            "time_range": {"since": since, "until": until},
            "level": level,
            "limit": 500,
        },
    )
    rows = [_normalize_row(dict(i)) for i in insights]
    return _make_summary(rows, f"{since} to {until}", level)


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


def _fetch_campaign_budgets_sync() -> dict[str, Any]:
    from facebook_business.api import FacebookAdsApi
    from facebook_business.adobjects.adaccount import AdAccount
    FacebookAdsApi.init(access_token=settings.META_ACCESS_TOKEN)
    account = AdAccount(f"act_{settings.META_AD_ACCOUNT_ID}")

    campaigns = account.get_campaigns(fields=[
        "id", "name", "status", "effective_status",
        "daily_budget", "lifetime_budget",
        "start_time", "stop_time",
        "objective", "bid_strategy",
    ])
    rows = []
    for c in campaigns:
        row = dict(c)
        # Meta returns budgets as integer strings in the account's minor currency unit (/100)
        for b in ("daily_budget", "lifetime_budget"):
            if row.get(b):
                row[b] = float(row[b]) / 100
        rows.append(row)
    return {"rows": rows}
