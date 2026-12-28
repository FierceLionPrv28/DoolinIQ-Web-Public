from __future__ import annotations

import json
import math
import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import streamlit as st
import stripe
import DoolinIQ_CoreAuth as core_auth

# DoolinIQ Launch 2. Public educational snapshot; Stripe TEST mode only.
# Does not connect to a brokerage or grant paid access.
CORE_MONTHLY_PRICE_ID = "price_1Uqw8SFHAtbDFK1GtRUsBzek"
CORE_ANNUAL_PRICE_ID = "price_1UqwIRFHAtbDFK1GJhMOag3x"
TICKERS = ("SOUN", "F", "NG", "ESRT", "EVCM")
ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "PublicData" / "DoolinIQ_Free_Public.json"
PULSE_FILE = ROOT / "PublicData" / "DoolinIQ_Market_Pulse.json"

COMPANIES = {
    "SOUN": {
        "name": "SoundHound AI", "theme": "Artificial Intelligence · Voice AI",
        "definition": "Voice AI that helps businesses answer questions, serve customers and automate tasks.",
        "rationale": "Voice AI company with a recorded history of completed trading cycles.",
        "watch": [("Adoption", "Enterprise adoption of voice and AI-agent products"), ("Growth", "Revenue growth and improving operating economics"), ("Profitability", "Progress toward sustainable earnings and cash flow")],
        "research": "SoundHound develops conversational AI products for businesses, including customer-service and voice interfaces. Watch whether deployments turn into durable revenue, whether customer concentration changes, and whether operating costs grow more slowly than sales. Its competitive position and profitability remain important uncertainties.",
        "risks": [("Competition", "Other AI providers compete for customers."), ("Operating losses", "Growth may not translate into profits."), ("Customer concentration", "Large relationships can affect revenue."), ("Valuation", "Market expectations can shift quickly.")],
        "lesson": "Recorded winning cycles do not predict the next cycle.",
    },
    "F": {
        "name": "Ford Motor Company", "theme": "Automotive · Hybrids · EVs",
        "definition": "Builds trucks, SUVs and commercial vehicles while developing hybrids and EVs.",
        "rationale": "An established automaker with recorded historical trading cycles.",
        "watch": [("Ford Pro", "Truck and commercial-vehicle strength"), ("EV economics", "Progress on vehicle costs and profitability"), ("Cash flow", "Free cash flow, debt and dividend sustainability")],
        "research": "Ford's trucks and commercial-vehicle operations are important parts of its business. Evaluate demand, pricing, warranty and manufacturing costs, and the balance between established vehicles, hybrids and EV investment. Review cash flow and financing obligations rather than relying on vehicle sales alone.",
        "risks": [("Demand", "Vehicle sales may slow."), ("Costs", "Manufacturing and warranty expenses can pressure margins."), ("EV investment", "Returns may take time."), ("Pricing", "Competition can reduce selling prices.")],
        "lesson": "Trading outcomes and automotive operating performance are different measures.",
    },
    "NG": {
        "name": "NOVAGOLD", "theme": "Precious Metals · Gold Development",
        "definition": "A gold-development company whose outlook depends on project milestones and financing.",
        "rationale": "Gold-development exposure with recorded historical trading cycles.",
        "watch": [("Project progress", "Development and permitting milestones"), ("Financing", "Capital required to advance projects"), ("Gold economics", "Gold prices and estimated development costs")],
        "research": "NOVAGOLD's investment case depends heavily on project execution, financing and long-term gold economics. Development-stage projects can require substantial capital before producing revenue. Track verified project milestones and updated cost assumptions rather than treating changes in gold prices as the only driver.",
        "risks": [("Delays", "Development schedules can change."), ("Funding", "Additional financing may be necessary."), ("Gold prices", "Commodity prices affect economics."), ("Execution", "Project completion is not assured.")],
        "lesson": "Consider historical trading cycles alongside development and commodity uncertainty.",
    },
    "ESRT": {
        "name": "Empire State Realty Trust", "theme": "Commercial Real Estate · REIT",
        "definition": "Owns and operates real estate, with performance influenced by leasing and financing.",
        "rationale": "Commercial real estate exposure with recorded historical trading cycles.",
        "watch": [("Occupancy", "Leasing activity and occupied space"), ("Rental income", "Rent collections and property operating performance"), ("Debt costs", "Interest expense and refinancing terms")],
        "research": "For a real estate investment trust, monitor occupancy, rent trends, operating expenses, capital spending and debt maturities. Property values and financing costs can change even when rental revenue looks stable. Historical stock trades do not directly measure property performance.",
        "risks": [("Vacancies", "Empty space reduces income."), ("Rates", "Borrowing costs can rise."), ("Leasing", "Tenant demand may weaken."), ("Refinancing", "Debt maturities create uncertainty.")],
        "lesson": "Historical stock returns are not the same as underlying property results.",
    },
    "EVCM": {
        "name": "EverCommerce", "theme": "Software · Service Businesses",
        "definition": "Provides software and business tools to service-oriented companies.",
        "rationale": "A software company with recorded historical trading cycles.",
        "watch": [("Recurring revenue", "Subscription revenue stability"), ("Retention", "Customer renewals and product adoption"), ("Cash flow", "Conversion of revenue into operating cash")],
        "research": "EverCommerce supplies software tools to service-oriented businesses. Evaluate recurring revenue quality, customer retention, sales efficiency, operating cash flow and debt. Subscription growth can be attractive, but it does not by itself establish profitability or investment value.",
        "risks": [("Churn", "Customers may leave."), ("Competition", "Other software vendors can win accounts."), ("Debt", "Financing obligations can constrain operations."), ("Margins", "Revenue growth may not become earnings.")],
        "lesson": "Historical trading classifications do not establish future financial performance.",
    },
}


