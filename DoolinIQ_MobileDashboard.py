from __future__ import annotations

import json
import math
from html import escape
from pathlib import Path

import streamlit as st
import stripe
import os
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
CORE_MONTHLY_PRICE_ID = "price_1Uqw8SFHAtbDFK1GtRUsBzek"
CORE_ANNUAL_PRICE_ID = "price_1UqwIRFHAtbDFK1GJhMOag3x"
def create_checkout(price_id):
    if not stripe.api_key:
        st.error("Stripe sandbox credentials are not configured.")
        return None

    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": price_id, "quantity": 1}],
        success_url="https://dooliniq-free.streamlit.app/?checkout=success",
        cancel_url="https://dooliniq-free.streamlit.app/?checkout=cancel",
    )
    return session.url
# ============================================================
# DOOLINIQ FREE - MOBILE PROTOTYPE V1.6
# Five permanent selections.
# One dropdown per stock in Discover and History.
# Read-only validated Singularity snapshot consumer.
# ============================================================



STARTER_FIVE = ("SOUN", "F", "NG", "ESRT", "EVCM")
# ============================================================
# DOOLINIQ SUBSCRIPTION TIERS
# ============================================================

FREE_TICKERS = STARTER_FIVE

DISCOVER_20 = (
    "PLAY", "FLO", "BLDP", "BB", "LUMN",
    "TSLA", "SNAP", "AMC", "SPCX", "ARRY",
    "AMZN", "COTY", "COUR", "CXM", "LZ",
    "MPT", "SMR", "UPS", "WOOF", "ZIP",
)

DISCOVER_25 = FREE_TICKERS + DISCOVER_20

DISCOVER_MONTHLY_PRICE = 0.99

# Paid access remains disabled until subscription
# verification and server-side authorization exist.
DISCOVER_PAID_ACCESS_ENABLED = False
STARTER_THEMES = {
    "SOUN": "Artificial Intelligence",
    "F": "Electric Vehicles",
    "NG": "Precious Metals",
    "ESRT": "Home Improvement",
    "EVCM": "Software as a Service",
}

STOCK_INSIGHTS = {
    "SOUN": {
        "company": "SoundHound AI",
        "why": (
            "SoundHound develops conversational AI and voice "
            "technology for businesses. Its recorded trading "
            "cycles provide examples of historical profitable exits."
        ),
        "risk": (
            "Competition, operating losses, customer concentration, "
            "and changing AI valuations can affect the shares."
        ),
        "watch": (
            "Revenue growth, customer adoption, profitability, "
            "and updated price patterns."
        ),
        "learning": (
            "Repeated short-duration profitable trading cycles "
            "illustrate the historical strategy. They do not "
            "establish the likelihood of another winning trade."
        ),
    },
    "F": {
        "company": "Ford Motor Company",
        "why": (
            "Ford combines established automotive businesses "
            "with hybrid and electric vehicle development."
        ),
        "risk": (
            "Vehicle demand, manufacturing expenses, pricing "
            "pressure, and electric vehicle profitability."
        ),
        "watch": (
            "Vehicle deliveries, automotive margins, cash flow, "
            "and performance across Ford's business segments."
        ),
        "learning": (
            "Completed trading cycles can occur in established "
            "automakers, not just smaller technology companies."
        ),
    },
    "NG": {
        "company": "NOVAGOLD",
        "why": (
            "NOVAGOLD provides exposure to gold-resource "
            "development, a different research theme from "
            "technology and consumer companies."
        ),
        "risk": (
            "Project financing, development timelines, "
            "gold prices, and execution uncertainty."
        ),
        "watch": (
            "Project milestones, financing developments, "
            "and gold-market conditions."
        ),
        "learning": (
            "Historical trading cycles can be examined alongside "
            "commodity prices and resource-development risks."
        ),
    },
    "ESRT": {
        "company": "Empire State Realty Trust",
        "why": (
            "A real estate investment trust with exposure "
            "to commercial properties and rental income."
        ),
        "risk": (
            "Office leasing demand, occupancy, interest rates, "
            "property expenses, and refinancing."
        ),
        "watch": (
            "Occupancy, rental revenue, debt costs, "
            "and property operating performance."
        ),
        "learning": (
            "Short historical holding periods illustrate trading "
            "activity in a real estate company. Trading outcomes "
            "should be considered separately from property fundamentals."
        ),
    },
    "EVCM": {
        "company": "EverCommerce",
        "why": (
            "EverCommerce provides software and business-management "
            "solutions for service-oriented companies."
        ),
        "risk": (
            "Customer retention, competition, debt, operating "
            "margins, and profitability."
        ),
        "watch": (
            "Recurring revenue, customer trends, cash flow, "
            "and operating-margin developments."
        ),
        "learning": (
            "Completed trading cycles in a software business "
            "illustrate the difference between historical "
            "trading outcomes and company financial performance."
        ),
    },
}

