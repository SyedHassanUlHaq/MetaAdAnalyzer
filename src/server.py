"""Ad Analyzer MCP Server — Meta Ads + Gemini AI.

Run:  python -m src.server
      uv run ad-analyzer
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from src.analysis import gemini
from src.config import settings
from src.data_sources import meta_ads, mcp_client

mcp = FastMCP(
    name="Ad Analyzer",
    instructions=(
        "AI-powered Meta Ads performance analyzer. "
        "Use fetch_* tools to pull raw data, or analyze_* tools to get Gemini-powered insights. "
        "Use call_upstream_mcp_tool to pull from any other MCP server, then analyze_raw_data to run Gemini on it."
    ),
)


def _json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


# ── Status ────────────────────────────────────────────────────────────────────


@mcp.tool()
def check_configuration() -> str:
    """Show which platforms are configured and ready to use."""
    platforms = ["meta", "gemini"]
    lines = [
        f"- {p}: {'✓ configured' if settings.is_configured(p) else '✗ missing credentials'}"
        for p in platforms
    ]
    return "Platform configuration:\n" + "\n".join(lines) + "\n\nEdit your .env file to configure missing platforms."


# ── Raw data fetch tools ──────────────────────────────────────────────────────


@mcp.tool()
async def fetch_meta_ads(
    date_range: str = "last_30d",
    level: str = "campaign",
) -> str:
    """Fetch raw Meta Ads insights without analysis.

    Args:
        date_range: last_7d | last_30d | last_90d | this_month | last_month
        level: campaign | adset | ad
    """
    data = await meta_ads.get_insights(date_range=date_range, level=level)
    return _json(data)


@mcp.tool()
async def fetch_meta_demographics(date_range: str = "last_30d") -> str:
    """Fetch Meta Ads performance broken down by age and gender.

    Args:
        date_range: last_7d | last_30d | last_90d | this_month | last_month
    """
    data = await meta_ads.get_demographic_breakdown(date_range=date_range)
    return _json(data)


@mcp.tool()
async def fetch_meta_placements(date_range: str = "last_30d") -> str:
    """Fetch Meta Ads performance broken down by placement (Facebook, Instagram, etc.).

    Args:
        date_range: last_7d | last_30d | last_90d | this_month | last_month
    """
    data = await meta_ads.get_placement_breakdown(date_range=date_range)
    return _json(data)


@mcp.tool()
async def fetch_meta_daily_trends(date_range: str = "last_30d") -> str:
    """Fetch daily Meta Ads performance time series.

    Args:
        date_range: last_7d | last_30d | last_90d | this_month | last_month
    """
    data = await meta_ads.get_daily_trends(date_range=date_range)
    return _json(data)


# ── Upstream MCP server tools ─────────────────────────────────────────────────


@mcp.tool()
async def list_upstream_mcp_tools(
    command: str,
    args: list[str],
    env_vars: dict[str, str] | None = None,
) -> str:
    """Discover all tools available on any running MCP server.

    Args:
        command: e.g. 'npx', 'uvx', 'python'
        args: e.g. ['-y', '@some/mcp-server']
        env_vars: optional environment variables to pass to the server process
    """
    tools = await mcp_client.list_tools(command=command, args=args, env=env_vars)
    return _json(tools)


@mcp.tool()
async def call_upstream_mcp_tool(
    command: str,
    args: list[str],
    tool_name: str,
    tool_arguments: dict[str, Any],
    env_vars: dict[str, str] | None = None,
) -> str:
    """Call a tool on any upstream MCP server and return its raw output.

    Args:
        command: Command to launch the upstream server (e.g. 'npx')
        args: Arguments for the command
        tool_name: Name of the tool to call on the upstream server
        tool_arguments: Arguments dict for that tool
        env_vars: Optional env vars for the upstream server process
    """
    return await mcp_client.call_tool(
        command=command,
        args=args,
        tool_name=tool_name,
        tool_args=tool_arguments,
        env=env_vars,
    )


# ── Gemini analysis tools ─────────────────────────────────────────────────────


@mcp.tool()
async def analyze_meta_ads(
    date_range: str = "last_30d",
    context: str = "",
) -> str:
    """Fetch Meta Ads data and analyze it with Gemini AI.

    Args:
        date_range: last_7d | last_30d | last_90d | this_month | last_month
        context: Optional business context (e.g. 'we ran a Black Friday promo')
    """
    data = await meta_ads.get_insights(date_range=date_range)
    return await gemini.analyze_performance(data, context)


@mcp.tool()
async def get_recommendations(
    goal: str = "maximize ROAS",
    date_range: str = "last_30d",
) -> str:
    """Get Gemini AI optimization recommendations for a specific business goal.

    Args:
        goal: Business goal (e.g. 'increase ROAS', 'reduce CPA', 'scale spend 20%')
        date_range: Data lookback period
    """
    if not settings.is_configured("meta"):
        return "Meta Ads not configured. Check .env credentials."

    combined: dict[str, Any] = {
        "goal": goal,
        "meta_ads": await meta_ads.get_insights(date_range=date_range),
    }
    return await gemini.get_recommendations(combined, goal)


@mcp.tool()
async def generate_executive_report(period: str = "Last 30 Days") -> str:
    """Generate a board-ready Meta Ads executive report using Gemini.

    Args:
        period: Label for the reporting period (e.g. 'April 2025', 'Q1 2025')
    """
    if not settings.is_configured("meta"):
        return "Meta Ads not configured. Set credentials in .env first."

    data = await meta_ads.get_insights()
    return await gemini.generate_executive_report({"period": period, "meta_ads": data}, period)


@mcp.tool()
async def analyze_raw_data(
    data: str,
    goal: str = "general performance analysis",
    context: str = "",
) -> str:
    """Analyze ANY raw ad data (JSON or text) with Gemini AI.

    Args:
        data: Raw data string — JSON or plain text
        goal: What kind of analysis to perform
        context: Optional extra context for Gemini
    """
    try:
        parsed: Any = json.loads(data)
    except json.JSONDecodeError:
        parsed = {"raw_text": data}

    payload = {"data": parsed, "goal": goal}
    if context:
        payload["context"] = context

    return await gemini.get_recommendations(payload, goal)


# ── Entry point ───────────────────────────────────────────────────────────────


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