CORE_ADDITIONS = ('PLAY', 'FLO', 'BLDP', 'BB', 'LUMN', 'TSLA', 'SNAP', 'AMC', 'SPCX', 'AMZN', 'COTY', 'COUR', 'CXM', 'LZ', 'SMR', 'UPS', 'WOOF', 'ZIP', 'DJT', 'BCNWF')
# Only public catalog identifiers are embedded in this public application.
CORE_NAMES = {'PLAY': 'Dave & Buster’s', 'FLO': 'Flowers Foods', 'BLDP': 'Ballard Power', 'BB': 'BlackBerry', 'LUMN': 'Lumen Technologies', 'TSLA': 'Tesla', 'SNAP': 'Snap', 'AMC': 'AMC Entertainment', 'SPCX': 'SpaceX (identity unverified)', 'AMZN': 'Amazon', 'COTY': 'Coty', 'COUR': 'Coursera', 'CXM': 'Sprinklr', 'LZ': 'LegalZoom', 'SMR': 'NuScale Power', 'UPS': 'UPS', 'WOOF': 'Petco', 'ZIP': 'ZipRecruiter', 'DJT': 'Trump Media & Technology Group', 'BCNWF': 'Bitcoin Well'}
PRIVATE_CORE_FILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "DoolinIQ" / "PrivateResearch" / "DoolinIQ_Core20_Private_Research.json"


def load_private_core():
    """Call only AFTER checking the current user's server-side entitlement."""
    try:
        payload = json.loads(PRIVATE_CORE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    data = payload.get("records") if isinstance(payload, dict) else None
    if not isinstance(data, dict) or set(data) != set(CORE_ADDITIONS):
        return {}
    if not all(isinstance(v, dict) and all(isinstance(v.get(k), str) for k in
               ("name", "theme", "business", "direction", "risks")) for v in data.values()):
        return {}
    return data


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    n = float(value)
    return n if math.isfinite(n) else None


def money(value):
    n = number(value)
    return "N/A" if n is None else f"{'-' if n < 0 else ''}${abs(n):,.2f}"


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
    return records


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
            source, observed, expires = (item.get(k) for k in ("source", "observedAtUtc", "expiresAtUtc"))
            if change is None or not all(isinstance(v, str) and v.strip() for v in (source, observed, expires)):
                continue
            try:
                start = datetime.fromisoformat(observed.replace("Z", "+00:00"))
                end = datetime.fromisoformat(expires.replace("Z", "+00:00"))
                if start.tzinfo is None or end.tzinfo is None or not start <= now < end:
                    continue
            except ValueError:
                continue
            valid[item["ticker"]] = {"change": change, "source": source, "observed": observed, "expires": expires}
        return valid
    except (OSError, ValueError):
        return {}


def create_checkout(price_id):
    key = os.getenv("STRIPE_SECRET_KEY", "") or st.secrets.get("STRIPE_SECRET_KEY", "")
    if not key.startswith("sk_test_") or price_id not in (CORE_MONTHLY_PRICE_ID, CORE_ANNUAL_PRICE_ID):
        return None
    stripe.api_key = key
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url="http://localhost:8507/?checkout=success",
        cancel_url="http://localhost:8507/?checkout=cancel",
    )
    return session.url