REQUIRED_CHECKS = (
    "expectedWatchlistUniqueTickerCount",
    "noDuplicateGroups",
    "noUnmatchedRows",
    "noMissingTickers",
    "noFormulaCellsEmitted",
    "workbookUnchanged",
    "positionJoinComplete",
    "noOpenPositionOwnershipMismatches",
    "verifiedPositionCounts",
    "historicalCycleCountReconciled",
    "historicalWinsReconciled",
    "noHistoricalSummaryMismatches",
)


# ============================================================
# SNAPSHOT VALIDATION
# ============================================================


# ============================================================
# PUBLIC WEB DATA READER
# ============================================================

PUBLIC_DATA_FILE = (
    Path(__file__).resolve().parent
    / "PublicData"
    / "DoolinIQ_Free_Public.json"
)


def load_public_data():
    if not PUBLIC_DATA_FILE.is_file():
        return None, "Approved public data file not found."

    try:
        payload = json.loads(
            PUBLIC_DATA_FILE.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError):
        return None, "Unable to read approved public data."

    if not isinstance(payload, dict):
        return None, "Invalid public data format."

    records = payload.get("records")

    if not isinstance(records, list) or len(records) != 5:
        return None, "Public data must contain exactly five records."

    tickers = [
        record.get("ticker")
        for record in records
        if isinstance(record, dict)
    ]

    if len(tickers) != 5 or set(tickers) != set(STARTER_FIVE):
        return None, "Public data contains unexpected stocks."

    return payload, None
def adapt_public_record(item):
    return {
        "ticker": item.get("ticker"),
        "theme": item.get("primaryTheme"),
        "currentPrice": None,
        "maximumBuyPrice": None,
        "historicalSummary": {
            "completedCycles": item.get("completedCycles"),
            "wins": item.get("wins"),
            "losses": item.get("losses"),
            "winRate": item.get("winRate"),
            "averageHoldingDays": item.get("averageHoldingDays"),
            "totalRealizedProfitLoss": item.get("netRealizedProfitLoss"),
            "averageProfitPerCycle": None,
        },
    }
# ============================================================
# DISPLAY HELPERS
# ============================================================

def numeric(value):
    if isinstance(value, bool):
        return None

    if not isinstance(value, (int, float)):
        return None

    result = float(value)
    return result if math.isfinite(result) else None


def money(value):
    value = numeric(value)

    if value is None:
        return "N/A"

    if value < 0:
        return f"-${abs(value):,.2f}"

    return f"${value:,.2f}"


def display(value):
    if value is None or value == "":
        return "N/A"

    return str(value)


def history(record):
    result = record.get("historicalSummary")
    return result if isinstance(result, dict) else {}


def profit_loss(record):
    net = numeric(history(record).get("totalRealizedProfitLoss"))

    if net is None:
        return "N/A", "N/A"

    if net > 0:
        return f"+${net:,.2f}", "$0.00"

    if net < 0:
        return "$0.00", f"-${abs(net):,.2f}"

    return "$0.00", "$0.00"


