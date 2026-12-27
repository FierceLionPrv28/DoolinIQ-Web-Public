from __future__ import annotations

import json
import math
from html import escape
from pathlib import Path

import streamlit as st
import os
import stripe
from datetime import datetime, timezone

CORE_MONTHLY_PRICE_ID = "price_1Uqw8SFHAtbDFK1GtRUsBzek"
CORE_ANNUAL_PRICE_ID = "price_1UqwIRFHAtbDFK1GJhMOag3x"

def create_checkout(price_id):
    key = os.getenv("STRIPE_SECRET_KEY", "")
    if not key.startswith("sk_test_"):
        return None
    if price_id not in (CORE_MONTHLY_PRICE_ID, CORE_ANNUAL_PRICE_ID):
        return None
    stripe.api_key = key
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url="http://localhost:8507/?checkout=success",
        cancel_url="http://localhost:8507/?checkout=cancel",
    )
    return session.url

# DoolinIQ second-launch presentation prototype.
# Public educational data and sandbox Checkout only. No paid access or brokerage connections.
TICKERS = ("SOUN", "F", "NG", "ESRT", "EVCM")
DATA_FILE = Path(__file__).resolve().parent / "PublicData" / "DoolinIQ_Free_Public.json"

COMPANIES = {
    "SOUN": {
        "name": "SoundHound AI", "theme": "Artificial Intelligence · Voice AI",
        "definition": "Conversational AI and voice technology for businesses.",
        "rationale": "Voice AI company with a recorded history of completed trading cycles.",
        "watch": [("Customer adoption", "More businesses using voice technology"), ("Revenue growth", "Adoption translating into reported sales and margins"), ("Profitability", "Progress from growth toward actual earnings")],
        "research": "SoundHound develops conversational AI and voice technology for business applications.",
        "risks": [("Competition", "Other AI firms can win customers."), ("Operating losses", "Growth may not reach profitability."), ("Big-customer risk", "Too much revenue may depend on a few relationships."), ("Valuation swings", "Market expectations can change fast.")],
        "lesson": "Recorded winning cycles do not tell us what the next cycle will do.",
    },
    "F": {
        "name": "Ford Motor Company", "theme": "Automotive · Electric Vehicles",
        "definition": "Vehicle manufacturing with hybrid and electric vehicle development.",
        "rationale": "An established automaker with recorded historical trading cycles.",
        "watch": [("Vehicle demand", "Deliveries and buyer interest"), ("Hybrid and EV performance", "Sales translating into stronger economics"), ("Cash flow", "Sustainable automotive profitability")],
        "research": "Ford combines established automotive businesses with hybrid and electric vehicle development.",
        "risks": [("Slower vehicle sales", "Demand may weaken."), ("Manufacturing costs", "Production expenses can pressure margins."), ("EV profitability", "Electric vehicle investments may take time to pay off."), ("Pricing pressure", "Competition can reduce selling prices.")],
        "lesson": "Historical trading results should be considered separately from automotive business performance.",
    },
    "NG": {
        "name": "NOVAGOLD", "theme": "Precious Metals · Gold Development",
        "definition": "Gold-resource development with project and financing milestones.",
        "rationale": "A gold-development company with recorded historical trading cycles.",
        "watch": [("Project progress", "Development milestones advancing"), ("Financing", "Funding to support the project"), ("Gold market", "Commodity conditions affecting project economics")],
        "research": "NOVAGOLD provides exposure to gold-resource development and project execution milestones.",
        "risks": [("Project delays", "Development schedules can slip."), ("Funding needs", "Projects may require additional financing."), ("Gold-price swings", "Commodity prices affect economics."), ("Development uncertainty", "Project execution is not guaranteed.")],
        "lesson": "Recorded cycles should be viewed alongside gold prices and project-development uncertainty.",
    },
    "ESRT": {
        "name": "Empire State Realty Trust", "theme": "Commercial Real Estate",
        "definition": "A real estate investment trust with commercial rental properties.",
        "rationale": "Commercial real estate exposure with recorded historical trading cycles.",
        "watch": [("Occupancy", "More space leased"), ("Rental income", "Property demand supporting revenue"), ("Debt costs", "Refinancing and interest expenses")],
        "research": "Empire State Realty Trust owns commercial properties and receives rental income.",
        "risks": [("Empty office space", "Vacancies can reduce rental income."), ("Higher borrowing costs", "Interest expenses may rise."), ("Weaker rental demand", "Leasing activity may slow."), ("Refinancing pressure", "Debt maturities create uncertainty.")],
        "lesson": "Trading outcomes do not directly measure the performance of the underlying properties.",
    },
    "EVCM": {
        "name": "EverCommerce", "theme": "Software as a Service",
        "definition": "Business-management software for service-oriented companies.",
        "rationale": "A software business with recorded historical trading cycles.",
        "watch": [("Recurring revenue", "Subscription business stability"), ("Customer retention", "Businesses continuing to use the software"), ("Cash flow", "Revenue translating into operating strength")],
        "research": "EverCommerce provides software and business-management solutions for service companies.",
        "risks": [("Customer losses", "Customers may leave or reduce spending."), ("Strong competitors", "Other software vendors can win accounts."), ("Debt pressure", "Financing obligations may constrain operations."), ("Profitability challenges", "Revenue growth may not become earnings.")],
        "lesson": "Historical trading outcomes do not establish future company financial performance.",
    },
}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def money(value):
    n = number(value)
    if n is None:
        return "N/A"
    return f"{'-' if n < 0 else ''}${abs(n):,.2f}"