def panel(kicker, headline, body, kind="blue"):
    st.markdown(
        f'<div class="dq-panel dq-{kind}"><div class="dq-kicker">{escape(kicker)}</div>'
        f'<div class="dq-headline">{escape(headline)}</div><div class="dq-body">{escape(body)}</div></div>',
        unsafe_allow_html=True,
    )


def watch_cards(items):
    colors = ("mint", "blue", "green")
    for i, (title, description) in enumerate(items):
        panel(f"0{i+1} · WORTH WATCHING", title, description, colors[i % 3])


st.set_page_config(page_title="DoolinIQ Free | Launch 2", page_icon="📱", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""
<style>
.block-container {max-width:780px;padding-top:1rem;padding-bottom:2rem}
.stApp {background:#0A1628;color:#B7E9E4}
.dq-panel {border-radius:18px;padding:18px 20px;margin:12px 0;border:1px solid #427C83;overflow-wrap:anywhere}
.dq-blue {background:#C9EBF5;border-color:#9ED6E5}
.dq-blue .dq-kicker,.dq-blue .dq-headline {color:#155D47}
.dq-blue .dq-body {color:#194F62}
.dq-mint {background:#D4F2E4;border-color:#9BDBC3}
.dq-mint .dq-kicker,.dq-mint .dq-headline {color:#15543F}
.dq-mint .dq-body {color:#245C62}
.dq-green {background:#15513F;border-color:#3B997C}
.dq-green .dq-kicker {color:#A9EFD2}
.dq-green .dq-headline {color:#D3F8E8}
.dq-green .dq-body {color:#B9E6F3}
.dq-navy {background:#142E48;border-color:#31778A}
.dq-navy .dq-kicker {color:#8CEAD1}
.dq-navy .dq-headline {color:#AEE9F7}
.dq-navy .dq-body {color:#B9EACF}
.dq-kicker {font-size:12px;font-weight:850;letter-spacing:1.1px;text-transform:uppercase}
.dq-headline {font-size:clamp(22px,5vw,29px);font-weight:900;line-height:1.2;margin:8px 0}
.dq-body {font-size:16px;font-weight:550;line-height:1.5}
.dq-brand {background:linear-gradient(125deg,#102B4B,#15543F);border-radius:18px;padding:20px;margin-bottom:12px}
.dq-logo {font-size:32px;font-weight:900;color:#B6F5D7}
.dq-brandline {font-size:19px;font-weight:800;color:#9ADFF5}
.dq-brandnote {color:#B7E9CF;font-size:14px}
.dq-stockline {font-size:clamp(25px,6vw,34px);font-weight:900;color:#9CE9CF}
.dq-progress {color:#B2EAF7;font-size:18px;font-weight:850}
.dq-metrics {display:grid;grid-template-columns:1fr 1fr;gap:10px}
.dq-metric {background:#164E40;border-radius:15px;padding:15px;border-top:4px solid #8AE8CB}
.dq-number {font-size:clamp(29px,7vw,42px);font-weight:900;color:#C8F4E1}
.dq-label {font-size:13px;color:#A5DFF2;font-weight:800}
.dq-pulse {background:#14324A;border-radius:18px;padding:18px;margin:12px 0}
.dq-pulse-move {font-size:clamp(24px,6vw,32px);font-weight:900;color:#A5F0D3}
.dq-pulse-meta {font-size:12px;color:#B1DCE8;overflow-wrap:anywhere}
.dq-hint {color:#A5DDEB;font-size:13px}
div[role="radiogroup"] {background:#14324A;border-radius:14px;padding:8px}
div[role="radiogroup"] label {background:#1A4A5C;border-radius:9px;padding:7px}
div[role="radiogroup"] label p {color:#C3F4DF!important;font-weight:800}
div[role="radiogroup"] label:has(input:checked) {background:#176C56;border:1px solid #83E5C6}
.stButton button {background:#176C56!important;color:#D9FAED!important;border:1px solid #7BDDBF!important;font-weight:800!important}
.stButton button:hover {background:#23836B!important}
[data-testid="stMetricValue"] {color:#B4EFD3}
[data-testid="stMetricLabel"] {color:#A7DDF0}
[data-testid="stExpander"] {background:#153B50;border:1px solid #4B988B;border-radius:12px}
[data-testid="stExpander"] summary {color:#A9F0D1;font-weight:800}
@media(max-width:480px){.block-container{padding-left:.7rem;padding-right:.7rem}.dq-panel{padding:14px}.dq-brand{padding:16px}}
</style>
""", unsafe_allow_html=True)

records = load_public_data()
if "stock_index" not in st.session_state:
    st.session_state.stock_index = 0
if "section" not in st.session_state:
    st.session_state.section = "Overview"


def change_stock(delta):
    st.session_state.stock_index = (st.session_state.stock_index + delta) % len(TICKERS)
    st.session_state.section = "Overview"


idx = st.session_state.stock_index
if not isinstance(idx, int) or not 0 <= idx < len(TICKERS):
    idx = 0
    st.session_state.stock_index = 0
ticker = TICKERS[idx]
record = records[ticker]
info = COMPANIES[ticker]
wins, cycles, losses = (record.get(k) for k in ("wins", "completedCycles", "losses"))
valid_counts = (all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in (wins, cycles, losses)) and wins + losses == cycles)
score = f"{wins}/{cycles}" if valid_counts else "N/A"

st.markdown('<div id="dooliniq-top"></div>', unsafe_allow_html=True)
st.markdown(
    '<div class="dq-brand"><div class="dq-logo">DoolinIQ</div>'
    '<div class="dq-brandline">See what actually worked.</div>'
    '<div class="dq-brandnote">Five Free Forever stocks · Historical research · No hype</div>'
    f'<div class="dq-progress">DON\'S STARTER FIVE · {idx+1}/5</div></div>',
    unsafe_allow_html=True,
)
panel(f"STOCK {idx+1} OF 5 · {info['theme']}", f"{ticker} · {info['name']}", info["definition"], "navy")
st.markdown(
    '<div class="dq-metrics">'
    f'<div class="dq-metric"><div class="dq-number">{wins if valid_counts else "N/A"}</div><div class="dq-label">Historical wins</div></div>'
    f'<div class="dq-metric"><div class="dq-number">{escape(score)}</div><div class="dq-label">Wins / completed cycles</div></div></div>',
    unsafe_allow_html=True,
)
st.caption("From approved historical records only. Not a forecast or guarantee.")

pulses = load_pulse()
stock_pulse = pulses.get(ticker)
if stock_pulse:
    change = stock_pulse["change"]
    movement = "Up" if change > 0 else "Down" if change < 0 else "Unchanged"
    movement_line = f"{ticker}: {movement} {abs(change):.2f}%"
    pulse_meta = f"Manual observation · {stock_pulse['observed']} · Source: {stock_pulse['source']} · Expires: {stock_pulse['expires']}"
else:
    movement_line = f"{ticker}: Quiet right now"
    pulse_meta = "No current approved observation. Not a live quote feed."
st.markdown(
    '<div class="dq-pulse"><div class="dq-kicker" style="color:#9CEBD2">MARKET PULSE</div>'
    f'<div class="dq-pulse-move">{escape(movement_line)}</div>'
    f'<div class="dq-pulse-meta">{escape(pulse_meta)}</div>'
    '<div class="dq-hint">Free tracks 5 · Core plans 25 · Long-term goal: 500</div></div>',
    unsafe_allow_html=True,
)
previous, progress, next_stock = st.columns([2, 1, 2])
with previous:
    st.button("◀ Previous", key="nav_previous", on_click=change_stock, args=(-1,), use_container_width=True)
with progress:
    st.markdown(f"**{idx+1}/5**")
with next_stock:
    st.button("Next ▶", key="nav_next", on_click=change_stock, args=(1,), use_container_width=True)

st.radio("Explore this stock", ("Overview", "Research", "Portfolio", "History", "Risks"), key="section", horizontal=True)
section = st.session_state.section

if section == "Overview":
    panel("THE FIVE-SECOND TAKE", info["name"], info["definition"], "blue")
    panel("WHY THIS STOCK?", "Historical context", info["rationale"], "green")
    st.subheader("Three things worth watching")
    watch_cards(info["watch"])
    st.caption(f"Average recorded holding period: {days(record.get('averageHoldingDays'))}")

elif section == "Research":
    panel("THE FIVE-SECOND TAKE", info["definition"], "Three things worth watching before going deeper.", "blue")
    watch_cards(info["watch"])
    with st.expander(f"Go deeper · {ticker}"):
        st.write(info["research"])
        st.markdown("**Additional historical research context**")
        st.write(record.get("whyResearch") or "Consult verified company disclosures and market developments.")
        st.caption("Evergreen educational context, not a claim about current developments.")
    panel("CORE INTELLIGENCE · SUBSCRIBERS", "Go beyond the headlines", "Business and competition · Financial health · Growth catalysts · Risks and warning signs · DoolinIQ bottom line", "green")
    st.info("Core Intelligence covers the 25-stock universe. Detailed private historical reports are not yet connected; subscriber access is checked below.")
    with st.expander("Questions Core Intelligence answers"):
        st.markdown("- What gives this company a competitive advantage, and can it last?")
        st.markdown("- Is growth translating into financial strength and cash flow?")
        st.markdown("- Which developments could change the investment case?")
        st.markdown("- What risks might investors be overlooking?")
        st.markdown("- What does the verified evidence suggest deserves closer attention?")
        st.caption("Answers and source-backed analysis are reserved for verified Core subscribers.")

elif section == "Portfolio":
    panel("YOUR PORTFOLIO AT A GLANCE", "$8.97", "Illustrative portfolio value · Not a connected brokerage account", "blue")
    panel("START SMALL · RESEARCH SMART", "Knowledge matters at every budget", "DoolinIQ welcomes investors with small starting balances and investors managing larger portfolios.", "green")
    st.subheader("Explore a position")
    panel(f"{ticker} · SAMPLE RESEARCH CARD", info["name"], info["definition"], "navy")
    with st.expander("How I watch mine, and what you can learn"):
        st.write("See how I organize my watchlist, evaluate historical trades and consider risks before making decisions. Use the approach as a research framework for your own choices, not as instructions to copy my trades.")
        st.caption("This is an illustrative educational example, not a live account or personalized recommendation.")
    st.caption("$8.97 is a fictional demonstration balance. No holdings or returns are implied.")

elif section == "History":
    panel("THE FIVE-SECOND TAKE", "What does the record show?", "Completed historical cycles and realized results, not predictions of future returns.", "blue")
    a, b, c = st.columns(3)
    a.metric("Cycles", str(cycles) if valid_counts else "N/A")
    b.metric("Wins", str(wins) if valid_counts else "N/A")
    c.metric("Losses", str(losses) if valid_counts else "N/A")
    if valid_counts and cycles > 0:
        st.progress(wins / cycles, text=f"{wins} wins of {cycles} completed cycles")
    panel("HISTORICAL CONTEXT", "What the numbers mean", info["lesson"], "green")
    x, y = st.columns(2)
    x.metric("Avg. holding period", days(record.get("averageHoldingDays")))
    y.metric("Net realized P/L", money(record.get("netRealizedProfitLoss")))
    with st.expander("Go deeper · Understand the numbers"):
        st.write("These figures summarize approved historical records. Individual trades, entry and exit prices, time-series quotes and per-cycle returns are not present in this public summary.")
        st.write("A 1-month, 3-month, 6-month or 1-year price chart will only be added when verified dated price data is available.")
    st.caption("Historical educational records only. Not a forecast or guarantee.")

else:
    panel("RISK CHECK", "What could go wrong?", "Historical wins do not remove investment risk.", "blue")
    for i, (title, explanation) in enumerate(info["risks"]):
        panel(f"RISK {i+1}", title, explanation, "green" if i % 2 else "navy")
    st.subheader("What to monitor")
    for title, _ in info["watch"]:
        st.markdown(f"- {title}")

st.divider()
st.caption("Educational research only · No live prices, personalized investment advice, brokerage access or trading capability.")
st.markdown("[Back to top](#dooliniq-top)")
st.caption("DoolinIQ Free · Launch 2 sandbox prototype")

st.divider()
panel("DOOLINIQ CORE", "Explore 25 research stocks", "Five Free Forever stocks remain available. Verified subscribers can open the Core research workspace; full historical reports are pending validation.", "navy")
monthly_col, annual_col = st.columns(2)
with monthly_col:
    st.metric("Monthly", "$0.99")
    monthly_clicked = st.button("Choose Monthly", key="v2_monthly", use_container_width=True)
with annual_col:
    st.metric("Annual", "$9.99")
    st.caption("Save approximately 16% vs. monthly")
    annual_clicked = st.button("Choose Annual", key="v2_annual", use_container_width=True)
if monthly_clicked or annual_clicked:
    st.session_state.pop("core_checkout_url", None)
    selected_price = CORE_MONTHLY_PRICE_ID if monthly_clicked else CORE_ANNUAL_PRICE_ID
    try:
        checkout_url = create_checkout(selected_price)
        if checkout_url:
            st.session_state["core_checkout_url"] = checkout_url
        else:
            st.warning("Stripe TEST credentials are not configured.")
    except stripe.error.StripeError:
        st.error("Unable to start Stripe test Checkout.")
if st.session_state.get("core_checkout_url"):
    st.link_button("Continue to secure Stripe TEST Checkout", st.session_state["core_checkout_url"], use_container_width=True)
st.caption("Sandbox only. Checkout success does not grant access. No live payments or paid research access are enabled.")

# Local sandbox authentication integration. Paid research is not shipped in this app.
st.divider()
panel("ALREADY SUBSCRIBED?", "Sign in to DoolinIQ Core", "Use your Stripe Checkout email to receive a one-time verification code.", "blue")
subscriber_email = st.text_input("Stripe subscription email", placeholder="you@example.com", key="core_subscriber_email").strip().lower()
if st.button("Send one-time verification code", key="core_send_code", use_container_width=True):
    try:
        if not subscriber_email:
            st.warning("Enter your subscription email first.")
        else:
            message = core_auth.send_code(subscriber_email, st.secrets["RESEND_API_KEY"])
            st.session_state["core_pending_email"] = subscriber_email
            st.info(message)
    except ValueError:
        st.error("Please enter a valid email address.")
    except (RuntimeError, KeyError, OSError):
        st.error("Verification temporarily unavailable. Your payment has not been changed.")
st.caption("Code expires after 10 minutes and can be used only once. Never share it.")
if st.session_state.get("core_pending_email"):
    with st.form("core_verify_form", clear_on_submit=True):
        entered_code = st.text_input("Six-digit email code", max_chars=6, type="password")
        verify_pressed = st.form_submit_button("Verify and open Core")
    if verify_pressed:
        try:
            token = core_auth.authenticate(st.session_state["core_pending_email"], entered_code,
                                           st.secrets["STRIPE_SECRET_KEY"])
            if token:
                st.session_state["core_session_token"] = token
                st.session_state.pop("core_pending_email", None)
                st.success("Verified. Your 15-minute Core session is active.")
                st.rerun()
            else:
                st.error("Verification failed or no eligible Stripe subscription was found. If you already paid, do not purchase again.")
        except (RuntimeError, KeyError, OSError, stripe.error.StripeError):
            st.error("Verification temporarily unavailable. Your payment has not been changed.")
panel("YOUR SUBSCRIPTION CONTINUES", "15-minute sign-in sessions", "After your session expires, request a new code at no extra charge while your subscription remains eligible.", "green")
current_token = st.session_state.get("core_session_token", "")
core_email = None
if current_token:
    try:
        core_email = core_auth.authorized_email(current_token, st.secrets["STRIPE_SECRET_KEY"])
    except (RuntimeError, KeyError, OSError, stripe.error.StripeError):
        st.error("Subscription verification temporarily unavailable. Core remains locked.")
    if not core_email:
        st.session_state.pop("core_session_token", None)
if core_email:
    panel("CORE ACCESS VERIFIED", "Welcome back!", "Your 15-minute local session is active. Core includes 25 stocks and expanded intelligence for the Free Five.", "mint")
    if st.button("Sign out of Core", key="core_sign_out"):
        core_auth.revoke_session(current_token)
        st.session_state.pop("core_session_token", None)
        st.rerun()
    st.info("The Core workspace below is available during your verified session. Detailed historical records await validated private storage.")
else:
    st.caption("Core is locked until email ownership and an eligible Stripe subscription are verified.")
with st.expander("Subscription not found?"):
    st.write("Check the email used at Stripe Checkout. Already paid? Don't purchase again until we've helped you.")
with st.expander("Verification temporarily unavailable?"):
    st.write("Your payment has not been changed. Please try again or contact support.")
st.markdown("**Customer support:** [DM @FierceLionPrv28 on X](https://x.com/FierceLionPrv28)")
st.caption("Never share verification codes or card details in DMs.")

# Recheck Stripe entitlement on each rerun before displaying protected material.
# This local prototype does not ship full paid workbook records.
if core_email:
    st.divider()
    st.subheader("Core Intelligence · Subscriber workspace")
    st.caption("25-stock membership: Free Five plus 20 additions. Editorial research baseline; unverified market facts are not current quotes.")
    core_selected = st.selectbox("Select a Core addition", CORE_ADDITIONS, key="core_protected_stock",
                                 format_func=lambda t: f"{t} · {CORE_NAMES[t]}")
    core_profiles = load_private_core()
    core_profile = core_profiles.get(core_selected)
    if not core_profile:
        st.warning("Private Core editorial research is not installed or is incomplete. Core remains protected; no data has been published.")
        st.stop()
    core_tab_overview, core_tab_research, core_tab_history, core_tab_risks = st.tabs(
        ["Overview", "Research", "History", "Risks"])
    with core_tab_overview:
        panel(core_selected, core_profile["name"], core_profile["business"], "blue")
        st.write("Direction to monitor:", core_profile["direction"])
    with core_tab_research:
        st.markdown("**Business and production**")
        st.write(core_profile["business"])
        st.markdown("**Mission, strategy and outlook: research summary**")
        st.write(core_profile["direction"])
        st.caption("Late-December-2026 editorial input; issuer claims, forecasts and listing status require independent verification.")
        st.info("Detailed source-verified paid research is not connected to protected storage yet.")
    with core_tab_history:
        if core_selected == "BCNWF":
            st.info("BCNWF is exempt from the two-winning-cycle eligibility rule.")
        else:
            st.warning("Two completed winning cycles have not been verified for this stock. No invented statistics are shown.")
        st.caption("Historical cycle totals will be displayed only from a verified approved snapshot.")
    with core_tab_risks:
        st.write(core_profile["risks"])
        if core_selected == "SPCX":
            st.warning("SPCX public ticker and exchange listing are not verified. Do not treat this as a confirmed tradeable security.")
    st.divider()
    st.subheader("Core · Free Five research")
    st.caption("The five Free Forever research cards remain available above without a subscription. Expanded source-verified Core reports are not yet connected.")
else:
    st.caption("The 20-stock research workspace is locked until email verification and eligible Stripe subscription are confirmed.")

st.divider()
st.subheader("Core Intelligence · Featured stock")
st.caption("A single public teaser. Core includes 25 stocks, with deeper research for the five Free Forever selections too.")
panel("CORE SPOTLIGHT · DJT", "Trump Media & Technology Group", "The headlines attract attention. What do the company's filings reveal about its business and financial outlook?", "blue")
with st.expander("Five questions worth asking about DJT"):
    st.markdown("- How does the company generate revenue, and what would make it sustainable?")
    st.markdown("- What do its latest filings reveal about cash, expenses and operating losses?")
    st.markdown("- Which announced ventures are operating businesses versus proposals?")
    st.markdown("- How could share issuance, ownership and market volatility affect investors?")
    st.markdown("- What evidence would strengthen or weaken the long-term investment case?")
    st.caption("Core Intelligence provides the researched answers after verified subscriber access is enabled.")
st.warning("LOCAL SANDBOX ONLY: Email verification and Stripe TEST subscription checks gate the editorial workspace. Production webhooks, persistent entitlements and protected detailed research delivery remain unfinished. Do not activate live payments.")