def cycle_label(record):
    item = history(record)
    wins = item.get("wins")
    losses = item.get("losses")

    if wins is None or losses is None:
        return "Historical record unavailable"

    return f"{wins} wins / {losses} losses"


def holding_days(record):
    days = numeric(history(record).get("averageHoldingDays"))

    if days is None:
        return "N/A"

    return f"{days:.1f} days"


def price_status(record):
    current = numeric(record.get("currentPrice"))
    maximum = numeric(record.get("maximumBuyPrice"))

    if current is None or maximum is None or maximum <= 0:
        return "Price comparison unavailable"

    if current <= maximum:
        return "Below recorded buy ceiling"

    return "Above recorded buy ceiling"


def primary_theme(record):
    ticker = record.get("ticker")

    # Temporary approved display overrides for the Starter Five.
    # Remove when updated snapshot publication is established.
    return display(
        STARTER_THEMES.get(ticker, record.get("theme"))
    )


def insight_for(record):
    ticker = record.get("ticker")
    return STOCK_INSIGHTS.get(ticker, {})


def disclaimer():
    st.caption(
        "Historical results are educational, not predictions. "
        "Past performance does not guarantee future returns. "
        "DoolinIQ does not provide personalized investment advice. "
        "Investing involves risk, including loss of principal. DYOR."
    )


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="DoolinIQ Free",
    page_icon="📱",
    layout="centered",
    initial_sidebar_state="collapsed",
)


# ============================================================
# VISUAL DESIGN
# ============================================================