def days(value):
    n = number(value)
    return "N/A" if n is None else f"{n:.1f} days"


def load_public_data():
    try:
        payload = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st.error("Approved public research snapshot is unavailable.")
        st.stop()
    rows = payload.get("records") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or len(rows) != 5 or any(not isinstance(r, dict) for r in rows):
        st.error("The approved public snapshot must contain exactly five records.")
        st.stop()
    records = {r.get("ticker"): r for r in rows}
    if set(records) != set(TICKERS):
        st.error("Public research tickers do not match the Starter Five.")
        st.stop()
    return payload, records


st.set_page_config(page_title="DoolinIQ Free | Mobile Experience", page_icon="📱", layout="centered", initial_sidebar_state="collapsed")

st.markdown("""
<style>
.block-container {max-width:780px;padding-top:1rem;padding-bottom:2rem}
.dq-header,.dq-company,.dq-pulse {background:linear-gradient(135deg,#102B4B,#164A70);color:#fff;border-radius:18px;padding:18px;margin:10px 0}
.dq-header-grid {display:grid;grid-template-columns:1.4fr 1.2fr 1fr;gap:15px;align-items:center}
.dq-brand {font-size:29px;font-weight:900;color:#fff}
.dq-tagline {font-size:17px;font-weight:800;color:#fff}
.dq-small {font-size:13px;color:#D2E7F1;line-height:1.5}
.dq-free {display:inline-block;background:#38D6AB;color:#102B4B;padding:5px 12px;border-radius:20px;font-weight:800;font-size:12px;margin-top:7px}
.dq-stock {font-size:30px;font-weight:900;color:#fff}
.dq-company-grid {display:grid;grid-template-columns:1fr 2fr;gap:20px;align-items:center}
.dq-ticker {font-size:55px;font-weight:900;color:#7EE5D1}
.dq-name {font-size:24px;font-weight:800;color:#fff}
.dq-metrics {display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:10px 0}
.dq-metric {background:#1A3A5C;border-top:4px solid #38D6AB;border-radius:15px;padding:16px;color:#fff}
.dq-number {font-size:42px;font-weight:900;color:#fff}
.dq-label {font-size:14px;color:#8BE7D2;font-weight:800}
.dq-trust {color:#B6C7D2;font-size:13px;line-height:1.5;margin:10px 0}
.dq-pulse {background:#142E48}
.dq-pulse-grid {display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}
.dq-pulse-stat {background:#1A3A5C;border-radius:10px;text-align:center;padding:12px 4px}
.dq-pulse-num {font-size:28px;font-weight:850;color:#fff}
.dq-pulse-label {font-size:12px;color:#BDE4DF}
.dq-pulse-foot {border-top:1px solid #5A8B9D;margin-top:14px;padding-top:12px;color:#DDEBF1;font-size:13px}
.dq-core {background:linear-gradient(135deg,#102A40,#172447);color:#F0F6FB;border:1px solid #367A91;border-radius:20px;padding:22px;margin-top:18px}
.dq-core-title {color:#fff;font-size:25px;font-weight:850}
.dq-core-kicker {color:#7EE5D1;font-size:12px;font-weight:800;letter-spacing:1px}
.dq-core-copy {color:#D9E8F3;font-size:16px;line-height:1.65}
.dq-trust-box {border:2px solid #4B8DA8;border-radius:12px;padding:12px;font-weight:750;margin:12px 0}
div[role="radiogroup"] {background:#102B4B;border-radius:14px;padding:10px;gap:6px}
div[role="radiogroup"] label {color:#FFFFFF!important;background:#1A3A5C;border-radius:9px;padding:6px 9px}
div[role="radiogroup"] label p {color:#FFFFFF!important;font-weight:650}
div[role="radiogroup"] label:has(input:checked) {background:#147D78;border:1px solid #38D6AB}
.segment {display:inline-block;background:#159A79;border-radius:5px;height:23px;flex:1}
.segment-loss {background:#C2CBD5}
@media(max-width:480px){.block-container{padding-left:.7rem;padding-right:.7rem}.dq-header-grid{grid-template-columns:1.15fr 1fr;gap:9px}.dq-header-grid>div:last-child{grid-column:1/-1}.dq-brand{font-size:25px}.dq-company-grid{grid-template-columns:1fr 1.6fr;gap:10px}.dq-ticker{font-size:43px}.dq-name{font-size:20px}.dq-number{font-size:34px}.dq-metric{padding:11px}}
</style>
""", unsafe_allow_html=True)

