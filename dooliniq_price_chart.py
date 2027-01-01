"""DoolinIQ Chart Intelligence: manually curated, 24-hour chart publications.

Separate from DoolinIQ_MobileV2.py. Never changes the main application.
Requires streamlit, pandas, plotly. One Active/TICKER.json per publication.
"""
from __future__ import annotations

import html
import json
import math
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent / "PublicData" / "ChartIntelligence"
ACTIVE = ROOT / "Active"
ARCHIVE = ROOT / "Archive"
TIMEFRAMES = ("30D", "5D", "1D")
DISCLAIMER = (
    "Estimated chart data: Approximate visual reconstruction from supplied "
    "screenshots, not verified historical market prices or timestamps. "
    "Educational illustration only; not live pricing or investment advice."
)


def _utc(text):
    if not isinstance(text, str):
        raise ValueError("Publication timestamp must be a string")
    dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Publication timestamp must include UTC offset")
    return dt.astimezone(timezone.utc)


def _validate(record, ticker):
    if not isinstance(record, dict) or record.get("ticker") != ticker:
        raise ValueError("Publication ticker mismatch")
    if not isinstance(record.get("source"), str) or not record["source"].strip():
        raise ValueError("Data source required")
    if not isinstance(record.get("timezone"), str) or not record["timezone"].strip():
        raise ValueError("Timezone description required")
    published = record.get("published_at_utc")
    if published != "AUTO":
        _utc(published)
    charts = record.get("charts")
    if not isinstance(charts, dict) or not charts or any(t not in TIMEFRAMES for t in charts):
        raise ValueError("Charts must be a dictionary keyed by 30D, 5D, 1D")
    for timeframe, chart in charts.items():
        if not isinstance(chart, dict) or not isinstance(chart.get("observation"), str) or not chart["observation"].strip():
            raise ValueError(f"Observation missing for {timeframe}")
        points = chart.get("points")
        if not isinstance(points, list) or len(points) < 2:
            raise ValueError(f"At least two points required for {timeframe}")
        for point in points:
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError("Screenshot points must be [relative_position, approximate_price]")
            x, y = point
            if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in (x, y)) or not 0 <= x <= 100 or y <= 0:
                raise ValueError("Invalid screenshot chart point")
    return published


def _save_json(path, record):
    # Explicit UTF-8 without BOM, avoiding Windows PowerShell 5.1 encoding issues.
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _archive(path, record):
    published = _utc(record["published_at_utc"])
    folder = ARCHIVE / record["ticker"]
    folder.mkdir(parents=True, exist_ok=True)
    stem = published.strftime("%Y-%m-%dT%H-%M-%SZ")
    destination = folder / (stem + ".json")
    # Never overwrite an existing historical publication.
    if destination.exists():
        suffix = 2
        while (folder / f"{stem}-{suffix}.json").exists():
            suffix += 1
        destination = folder / f"{stem}-{suffix}.json"
    shutil.move(str(path), str(destination))


def current_publication(ticker):
    ticker = str(ticker).strip().upper()
    if not re.fullmatch(r"[A-Z0-9.-]{1,12}", ticker):
        raise ValueError("Invalid ticker")
    path = ACTIVE / (ticker + ".json")
    if not path.is_file():
        return None
    # utf-8-sig also reads older files saved with a BOM.
    record = json.loads(path.read_text(encoding="utf-8-sig"))
    published_text = _validate(record, ticker)
    now = datetime.now(timezone.utc)
    if published_text == "AUTO":
        # First successful load starts a single 24-hour window. Never renew on refresh.
        record["published_at_utc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        record["expires_at_utc"] = (now + timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
        _save_json(path, record)
    published = _utc(record["published_at_utc"])
    if published > now:
        raise ValueError("Publication date cannot be in the future")
    # Expiration is derived from publication, not a user-editable expiry value.
    if now >= published + timedelta(hours=24):
        _archive(path, record)
        return None
    return record


def dooliniq_price_chart(df, title, timeframe, height=300):
    """Create a line graph from relative screenshot positions and estimated USD prices."""
    if timeframe not in TIMEFRAMES:
        raise ValueError("Unsupported timeframe")
    data = df.copy().sort_values("position")
    fig = go.Figure(go.Scatter(
        x=data["position"], y=data["price"], mode="lines",
        line=dict(color="#75DCC0", width=3), name="Estimated price",
        hovertemplate="Relative position: %{x:.0f}%<br>Approx. $%{y:.2f}<extra></extra>"
    ))
    fig.update_xaxes(title_text="Screenshot position", range=[0, 100], ticksuffix="%", dtick=20, gridcolor="#345065", title_font=dict(color="#A7DDF0", size=10), tickfont=dict(color="#A7DDF0", size=10))
    fig.update_yaxes(title_text="Approx. price (USD)", tickprefix="$", tickformat=".2f", autorange=True, gridcolor="#345065", title_font=dict(color="#A7DDF0", size=10), tickfont=dict(color="#A7DDF0", size=10))
    fig.update_layout(title=dict(text=title, font=dict(color="#A7DDF0", size=10)), paper_bgcolor="#0A1628", plot_bgcolor="#0A1628", font=dict(color="#A7DDF0", size=10), font_color="#A7DDF0", margin=dict(l=42, r=8, t=28, b=32), height=height, showlegend=False)
    return fig


def render_stock_charts(ticker):
    """Existing DoolinIQ Charts tab calls this function with its selected ticker."""
    try:
        record = current_publication(ticker)
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
        st.error(f"Chart publication error: {exc}")
        return
    if record is None:
        st.info("No current chart available for this stock.")
        return
    st.warning(record.get("disclaimer") or DISCLAIMER)
    st.caption(f"Historical screenshot reconstruction · Published: {record['published_at_utc']} · Expires 24 hours after publication · Source: {record['source']}")
    def show_chart(timeframe):
        chart = record["charts"].get(timeframe)
        if not chart:
            return
        df = pd.DataFrame(chart["points"], columns=["position", "price"])
        fig = dooliniq_price_chart(df, f"{ticker} · {timeframe} trend", timeframe, height=160)
        st.plotly_chart(fig, use_container_width=True, theme=None)
        st.markdown("<div class='dq-chart-note' style='color:#A7DDF0;font-size:10px;line-height:1.25;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden;'>" + html.escape(chart["observation"]) + "</div>", unsafe_allow_html=True)

    show_chart("1D")
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    left, right = st.columns(2, gap="medium")
    with left:
        show_chart("5D")
    with right:
        show_chart("30D")
    st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
    st.markdown("<div class='dq-chart-note' style='color:#A7DDF0;font-size:10px;line-height:1.25;text-align:center;'>X-axis positions are relative to screenshots. Exact dates and intraday times are not verified.</div>", unsafe_allow_html=True)
    st.markdown("<div style='height:72px'></div>", unsafe_allow_html=True)