st.markdown(
    """
    <style>
    .block-container {
        max-width: 650px;
        padding-top: 1rem;
        padding-bottom: 3rem;
    }

    .brand-header {
        background: linear-gradient(135deg, #102B4B, #205A83);
        border-radius: 22px;
        padding: 26px 22px;
        margin-bottom: 16px;
    }

    .brand-title {
        color: #FFFFFF;
        font-size: 34px;
        font-weight: 800;
        letter-spacing: -1px;
    }

    .brand-subtitle {
        color: #C9ECF7;
        font-size: 15px;
        margin-top: 6px;
    }

    .free-pill {
        display: inline-block;
        margin-top: 14px;
        background: #38D6AB;
        color: #102B4B;
        padding: 5px 13px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 800;
    }

    .ticker-banner {
        background: linear-gradient(120deg, #102B4B, #164A70);
        color: #69E4F7;
        border-left: 5px solid #38D6AB;
        padding: 12px 16px;
        border-radius: 12px;
        font-size: 24px;
        font-weight: 800;
        margin: 6px 0 12px;
    }

    .starter-banner {
        background: linear-gradient(100deg, #087EAE, #32B5D4);
        color: #FFFFFF;
        padding: 16px 18px;
        border-radius: 15px;
        font-size: 21px;
        font-weight: 800;
        margin: 16px 0;
    }

    .profit-box {
        background: #C9F5DF;
        border: 1px solid #6ED9A6;
        border-radius: 13px;
        padding: 14px 12px;
        margin: 8px 0;
    }

    .loss-box {
        background: #FFFFFF;
        border: 1px solid #CBD5E1;
        border-radius: 13px;
        padding: 14px 12px;
        margin: 8px 0;
    }

    .result-label {
        color: #475569;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 0.6px;
    }

    .profit-number {
        color: #087A53;
        font-size: 21px;
        font-weight: 800;
    }

    .loss-number {
        color: #B42332;
        font-size: 21px;
        font-weight: 800;
    }

    .upgrade-banner {
        background: linear-gradient(
            120deg, #102B4B, #4932A8, #087EAE
        );
        color: #FFFFFF;
        border-radius: 22px;
        padding: 25px 20px;
        margin: 12px 0;
        border: 1px solid #6A7CE5;
    }

    .upgrade-kicker {
        color: #8AF2D1;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 1.2px;
    }

    .upgrade-title {
        color: #FFFFFF;
        font-size: 29px;
        font-weight: 900;
        margin-top: 8px;
    }

    .upgrade-text {
        color: #E7E8FF;
        font-size: 15px;
        line-height: 1.6;
        margin-top: 9px;
    }

    .upgrade-accent {
        display: inline-block;
        background: #38D6AB;
        color: #102B4B;
        border-radius: 12px;
        padding: 9px 14px;
        margin-top: 15px;
        font-size: 13px;
        font-weight: 800;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
    }

    .stTabs [data-baseweb="tab"] {
        padding: 8px;
        font-weight: 600;
    }

    div[data-testid="stMetricValue"] {
        font-size: 1.55rem;
    }

    @media (max-width: 480px) {
        .brand-title {
            font-size: 29px;
        }

        .block-container {
            padding-left: 0.7rem;
            padding-right: 0.7rem;
        }

        .profit-number, .loss-number {
            font-size: 17px;
        }

        .upgrade-title {
            font-size: 25px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# BRAND HEADER
# ============================================================

st.markdown(
    """
    <div class="brand-header">
        <div class="brand-title">DoolinIQ</div>
        <div class="brand-subtitle">
            Discover more. Understand why.
        </div>
        <div class="free-pill">FREE FOREVER</div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# LOAD APPROVED DATA
# ============================================================

snapshot, error = load_public_data()

if error is None:
    snapshot = {
        "generatedAtUtc": snapshot.get("historicalResultsAsOf"),
        "records": [
            adapt_public_record(item)
            for item in snapshot.get("records", [])
        ],
    }

if error:
    st.error(error)
    st.stop()

records = snapshot.get("records")
starter_records = []

for ticker in STARTER_FIVE:
    matching = None

    for record in records:
        if record.get("ticker") == ticker:
            matching = record
            break

    if matching is None:
        st.error(f"Approved Starter Five stock missing: {ticker}")
        st.stop()

    starter_records.append(matching)

st.caption(
    "Research snapshot: "
    + display(snapshot.get("generatedAtUtc"))
)

st.caption(
    "Educational research based on approved historical records. "
    "Live stock prices are not included."
)


# ============================================================
# REUSABLE VISUAL COMPONENTS
# ============================================================

def show_ticker_banner(ticker):
    st.markdown(
        '<div class="ticker-banner">'
        + escape(str(ticker))
        + '</div>',
        unsafe_allow_html=True,
    )


def show_profit_loss(record):
    profit, loss = profit_loss(record)

    left, right = st.columns(2)

    with left:
        st.markdown(
            '<div class="profit-box">'
            '<div class="result-label">NET PROFIT</div>'
            '<div class="profit-number">'
            + escape(profit)
            + '</div></div>',
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            '<div class="loss-box">'
            '<div class="result-label">NET LOSS</div>'
            '<div class="loss-number">'
            + escape(loss)
            + '</div></div>',
            unsafe_allow_html=True,
        )


def show_stock_card(record, featured=False):
    item_history = history(record)

    with st.container(border=True):
        if featured:
            st.caption("DON'S FEATURED DISCOVERY")

        show_ticker_banner(record.get("ticker"))
        st.caption(primary_theme(record))

        left, right = st.columns(2)

        with left:
            st.metric(
                "Saved share price",
                money(record.get("currentPrice")),
            )

        with right:
            st.metric(
                "Completed cycles",
                display(item_history.get("completedCycles")),
            )

        st.write(
            "**Historical record:**",
            cycle_label(record),
        )

        show_profit_loss(record)

        if featured:
            st.write(
                "**Average holding period:**",
                holding_days(record),
            )

        st.caption(price_status(record))

        if featured:
            st.caption(
                "Recorded outcomes, not a forecast "
                "of future trading performance."
            )


# ============================================================
# NAVIGATION
# ============================================================

home, portfolio, discover, journal = st.tabs(
    ("Home", "Portfolio", "Discover", "History")
)


# ============================================================
# HOME
# ============================================================

with home:
    st.markdown(
        """
        <div style="
            background: linear-gradient(135deg, #102B4B, #087EAE);
            color: white;
            padding: 18px;
            border-radius: 18px;
            margin-bottom: 12px;
        ">
            <div style="font-size: 30px; font-weight: 900;">
                Got $5?
            </div>
            <div style="font-size: 20px; font-weight: 700;">
                You've got a place to start.
            </div>
            <div style="margin-top: 8px; color: #E1F5FA;">
                Start small. Learn first. Free forever.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.caption(
        "Learn with $5, $20, or $97 examples. "
        "Only invest money you can afford to lose."
    )

    st.markdown(
        '<div class="starter-banner">Don\'s Starter Five</div>',
        unsafe_allow_html=True,
    )

    st.caption(
        "Five permanent research picks. "
        "Explore each company in Discover and History."
    )

    for record in starter_records:
        ticker = record.get("ticker")
        item_history = history(record)
        insight = insight_for(record)

        with st.container(border=True):
            left, right = st.columns([3, 2])

            with left:
                st.markdown(f"**{ticker}**")
                st.caption(insight.get("company", ticker))

            with right:
                wins = item_history.get("wins")
                cycles = item_history.get("completedCycles")

                if wins is not None and cycles is not None:
                    st.markdown(f"**{wins}/{cycles} wins**")
                else:
                    st.caption("History unavailable")

    st.caption(
        "Historical wins are not predictions of future results."
    )

    st.markdown(
        """
        <div class="upgrade-banner">
            <div class="upgrade-kicker">
                LAUNCH SUBSCRIPTION
            </div>
            <div class="upgrade-title">
                Discover 25
            </div>
            <div class="upgrade-text">
                25 research stocks, including your five free picks.
            </div>
            <div class="upgrade-accent">
                $0.99 / MONTH | $9.99 / YEAR
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

     st.info(
       "DoolinIQ Core: $0.99 monthly or $9.99 annually. "
        "Secure Stripe Checkout integration is in development."
    )
    col_monthly, col_annual = st.columns(2)

    with col_monthly:
                if st.button("Subscribe Monthly - $0.99", key="core_monthly"):
            try:
                checkout_url = create_checkout(CORE_MONTHLY_PRICE_ID)
                if checkout_url:
                    st.link_button("Continue to secure Stripe Checkout", checkout_url)
            except stripe.error.StripeError:
                st.error("Unable to start checkout. Please try again.")

    with col_annual:
        if st.button("Subscribe Annually - $9.99", key="core_annual"):
            try:
                checkout_url = create_checkout(CORE_ANNUAL_PRICE_ID)
                if checkout_url:
                    st.link_button("Continue to secure Stripe Checkout", checkout_url)
            except stripe.error.StripeError:
                st.error("Unable to start checkout. Please try again.")
    st.caption(
        "Coming later: DoolinIQ Plus 100 at $2.99/month "
        "| DoolinEdge 500 at $3.99/month."
    )

    disclaimer()


# ============================================================
# PORTFOLIO
# ============================================================
    st.markdown("### More DoolinIQ Options")

    with st.container(border=True):
        st.markdown("**DoolinIQ Plus | $2.99/month**")
        st.write(
            "100 research stocks, including all 25 "
            "Discover selections."
        )
        st.caption("In development. Available later.")

    with st.container(border=True):
        st.markdown("**DoolinEdge | $3.99/month**")
        st.write(
            "The complete 500-stock research universe, "
            "including all lower-tier selections."
        )
        st.caption("In development. Available later.")
with portfolio:
    st.subheader("Your Portfolio")

    st.write(
        "Investing can begin with small amounts. "
        "Learn about fractional shares, portfolio changes, "
        "and investment risk."
    )

    with st.container(border=True):
        st.caption("ILLUSTRATIVE STARTING AMOUNT")
        st.metric("Starting portfolio", "$97.00")
        st.caption(
            "Example only. This is not a real account balance."
        )

    st.info(
        "Personal accounts are not connected. "
        "Don's private positions and balances are not published."
    )

    st.metric("Featured research companies", len(starter_records))

    disclaimer()


# ============================================================
# DISCOVER - ONE DROPDOWN PER STOCK
# ============================================================

with discover:
    st.subheader("Discover Don's Picks")

    st.write(
        "Explore the evidence, understand the company, "
        "and learn what deserves further research."
    )

    for record in starter_records:
        ticker = record.get("ticker")
        item_history = history(record)
        insight = insight_for(record)

        company = insight.get("company", ticker)

        with st.expander(f"{ticker} | {company}"):
            show_ticker_banner(ticker)

            st.write("**Primary Theme:**", primary_theme(record))

            st.write(
                "**Saved share price:**",
                money(record.get("currentPrice")),
            )

            st.write(
                "**Recorded maximum buy price:**",
                money(record.get("maximumBuyPrice")),
            )

            st.write(
                "**Price comparison:**",
                price_status(record),
            )

            st.write(
                "**Completed cycles:**",
                display(item_history.get("completedCycles")),
            )

            st.write(
                "**Historical record:**",
                cycle_label(record),
            )

            show_profit_loss(record)

            st.divider()

            st.markdown("**Why Don is researching it**")
            st.write(
                insight.get(
                    "why",
                    "Company-specific research is unavailable."
                )
            )

            st.markdown("**What could go wrong?**")
            st.write(
                insight.get(
                    "risk",
                    "Current risk research is unavailable."
                )
            )

            st.markdown("**What to watch next**")
            st.write(
                insight.get(
                    "watch",
                    "Updated research is unavailable."
                )
            )

            st.caption(
                "DYOR: Do Your Own Research. "
                "Review current company disclosures, "
                "market information, and investment risks."
            )

    disclaimer()


# ============================================================
# HISTORY - ONE DROPDOWN PER STOCK
# ============================================================

with journal:
    st.subheader("Don's Trading Journal")

    st.write(
        "Explore historical trading outcomes and "
        "what each company's recorded history can teach."
    )

    for record in starter_records:
        ticker = record.get("ticker")
        item_history = history(record)
        insight = insight_for(record)
        company = insight.get("company", ticker)

        with st.expander(f"{ticker} | {company} Trading History"):
            show_ticker_banner(ticker)

            st.write("**Primary Theme:**", primary_theme(record))

            left, middle, right = st.columns(3)

            with left:
                st.metric(
                    "Cycles",
                    display(item_history.get("completedCycles")),
                )

            with middle:
                st.metric(
                    "Wins",
                    display(item_history.get("wins")),
                )

            with right:
                st.metric(
                    "Losses",
                    display(item_history.get("losses")),
                )

            show_profit_loss(record)

            st.write(
                "**Average profit per cycle:**",
                money(item_history.get("averageProfitPerCycle")),
            )

            st.write(
                "**Average holding period:**",
                holding_days(record),
            )

            missing = numeric(
                item_history.get("missingRealizedProfitLossCount")
            )

            if missing is not None and missing > 0:
                st.warning(
                    f"{int(missing)} cycles have unavailable "
                    "realized profit/loss evidence."
                )

            st.divider()

            st.markdown("**What this trading history teaches**")
            st.write(
                insight.get(
                    "learning",
                    "A company-specific trading lesson is not yet available.",
                )
            )

            st.caption(
                "Profit and Loss show the positive or negative "
                "net historical result, not separate gross totals "
                "of winning and losing trades."
            )

            st.caption(
                "Individual buy and sell timelines require "
                "a separately verified, privacy-filtered export."
            )

            st.caption(
                "DYOR. Historical outcomes are not forecasts "
                "or guarantees of future investment returns."
            )

    disclaimer()


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption("DoolinIQ Free | Independent mobile prototype")

st.caption(
    "Source: validated Singularity schema 1.1 snapshot. "
    "No Excel access, exporter execution, brokerage connection, "
    "or trading capability."
)

st.caption(
    "DoolinIQ Free is publicly available for educational research. Historical information only; not live market data or personalized investment advice. Privacy, market-data "
    "licensing, security, and legal clearance are required."
)
