from __future__ import annotations

import json
import math
from html import escape
from pathlib import Path

import streamlit as st
import os
import stripe
CORE_MONTHLY_PRICE_ID = "price_1Uqw8SFHAtbDFK1GtRUsBzek"
CORE_ANNUAL_PRICE_ID = "price_1UqwIRFHAtbDFK1GJhMOag3x"
stripe.api_key = os.getenv("STRIPE_SECRET_KEY", "")
def create_checkout(price_id):
    if not stripe.api_key.startswith("sk_test_"):
        return None

    if price_id not in (CORE_MONTHLY_PRICE_ID, CORE_ANNUAL_PRICE_ID):
        return None

    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url="http://localhost:8507/?checkout=success",
        cancel_url="http://localhost:8507/?checkout=cancel",
    )
    return session.url
# DoolinIQ second-launch presentation prototype.
# Public educational data only. No payments or brokerage connections.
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
.block-container {max-width:690px; padding-top:1rem; padding-bottom:2rem}
.hero {background:linear-gradient(135deg,#102B4B,#145B82);color:#fff;border-radius:22px;padding:22px;margin:10px 0}
.hero .ticker {font-size:clamp(42px,10vw,66px);font-weight:900;line-height:1.05}
.hero .company {font-size:20px;font-weight:700;margin-top:7px}
.hero .theme {color:#C4ECF7;font-size:14px;margin-top:4px}
.hero .score {font-size:48px;font-weight:900;margin-top:12px}
.hero .explain {font-size:13px;color:#E5F4F9}
.trust {border:2px solid #4B8DA8;border-radius:12px;padding:12px;font-weight:750;margin:12px 0}
.pulse {font-size:13px;color:#8492A6;padding:4px 2px}
.segment {display:inline-block;background:#159A79;border-radius:5px;height:23px;flex:1}
.segment-loss {background:#C2CBD5}
@media(max-width:480px){.block-container{padding-left:.75rem;padding-right:.75rem}.hero{padding:18px}}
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

st.markdown('<div id="dooliniq-top"></div>', unsafe_allow_html=True)
st.caption(f"DOOLINIQ · FREE FOREVER · STOCK {idx + 1} OF 5")
st.markdown(
    '<div class="hero"><div class="ticker">' + escape(ticker)
    + '</div><div class="company">' + escape(info["name"])
    + '</div><div class="theme">' + escape(info["theme"])
    + '</div><div class="score">' + escape(score)
    + '</div><div class="explain">Historical wins / completed cycles</div>'
    + '<div class="explain">Recorded classifications only. Not a forecast.</div></div>',
    unsafe_allow_html=True,
)

# No dynamic observations are shown until a verified, expiring public feed is approved.
st.markdown('<div class="pulse">Market Pulse · none active</div>', unsafe_allow_html=True)
previous, progress, next_stock = st.columns([2, 1, 2])
with previous:
    st.button("← Previous", on_click=change_stock, args=(-1,), use_container_width=True)
with progress:
    st.caption(f"{idx + 1} of 5")
with next_stock:
    st.button("Next →", on_click=change_stock, args=(1,), use_container_width=True)

st.radio("Explore this stock", ("Overview", "Research", "History", "Risks"), key="section", horizontal=True)
section = st.session_state.section

if section == "Overview":
    st.subheader("At a glance")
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
st.markdown('[↑ Back to top](#dooliniq-top)')
st.caption("DoolinIQ Free · Second-launch presentation prototype · No subscription purchasing")
# ============================================================
# DOOLINIQ CORE - STRIPE SANDBOX SUBSCRIPTIONS
# ============================================================

st.divider()
st.subheader("Upgrade to DoolinIQ Core")

st.write(
    "Explore 25 research stocks, including the five "
    "permanent Free Forever selections."
)

monthly_col, annual_col = st.columns(2)

with monthly_col:
    st.metric("Monthly", "$0.99")
    monthly_clicked = st.button(
        "Choose Monthly",
        key="v2_monthly",
        use_container_width=True,
    )

with annual_col:
    st.metric("Annual", "$9.99")
    st.caption("Save approximately 16%")
    annual_clicked = st.button(
        "Choose Annual",
        key="v2_annual",
        use_container_width=True,
    )

if monthly_clicked or annual_clicked:
    selected_price = (
        CORE_MONTHLY_PRICE_ID
        if monthly_clicked
        else CORE_ANNUAL_PRICE_ID
    )

    try:
        checkout_url = create_checkout(selected_price)

        if checkout_url:
            st.session_state["core_checkout_url"] = checkout_url
        else:
            st.warning(
                "Stripe sandbox credentials are not configured."
            )

    except stripe.error.StripeError:
        st.error("Unable to start Stripe test Checkout.")

if st.session_state.get("core_checkout_url"):
    st.link_button(
        "Continue to secure Stripe Checkout",
        st.session_state["core_checkout_url"],
        use_container_width=True,
    )

st.caption(
    "Sandbox testing only. No live payments or paid "
    "research access are enabled."
)