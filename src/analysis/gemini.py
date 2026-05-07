"""Gemini AI analyzer — all prompts for ad analysis live here."""

from __future__ import annotations

import json
from typing import Any

from google import genai
from google.genai import types

from src.config import settings

_CONFIG = types.GenerateContentConfig(temperature=0.4, max_output_tokens=8192)

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY not set in .env")
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def _generate_sync(prompt: str) -> str:
    response = _get_client().models.generate_content(
        model=settings.GEMINI_MODEL,
        contents=prompt,
        config=_CONFIG,
    )
    return response.text or ""


async def _generate(prompt: str) -> str:
    import asyncio
    return await asyncio.to_thread(_generate_sync, prompt)


def _dump(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


# ── Public analysis functions ───────────────────────────────────────────────


async def analyze_performance(data: dict[str, Any], context: str = "") -> str:
    """General campaign performance analysis across any platform."""
    prompt = f"""You are a senior digital advertising analyst. Analyze the following ad data and provide structured, actionable insights.

{f"Business context: {context}" if context else ""}

Data:
{_dump(data)}

Respond in markdown with exactly these sections:
## Performance Summary
(2–3 sentences on overall health)

## Top Performers
(bullet list of best campaigns/channels with specific numbers)

## Underperformers
(bullet list of weakest areas with specific numbers)

## Key Trends
(2–4 notable patterns, each backed by data)

## Recommendations
(5 specific, prioritized actions — include estimated impact for each)

## Budget Reallocation
(concrete suggestion on where to shift spend and why)
"""
    return await _generate(prompt)


async def analyze_shopify(data: dict[str, Any], context: str = "") -> str:
    """E-commerce sales analysis focused on revenue and product performance."""
    prompt = f"""You are an e-commerce growth analyst. Analyze these Shopify store metrics and provide revenue-focused insights.

{f"Business context: {context}" if context else ""}

Shopify Data:
{_dump(data)}

Respond in markdown with:
## Revenue Summary
(overall performance vs what's expected for this period)

## Top Products
(best sellers by revenue with insights on why they're winning)

## Sales Channels
(breakdown by traffic source / sales channel with efficiency scores)

## Conversion Insights
(order values, discount usage, fulfillment patterns)

## Growth Opportunities
(5 specific recommendations to grow revenue — be concrete)

## Red Flags
(any metrics that need immediate attention)
"""
    return await _generate(prompt)


async def compare_platforms(platform_data: dict[str, Any]) -> str:
    """Side-by-side comparison of performance across platforms."""
    prompt = f"""You are a cross-channel marketing analyst. Compare performance across these platforms and provide strategic budget and attribution insights.

Multi-Platform Data:
{_dump(platform_data)}

Respond in markdown with:
## Platform Comparison Table
(markdown table: Platform | Spend/Traffic | Conversions | Revenue | ROAS/ROI)

## Attribution Analysis
(how each platform contributes to the customer journey)

## Top Performing Platform
(which deserves more budget and why, with data)

## Underperforming Platform
(what's dragging results and specific fixes)

## Budget Reallocation Strategy
(concrete % split recommendation across platforms)

## 30-Day Action Plan
(week-by-week priorities)
"""
    return await _generate(prompt)


async def get_recommendations(data: dict[str, Any], goal: str) -> str:
    """Generate prioritized optimization recommendations for a specific goal."""
    prompt = f"""You are a paid media strategist. Generate 5 high-impact recommendations to achieve the stated goal, backed entirely by the data provided.

Goal: {goal}

Data:
{_dump(data)}

For each recommendation, respond in this exact format:

### Recommendation N: [Short title]
- **Action**: [Exactly what to do — be specific, name campaigns/products/metrics]
- **Why**: [Data point(s) that justify this action]
- **Expected Impact**: [Quantified estimate where possible]
- **Priority**: High | Medium | Low
- **Effort**: Easy (< 1hr) | Medium (1 day) | Hard (1 week+)
- **Platform**: [Meta Ads | Shopify | All]

After the 5 recommendations, add:
## Quick Wins (Do Today)
(the 2 easiest/highest-impact actions from above)
"""
    return await _generate(prompt)


async def generate_executive_report(all_data: dict[str, Any], period: str) -> str:
    """Generate a board-ready executive summary from all platform data."""
    prompt = f"""You are a CMO preparing a weekly marketing performance report for the executive team. Be concise, data-driven, and business-focused. Avoid technical jargon.

Period: {period}

All Platform Data:
{_dump(all_data)}

Write a concise executive report in markdown:

# Marketing Performance Report — {period}

## Executive Summary
(3–4 sentences: what happened, what it means for the business)

## Revenue Impact
(total attributed revenue, ROAS, key wins)

## Key Metrics Scorecard
(markdown table with actual vs target if available, or vs prior period)

## Biggest Wins
(2–3 things that worked well)

## Biggest Risks
(2–3 issues that need leadership attention)

## Next Period Priorities
(top 3 actions the team will take)

## Budget Snapshot
(total spend across platforms, efficiency summary)
"""
    return await _generate(prompt)