payload, records = load_public_data()
if "stock_index" not in st.session_state:
    st.session_state.stock_index = 0
if "section" not in st.session_state:
    st.session_state.section = "Overview"


def change_stock(delta):
    st.session_state.stock_index = (st.session_state.stock_index + delta) % len(TICKERS)
    st.session_state.section = "Overview"


idx = st.session_state.stock_index
ticker = TICKERS[idx]
record = records[ticker]
info = COMPANIES[ticker]
wins, cycles, losses = (record.get(k) for k in ("wins", "completedCycles", "losses"))
valid_counts = (
    all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in (wins, cycles, losses))
    and wins + losses == cycles
)
score = f"{wins}/{cycles}" if valid_counts else "N/A"

# Header and stock identity: approved Launch 2 presentation.
st.markdown('<div id="dooliniq-top"></div>', unsafe_allow_html=True)
header = (
    '<div class="dq-header"><div class="dq-header-grid">'
    '<div><div class="dq-brand">DoolinIQ</div><div class="dq-tagline">See what actually worked.</div>'
    '<div class="dq-small">5 free stocks. Real historical wins. No hype.</div></div>'
    '<div><div class="dq-tagline">STOCKS</div><div class="dq-small">Discover more. Understand more.</div>'
    '<span class="dq-free">FREE FOREVER</span></div>'
    f'<div><div class="dq-small">DON&#39;S STARTER FIVE</div><div class="dq-stock">{idx + 1} of 5</div></div>'
    '</div></div>'
)
st.markdown(header, unsafe_allow_html=True)
identity = (
    '<div class="dq-company"><div class="dq-company-grid">'
    f'<div><div class="dq-ticker">{escape(ticker)}</div><div class="dq-small">{escape(info["theme"])}</div></div>'
    f'<div><div class="dq-name">{escape(info["name"])}</div><div class="dq-small">{escape(info["definition"])}</div></div>'
    '</div></div>'
)
st.markdown(identity, unsafe_allow_html=True)
metric_wins = str(wins) if valid_counts else "N/A"
metric_explanation = f"{wins} wins out of {cycles} completed cycles" if valid_counts else "Historical classification unavailable"
metrics_html = (
    '<div class="dq-metrics">'
    f'<div class="dq-metric"><div class="dq-number">{escape(metric_wins)}</div><div class="dq-label">Historical wins</div><div class="dq-small">Recorded classifications</div></div>'
    f'<div class="dq-metric"><div class="dq-number">{escape(score)}</div><div class="dq-label">Completed buy/sell cycles</div><div class="dq-small">{escape(metric_explanation)}</div></div>'
    '</div><div class="dq-trust">From approved historical records only. Not a forecast or guarantee.</div>'
)
st.markdown(metrics_html, unsafe_allow_html=True)

# Optional manually approved observations, not a live quote feed.
# The optional JSON file must be sanitized and never contain brokerage/private data.
PULSE_FILE = Path(__file__).resolve().parent / "PublicData" / "DoolinIQ_Market_Pulse.json"
def load_pulse():
    if not PULSE_FILE.is_file():
        return {}
    try:
        data = json.loads(PULSE_FILE.read_text(encoding="utf-8"))
        items = data.get("observations", [])
        if not isinstance(items, list):
            return {}
        now = datetime.now(timezone.utc)
        valid = {}
        for item in items:
            if not isinstance(item, dict) or item.get("ticker") not in TICKERS:
                continue
            change = number(item.get("changePercent"))
            source = item.get("source")
            observed = item.get("observedAtUtc")
            expires = item.get("expiresAtUtc")
            if change is None or not all(isinstance(v, str) and v.strip() for v in (source, observed, expires)):
                continue
            try:
                observation_time = datetime.fromisoformat(observed.replace("Z", "+00:00"))
                expiration_time = datetime.fromisoformat(expires.replace("Z", "+00:00"))
                if observation_time.tzinfo is None or expiration_time.tzinfo is None:
                    continue
                if not observation_time <= now < expiration_time:
                    continue
            except ValueError:
                continue
            valid[item["ticker"]] = {"change": change, "source": source, "observed": observed, "expires": expires}
        return valid
    except (OSError, ValueError):
        return {}

pulses = load_pulse()
up = sum(1 for x in pulses.values() if x["change"] > 0)
down = sum(1 for x in pulses.values() if x["change"] < 0)
flat = sum(1 for x in pulses.values() if x["change"] == 0)
if pulses:
    pulse_body = (
        '<div class="dq-pulse-grid">'
        f'<div class="dq-pulse-stat"><div class="dq-pulse-num">{up}</div><div class="dq-pulse-label">Moving up</div></div>'
        f'<div class="dq-pulse-stat"><div class="dq-pulse-num">{down}</div><div class="dq-pulse-label">Moving down</div></div>'
        f'<div class="dq-pulse-stat"><div class="dq-pulse-num">{flat}</div><div class="dq-pulse-label">Unchanged</div></div>'
        '</div>'
    )
else:
    pulse_body = '<div class="dq-small">Market Pulse: Quiet right now. No current observations.</div>'
stock_pulse = pulses.get(ticker)
if stock_pulse:
    change = stock_pulse["change"]
    movement = "Up" if change > 0 else "Down" if change < 0 else "Unchanged"
    stock_line = (f'<div class="dq-small">{escape(ticker)}: {movement} {change:+.2f}% | '
                  f'Observed {escape(stock_pulse["observed"])} | Source: {escape(stock_pulse["source"])} | '
                  f'Expires {escape(stock_pulse["expires"])}</div>')
else:
    stock_line = f'<div class="dq-small">{escape(ticker)}: Quiet right now</div>'
pulse_html = (
    '<div class="dq-pulse"><div class="dq-tagline">MARKET PULSE</div>'
    '<div class="dq-small">What&#39;s moving today? Manually published observations among the Free Five.</div>'
    + pulse_body + '<div class="dq-pulse-foot"><b>Building toward a 500-stock watchlist</b><div>Free explores 5. Core unlocks 25. Future tiers expand coverage.</div></div>'
    + stock_line + '</div>'
)
st.markdown(pulse_html, unsafe_allow_html=True)
st.caption("Prices can change quickly. Observations are not live quotes or trading advice.")

previous, progress, next_stock = st.columns([2, 1, 2])
with previous:
    st.button("Previous", on_click=change_stock, args=(-1,), use_container_width=True)
with progress:
    st.markdown(f"**{idx + 1} of 5**")
with next_stock:
    st.button("Next", on_click=change_stock, args=(1,), use_container_width=True)

st.radio("Explore this stock", ("Overview", "Research", "History", "Risks"), key="section", horizontal=True)
section = st.session_state.section

if section == "Overview":
    st.subheader(f"{ticker} Overview")
    with st.container(border=True):
        st.markdown("**What does this company do?**")
        st.write(info["definition"])
    with st.container(border=True):
        st.markdown(f"**Why {ticker}?**")
        st.write(info["rationale"])
    st.markdown("#### What matters next?")
    for title, outcome in info["watch"]:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(outcome)
    st.caption(f"Average holding period: {days(record.get('averageHoldingDays'))}")

elif section == "Research":
    st.subheader("Research")
    st.caption("THE FIVE-SECOND TAKE")
    st.markdown(f"### {info['definition']}")
    st.markdown("#### Three things worth watching")
    for title, outcome in info["watch"]:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(outcome)
    with st.expander(f"Go deeper: How to evaluate {ticker}"):
        st.write(info["research"])
        st.markdown("**Research context**")
        st.write(record.get("whyResearch") or "Consult verified company disclosures and market developments.")
        st.caption("Research priorities do not establish that a new development has occurred.")

    # Public preview only; paid reports require server-side authorization.
    core_preview = (
        '<div class="dq-core"><div class="dq-core-kicker">DOOLINIQ CORE EXCLUSIVE</div>'
        '<div class="dq-core-title">Full Research Report</div>'
        '<p class="dq-core-copy">Company-specific fundamentals, financial context, competition and historical interpretation.</p>'
        '<div class="dq-core-kicker">INCLUDED IN CORE</div>'
        '<div class="dq-core-copy">01 - Business fundamentals | 02 - Financial performance | 03 - Competitive position | '
        '04 - Historical trading analysis | 05 - What matters next</div>'
        '<p class="dq-core-copy">25 STOCKS - EXTENDED RESEARCH</p></div>'
    )
    st.markdown(core_preview, unsafe_allow_html=True)
    st.caption("Full Research Reports require verified DoolinIQ Core subscriber access.")

elif section == "History":
    st.subheader("Historical record")
    a, b, c = st.columns(3)
    a.metric("Cycles", str(cycles) if valid_counts else "N/A")
    b.metric("Wins", str(wins) if valid_counts else "N/A")
    c.metric("Losses", str(losses) if valid_counts else "N/A")
    if valid_counts and cycles > 0:
        # Segment counts reflect aggregate classifications, not individual trade returns.
        segments = ''.join('<span class="segment"></span>' for _ in range(wins))
        segments += ''.join('<span class="segment segment-loss"></span>' for _ in range(losses))
        st.markdown('<div style="display:flex;gap:5px">' + segments + '</div>', unsafe_allow_html=True)
        st.caption("Each segment represents one recorded classification, not a percentage return.")
    st.markdown('<div class="trust">From approved historical records only. Not a forecast or guarantee.</div>', unsafe_allow_html=True)
    x, y = st.columns(2)
    x.metric("Average holding period", days(record.get("averageHoldingDays")))
    y.metric("Net realized P/L", money(record.get("netRealizedProfitLoss")))
    with st.container(border=True):
        st.markdown("**What this history shows**")
        st.write(info["lesson"])
    with st.expander("Understand the numbers"):
        st.write("These are historical aggregate figures. Individual trade entries, exits and per-cycle percentage returns are not included in the approved public summary.")

else:
    st.subheader("What could go wrong?")
    for title, explanation in info["risks"]:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(explanation)
    st.markdown("#### What to monitor")
    for title, _ in info["watch"]:
        st.markdown(f"- {title}")
    st.markdown('<div class="trust">Historical wins do not remove investment risk.</div>', unsafe_allow_html=True)

st.divider()
st.caption("Historical educational research only. No live market prices, personalized investment advice, brokerage access, or trading capability.")
st.markdown('[Back to top](#dooliniq-top)')
st.caption("DoolinIQ Free · Launch 2 sandbox prototype")

# Stripe sandbox purchase test only. Checkout success does not grant Core access.
st.divider()
st.subheader("Upgrade to DoolinIQ Core")
st.write("Explore 25 research stocks, including the five permanent Free Forever selections.")
monthly_col, annual_col = st.columns(2)
with monthly_col:
    st.metric("Monthly", "$0.99")
    monthly_clicked = st.button("Choose Monthly", key="v2_monthly", use_container_width=True)
with annual_col:
    st.metric("Annual", "$9.99")
    st.caption("Save approximately 16%")
    annual_clicked = st.button("Choose Annual", key="v2_annual", use_container_width=True)

if monthly_clicked or annual_clicked:
    # Clear the prior session link before requesting another price.
    st.session_state.pop("core_checkout_url", None)
    selected_price = CORE_MONTHLY_PRICE_ID if monthly_clicked else CORE_ANNUAL_PRICE_ID
    try:
        checkout_url = create_checkout(selected_price)
        if checkout_url:
            st.session_state["core_checkout_url"] = checkout_url
        else:
            st.warning("Stripe sandbox credentials are not configured.")
    except stripe.error.StripeError:
        st.error("Unable to start Stripe test Checkout.")

if st.session_state.get("core_checkout_url"):
    st.link_button("Continue to secure Stripe Checkout", st.session_state["core_checkout_url"], use_container_width=True)
st.caption("Sandbox testing only. No live payments or paid research access are enabled.")
