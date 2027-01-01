from __future__ import annotations
import json
import base64
import zlib
import math
import os
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
import stripe
import DoolinIQ_CoreAuth as core_auth

# DoolinIQ Launch 2. Local TEST sandbox. Never enable live payments here.
# PRIVATE LOCAL COPY ONLY: embedded Core research must not be committed to public GitHub.
CORE_MONTHLY_PRICE_ID = "price_1UqxlZ2UCDvCXuRUSIA2wjpd"
CORE_ANNUAL_PRICE_ID = "price_1UqxlX2UCDvCXuRUtUFdJwX4"
FREE = ("SOUN", "F", "NG", "ESRT", "EVCM")
CORE = ("PLAY", "FLO", "BLDP", "BB", "LUMN", "TSLA", "SNAP", "AMC", "SPCX", "AMZN", "COTY", "COUR", "CXM", "LZ", "SMR", "UPS", "WOOF", "ZIP", "DJT", "BCNWF")
ALL = FREE + CORE
ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "PublicData" / "DoolinIQ_Free_Public.json"
PULSE_FILE = ROOT / "PublicData" / "DoolinIQ_Market_Pulse.json"
PRIVATE_FILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "DoolinIQ" / "PrivateResearch" / "DoolinIQ_Core20_Private_Research.json"
NAMES = {
    "PLAY": "Dave & Buster's", "FLO": "Flowers Foods", "BLDP": "Ballard Power Systems",
    "BB": "BlackBerry", "LUMN": "Lumen Technologies", "TSLA": "Tesla", "SNAP": "Snap",
    "AMC": "AMC Entertainment", "SPCX": "Space Exploration Technologies Corp. (SpaceX)",
    "AMZN": "Amazon", "COTY": "Coty", "COUR": "Coursera", "CXM": "Sprinklr",
    "LZ": "LegalZoom", "SMR": "NuScale Power", "UPS": "UPS", "WOOF": "Petco",
    "ZIP": "ZipRecruiter", "DJT": "Trump Media & Technology Group", "BCNWF": "Bitcoin Well",
}
COMPANIES = {
    "SOUN": dict(name="SoundHound AI", theme="Artificial Intelligence · Voice AI", definition="Voice AI that helps businesses answer questions, serve customers and automate tasks.", rationale="Voice AI company with a recorded history of completed trading cycles.", watch=[("Adoption", "Enterprise adoption of voice and AI-agent products"), ("Growth", "Revenue growth and improving operating economics"), ("Profitability", "Progress toward sustainable earnings and cash flow")], research="SoundHound develops conversational AI products for businesses, including customer-service and voice interfaces. Watch whether deployments turn into durable revenue, whether customer concentration changes, and whether operating costs grow more slowly than sales. Its competitive position and profitability remain important uncertainties.", risks=[("Competition", "Other AI providers compete for customers."), ("Operating losses", "Growth may not translate into profits."), ("Customer concentration", "Large relationships can affect revenue."), ("Valuation", "Market expectations can shift quickly.")], lesson="Recorded winning cycles do not predict the next cycle."),
    "F": dict(name="Ford Motor Company", theme="Automotive · Hybrids · EVs", definition="Builds trucks, SUVs and commercial vehicles while developing hybrids and EVs.", rationale="An established automaker with recorded historical trading cycles.", watch=[("Ford Pro", "Truck and commercial-vehicle strength"), ("EV economics", "Progress on vehicle costs and profitability"), ("Cash flow", "Free cash flow, debt and dividend sustainability")], research="Ford's trucks and commercial-vehicle operations are important parts of its business. Evaluate demand, pricing, warranty and manufacturing costs, and the balance between established vehicles, hybrids and EV investment. Review cash flow and financing obligations rather than relying on vehicle sales alone.", risks=[("Demand", "Vehicle sales may slow."), ("Costs", "Manufacturing and warranty expenses can pressure margins."), ("EV investment", "Returns may take time."), ("Pricing", "Competition can reduce selling prices.")], lesson="Trading outcomes and automotive operating performance are different measures."),
    "NG": dict(name="NOVAGOLD", theme="Precious Metals · Gold Development", definition="A gold-development company whose outlook depends on project milestones and financing.", rationale="Gold-development exposure with recorded historical trading cycles.", watch=[("Project progress", "Development and permitting milestones"), ("Financing", "Capital required to advance projects"), ("Gold economics", "Gold prices and estimated development costs")], research="NOVAGOLD's investment case depends heavily on project execution, financing and long-term gold economics. Development-stage projects can require substantial capital before producing revenue. Track verified project milestones and updated cost assumptions rather than treating changes in gold prices as the only driver.", risks=[("Delays", "Development schedules can change."), ("Funding", "Additional financing may be necessary."), ("Gold prices", "Commodity prices affect economics."), ("Execution", "Project completion is not assured.")], lesson="Consider historical trading cycles alongside development and commodity uncertainty."),
    "ESRT": dict(name="Empire State Realty Trust", theme="Commercial Real Estate · REIT", definition="Owns and operates real estate, with performance influenced by leasing and financing.", rationale="Commercial real estate exposure with recorded historical trading cycles.", watch=[("Occupancy", "Leasing activity and occupied space"), ("Rental income", "Rent collections and property operating performance"), ("Debt costs", "Interest expense and refinancing terms")], research="For a real estate investment trust, monitor occupancy, rent trends, operating expenses, capital spending and debt maturities. Property values and financing costs can change even when rental revenue looks stable. Historical stock trades do not directly measure property performance.", risks=[("Vacancies", "Empty space reduces income."), ("Rates", "Borrowing costs can rise."), ("Leasing", "Tenant demand may weaken."), ("Refinancing", "Debt maturities create uncertainty.")], lesson="Historical stock returns are not the same as underlying property results."),
    "EVCM": dict(name="EverCommerce", theme="Software · Service Businesses", definition="Provides software and business tools to service-oriented companies.", rationale="A software company with recorded historical trading cycles.", watch=[("Recurring revenue", "Subscription revenue stability"), ("Retention", "Customer renewals and product adoption"), ("Cash flow", "Conversion of revenue into operating cash")], research="EverCommerce supplies software tools to service-oriented businesses. Evaluate recurring revenue quality, customer retention, sales efficiency, operating cash flow and debt. Subscription growth can be attractive, but it does not by itself establish profitability or investment value.", risks=[("Churn", "Customers may leave."), ("Competition", "Other software vendors can win accounts."), ("Debt", "Financing obligations can constrain operations."), ("Margins", "Revenue growth may not become earnings.")], lesson="Historical trading classifications do not establish future financial performance."),
}
QUESTIONS = (
    "What is the company's competitive advantage, and can it last?",
    "Is growth translating into financial strength and cash flow?",
    "Which developments could change the investment case?",
    "What risks might investors be overlooking?",
    "What does the verified evidence suggest deserves closer attention?",
)

def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    n = float(value)
    return n if math.isfinite(n) else None

def money(value):
    n = num(value)
    return "N/A" if n is None else f"{'-' if n < 0 else ''}${abs(n):,.2f}"

def days(value):
    n = num(value)
    return "N/A" if n is None else f"{n:.1f} days"

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None

def public_records():
    data = read_json(DATA_FILE)
    rows = data.get("records") if isinstance(data, dict) else None
    if not isinstance(rows, list) or len(rows) != 5 or not all(isinstance(r, dict) for r in rows):
        st.error("The approved Free Five research snapshot is unavailable or invalid.")
        st.stop()
    result = {r.get("ticker"): r for r in rows}
    if len(result) != 5 or set(result) != set(FREE):
        st.error("The public snapshot does not match the approved Free Five.")
        st.stop()
    return result

# Embedded subscriber research, preserved from the user's supplied source.
_EMBEDDED_RESEARCH = (
    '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'
)

def private_records():
    try:
        data = json.loads(zlib.decompress(base64.b64decode(_EMBEDDED_RESEARCH)).decode('utf-8'))
        records = data.get('records', {})
        return {t: records[t] for t in ALL if isinstance(records.get(t), dict)}, None
    except (ValueError, TypeError, KeyError, zlib.error):
        return {}, 'Bundled research could not be read.'

def pulse_for(ticker):
    data = read_json(PULSE_FILE)
    rows = data.get('observations') if isinstance(data, dict) else None
    if not isinstance(rows, list): return None
    now = datetime.now(timezone.utc)
    for row in rows:
        if not isinstance(row, dict) or row.get('ticker') != ticker: continue
        change = num(row.get('changePercent'))
        source, observed, expires = (row.get(k) for k in ('source','observedAtUtc','expiresAtUtc'))
        if change is None or not all(isinstance(v,str) and v.strip() for v in (source,observed,expires)): continue
        try:
            start = datetime.fromisoformat(observed.replace('Z','+00:00'))
            end = datetime.fromisoformat(expires.replace('Z','+00:00'))
            if start.tzinfo is None or end.tzinfo is None or not start <= now < end: continue
        except ValueError: continue
        return dict(change=change,source=source,observed=observed,expires=expires)
    return None

def ticker_change_color(ticker):
    observation = pulse_for(ticker)
    if not observation: return None
    value = observation['change']
    if value <= -5: return '#FF5A5A'
    if value < -0.25: return '#FFE066'
    if value <= 0.25: return '#AEE6FF'
    if value < 5: return '#90EE90'
    return '#0E7A36'

def panel(kicker, headline, body, kind='blue'):
    st.markdown(f'<div class="dq-panel dq-{kind}"><div class="dq-kicker">{escape(str(kicker))}</div><div class="dq-headline">{escape(str(headline))}</div><div class="dq-body">{escape(str(body))}</div></div>',unsafe_allow_html=True)

def watch_cards(items):
    if not isinstance(items,list): return
    for i,item in enumerate(items):
        if isinstance(item,(list,tuple)) and len(item)==2:
            panel(f'0{i+1} · WORTH WATCHING',item[0],item[1],('mint','blue','green')[i%3])

def show_field(profile,title,*keys):
    for key in keys:
        value=profile.get(key)
        if isinstance(value,str) and value.strip():
            panel('CORE RESEARCH',title,value,'navy');return True
    st.caption(f'{title}: source-backed editorial material not yet installed.')
    return False

def show_risks(value):
    if isinstance(value,list):
        for i,item in enumerate(value):
            if isinstance(item,(list,tuple)) and len(item)==2: panel(f'RISK {i+1}',item[0],item[1],'navy' if i%2==0 else 'green')
            elif isinstance(item,str): panel(f'RISK {i+1}','Risk to monitor',item,'navy')
    elif isinstance(value,str) and value.strip(): panel('RISK REVIEW','What could go wrong?',value,'navy')
    else: st.info('A detailed risk review has not yet been installed for this stock.')

def compact_metrics(items):
    """Small HTML cards instead of tall Streamlit metrics; safe values are escaped."""
    html = '<div class="dq-history-grid">'
    for label,value in items:
        html += f'<div class="dq-history-card"><div class="dq-history-label">{escape(str(label))}</div><div class="dq-history-value">{escape(str(value))}</div></div>'
    st.markdown(html+'</div>',unsafe_allow_html=True)

def history_view(ticker,record=None,private=False):
    if ticker=='BCNWF': st.info('BCNWF is exempt from the minimum two-winning-cycle eligibility requirement, not from investment risk.')
    if not isinstance(record,dict) or (private and record.get('historicalVerified') is not True):
        st.warning('Verified workbook-derived historical metrics are not available for this selection.');return
    wins,cycles,losses=(record.get(k) for k in ('wins','completedCycles','losses'))
    valid=all(isinstance(v,int) and not isinstance(v,bool) and v>=0 for v in (wins,cycles,losses)) and wins+losses==cycles
    compact_metrics([('Completed cycles',cycles if valid else 'N/A'),('Wins',wins if valid else 'N/A'),('Losses',losses if valid else 'N/A'),('Avg. holding period',days(record.get('averageHoldingDays'))),('Net realized P/L',money(record.get('netRealizedProfitLoss')))])
    if valid and cycles: st.progress(wins/cycles,text=f'{wins} wins of {cycles} completed cycles')
    if private and ticker!='BCNWF' and (not valid or wins<2): st.warning('The required two completed winning cycles have not been certified for this stock.')
    st.caption('Approved historical observations only. Not a forecast, live quote or guarantee.')

# Read-only transaction snapshot from Executive Trade Workbook v2.0 11.xlsm, Operations.
# Sell rows are NOT necessarily completed buy-to-sell cycles. No cycles are certified here.
_WORKBOOK_SALES = 'eNq11ktrwkAQB/CvUnKuy86+EnvTWEtLXhhTHzdL0yKE9KBSWvG7NyYKa+OYGOJtXRV+zPx3drdG6Eee8XC3Nd42P6tsYd7fGas4SfZrla2/l2m6TD/DRRIft5KvlbZDs52PZLHWP6fxehQvkuVv/J7tcKLY/m+LVf6jbMdglKkOsA7lxi77aqgLuCYQZYFoIBDEVIiAsVzgPekEcQuCQARg5oLHcDTWDbJ9Aye0wvBqu5hBlg2ygYERZV4OQ+D0ZjrC0hBWGWGWEFCJMInoXs7D0PGxU9GSQRGLXTb0nUFw425IvBC0WyD6GEHVIUANAmAEkDnBiVzvijqIBghOLIkhVI4Yh04PGxFmnUTUGBEcnREUckTo9dBEMCgrGG3UEPNyLnuurSNU+5ngeCwPmQgDe6ojuu2fDZ4VAg0FHCoxP0km6P04044m85ISXjEnbH88wxrC6yhqNQTOIqDD5AERjXQEax9B8UN6rMTUxV4SLRmA8KppNcfGxBkCb3SDAmBjwioOh4u2oqVUArHQC1TkhigIb2yQxMLKUKRh4vvDm9cBfdkWZZg/B1fEoeHRRE7m4VE3eDl5V4I+Kvk5hFVSyEpFhwuePXEVRiku0b7tTYbYwKRlCm3QEvr/kZtukmS3+wPH/65A'.replace(' ','')
_WORKBOOK_HISTORY=json.loads(zlib.decompress(base64.b64decode(_WORKBOOK_SALES)).decode('utf-8'))

def workbook_sales_panel(ticker):
    data=_WORKBOOK_HISTORY.get(ticker)
    if not data: st.caption('No workbook transaction snapshot for this symbol.');return
    st.markdown('<div class="dq-history-note">WORKBOOK OPERATIONS · Transaction snapshot, not certified cycles</div>',unsafe_allow_html=True)
    compact_metrics([('Recorded buys',data['buys']),('Recorded sells',data['sells']),('Profitable sells',data['winningSales']),('Losing sells',data['losingSales']),('Flat sells',data['flatSales']),('Realized P/L',money(data['netRealized']))])
    st.caption('Last recorded sale: '+str(data['lastSale'] or 'None')+'. Based on workbook Operations transaction rows; partial sales can be counted separately. These counts do not establish completed winning cycles or holding periods.')

def checkout(price_id):
    try: key=os.getenv('STRIPE_SECRET_KEY','') or st.secrets.get('STRIPE_SECRET_KEY','')
    except (OSError,KeyError,FileNotFoundError): key=os.getenv('STRIPE_SECRET_KEY','')
    if not isinstance(key,str) or not key.startswith(('sk_live_', 'rk_live_')) or price_id not in (CORE_MONTHLY_PRICE_ID,CORE_ANNUAL_PRICE_ID): return None
    stripe.api_key=key
    session=stripe.checkout.Session.create(mode='subscription',line_items=[{'price':price_id,'quantity':1}],success_url='https://dooliniq.com/?checkout=success',cancel_url='https://dooliniq.com/?checkout=cancel')
    return session.url

st.set_page_config(page_title='DoolinIQ | Launch 2',page_icon='📱',layout='centered',initial_sidebar_state='collapsed')
st.markdown('''<style>
.stApp{background:#0A1628;color:#B7E9E4}
header[data-testid="stHeader"]{background:transparent!important;height:0!important;min-height:0!important}
.block-container{max-width:600px!important;padding:12px 10px 18px!important}
[data-testid="stVerticalBlock"]{gap:.32rem!important}
/* Explicit independent spacing prevents the Streamlit columns from covering adjacent cards. */
.dq-brand{background:linear-gradient(125deg,#102B4B,#15543F);border-radius:16px;padding:13px 15px;margin:0 0 20px!important;position:relative;isolation:isolate}
.dq-logo{font-size:23px;font-weight:900;color:#B6F5D7}.dq-brandnote{color:#B7E9CF;font-size:13px;margin-top:3px}.dq-brand{display:flex;flex-direction:column;gap:8px}.dq-brand-top{display:flex;justify-content:space-between;align-items:flex-start;gap:10px}.dq-top-right{text-align:right;flex:0 0 auto}.dq-top-ticker{font-size:clamp(10px,1.7vw,13px);font-weight:750;line-height:1.15;color:#D9FAED}.dq-top-move{font-size:clamp(10px,1.7vw,12px);font-weight:750;line-height:1.15;margin-top:2px}.dq-legend{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:2px;font-size:clamp(10px,1.7vw,13px);font-weight:750;line-height:1.15;text-align:left}.dq-legend span{white-space:nowrap}
.dq-panel{border-radius:13px;padding:11px 13px;margin:12px 0!important;border:1px solid #427C83;overflow-wrap:anywhere;clear:both}
.dq-blue{background:#C9EBF5;border-color:#9ED6E5}.dq-blue .dq-kicker,.dq-blue .dq-headline{color:#155D47}.dq-blue .dq-body{color:#194F62}
.dq-mint{background:#D4F2E4;border-color:#9BDBC3}.dq-mint .dq-kicker,.dq-mint .dq-headline{color:#15543F}.dq-mint .dq-body{color:#245C62}
.dq-green{background:#15513F;border-color:#3B997C}.dq-green .dq-kicker{color:#A9EFD2}.dq-green .dq-headline{color:#D3F8E8}.dq-green .dq-body{color:#B9E6F3}
.dq-navy{background:#142E48;border-color:#31778A;margin-bottom:8px!important;margin-top:4px!important}.dq-navy .dq-kicker{color:#8CEAD1}.dq-navy .dq-headline{color:#AEE9F7}.dq-navy .dq-body{color:#B9EACF}
.dq-kicker{font-size:10px;font-weight:850;letter-spacing:1px;text-transform:uppercase}.dq-headline{font-size:clamp(19px,4.6vw,25px);font-weight:900;line-height:1.2;margin:4px 0}.dq-body{font-size:14px;font-weight:550;line-height:1.35;white-space:pre-line}
[data-testid="stHorizontalBlock"]{gap:7px!important;align-items:stretch!important;margin:6px 0!important;clear:both}
[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{min-width:0!important;overflow:visible!important}
.stButton,.stFormSubmitButton,.stLinkButton{width:100%!important;min-width:0!important}
.stButton button,.stFormSubmitButton button,.stLinkButton a{display:flex!important;align-items:center!important;justify-content:center!important;width:100%!important;max-width:100%!important;min-width:0!important;box-sizing:border-box!important;margin:0!important;padding:7px 2px!important;min-height:36px!important;height:auto!important;font-size:clamp(10px,1.7vw,13px)!important;line-height:1.15!important;text-align:center!important;white-space:normal!important;overflow-wrap:anywhere!important;border-radius:8px!important;color:#D9FAED!important;font-weight:750!important}
.stButton button p,.stFormSubmitButton button p,.stLinkButton a p{font-size:inherit!important;line-height:inherit!important;margin:0!important;color:inherit!important}
.stButton button[kind="primary"],.stButton button[data-testid="stBaseButton-primary"]{background:#176C56!important;border:1px solid #83E5C6!important}
.stButton button[kind="secondary"],.stButton button[data-testid="stBaseButton-secondary"]{background:#19465A!important;border:1px solid #3B7787!important}
.stButton button:focus-visible{outline:2px solid #A9F0D1!important;outline-offset:2px!important}
[data-testid="stMetric"]{background:#164E40;border-radius:12px;padding:9px 12px;min-width:0!important}.dq-winrow{display:flex;gap:8px;padding-top:8px;padding-bottom:8px}.dq-win{flex:1;background:#164E40;border-radius:8px;padding:4px 8px;color:#A7DDF0;font-size:12px;line-height:1.2;white-space:nowrap}.dq-win span{color:#B4EFD3;font-size:14px;font-weight:800;margin-right:6px}.dq-pulsebar{background:#C9EBF5;border:1px solid #9ED6E5;border-radius:8px;color:#194F62;font-size:12px;line-height:1.25;padding:5px 10px;margin-top:8px;margin-bottom:12px}
[data-testid="stMetricValue"]{font-size:24px!important;color:#B4EFD3!important}[data-testid="stMetricLabel"]{font-size:11px!important;color:#A7DDF0!important}
.dq-history-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:6px;margin:5px 0 8px}
.dq-history-card{background:#164E40;border-radius:10px;padding:7px 9px;min-width:0;min-height:52px}
.dq-history-label{font-size:11px;color:#A7DDF0;line-height:1.15}.dq-history-value{font-size:19px;color:#B4EFD3;font-weight:700;line-height:1.25;margin-top:3px;overflow-wrap:anywhere}
.dq-history-note{font-size:11px;color:#8DB6C3;margin:7px 0 5px}
[data-testid="stExpander"], [data-testid="stExpander"] details,[data-testid="stExpander"] details>summary,[data-testid="stExpander"] [data-testid="stExpanderDetails"]{background:#153B50!important;color:#D0F4E6!important;border-radius:10px!important}
[data-testid="stExpander"]{border:1px solid #4B988B!important}
[data-testid="stExpander"] details>summary{padding:8px 12px!important}
[data-testid="stExpander"] p,[data-testid="stExpander"] span{color:#D0F4E6!important}
@media(max-width:420px){[data-testid="stHorizontalBlock"]{gap:5px!important}.stButton button{font-size:10px!important;padding:6px 1px!important}.dq-history-card{padding:6px}.dq-history-value{font-size:17px}}

/* Subscriber account: never allow default white-out button states. */
.stFormSubmitButton button, .stFormSubmitButton button:hover,
.stFormSubmitButton button:focus, .stFormSubmitButton button:active,
.stButton button:hover, .stButton button:focus, .stButton button:active {
  background:#176C56!important;color:#D9FAED!important;
  border:1px solid #83E5C6!important;opacity:1!important;
  box-shadow:none!important;
}
.stFormSubmitButton button *, .stButton button * {color:inherit!important;}
[data-testid="stTextInput"] input, [data-testid="stTextInput"] input:focus {
  background:#142E48!important;color:#D9FAED!important;
  -webkit-text-fill-color:#D9FAED!important;caret-color:#A9EFD8!important;
  border-color:#66CBEF!important;
}
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextInput"] [data-baseweb="base-input"] {background:#142E48!important;}
[data-testid="stTextInput"] input::placeholder {color:#A1BBC8!important;-webkit-text-fill-color:#A1BBC8!important;}
[data-testid="stTextInput"] input:-webkit-autofill {
  -webkit-box-shadow:0 0 0 1000px #142E48 inset!important;
  -webkit-text-fill-color:#D9FAED!important;
}
[data-testid="stTextInput"] label {color:#B7E9E4!important;}
/* Bright blue reveal-eye emblem and accessible focus ring. */
[data-testid="stTextInput"] button, [data-testid="stTextInput"] button svg,
[data-testid="stTextInput"] [data-baseweb="input"] svg {color:#79D9FF!important;stroke:#79D9FF!important;}
[data-testid="stTextInput"] button:focus-visible {outline:2px solid #79D9FF!important;}
</style>''',unsafe_allow_html=True)

def research_section(profile,heading,*keys):
    values=[]
    for key in keys:
        value=profile.get(key)
        if isinstance(value,str) and value.strip() and value not in values: values.append(value)
    with st.expander(heading):
        if values:
            for value in values: st.write(value)
        else: st.caption('Verified editorial content not yet available.')

def research_answers(profile):
    answers=profile.get('answers')
    st.markdown('**FIVE CORE QUESTIONS · TAP TO READ**')
    for i,question in enumerate(QUESTIONS,start=1):
        with st.expander(f'{i}. {question}'):
            answer=None
            if isinstance(answers,dict): answer=answers.get(str(i)) or answers.get(question)
            elif isinstance(answers,list) and len(answers)>=i: answer=answers[i-1]
            if isinstance(answer,str) and answer.strip(): st.write(answer)
            else: st.caption('This question is awaiting a supported editorial answer.')
    sources=profile.get('sources')
    if isinstance(sources,list) and sources:
        with st.expander('Sources and research dates'):
            for source in sources:
                if isinstance(source,str): st.write(source)
                elif isinstance(source,dict): st.write(' · '.join(str(source.get(k,'')) for k in ('title','date','url') if source.get(k)))
    else: st.caption('Editorial framework only. Source verification remains outstanding.')

records=public_records()
for key,default in [('stock_index',0),('core_stock_index',0),('core_universe','Free Five'),('section','Overview')]:
    if key not in st.session_state: st.session_state[key]=default
token=st.session_state.get('core_session_token','')
core_email=None
if token:
    try: core_email=core_auth.authorized_email(token,st.secrets['STRIPE_SECRET_KEY'])
    except (RuntimeError,KeyError,OSError,stripe.error.StripeError): st.warning('Core authorization is temporarily unavailable.')
    if not core_email:
        st.session_state.pop('core_session_token',None)
        st.session_state.core_universe='Free Five'

def navigate(delta):
    if st.session_state.core_universe=='Core 20' and core_email:
        st.session_state.core_stock_index=(st.session_state.core_stock_index+delta)%len(CORE)
    else: st.session_state.stock_index=(st.session_state.stock_index+delta)%len(FREE)
    # Preserve selected tab on every ticker change.

def choose_universe(value): st.session_state.core_universe=value

def choose_section(value): st.session_state.section=value

rotation_slot=int(datetime.now(timezone.utc).timestamp()//300)
if st.session_state.get('free_rotation_slot')!=rotation_slot:
    st.session_state.free_rotation_slot=rotation_slot
    if not (core_email and st.session_state.core_universe=='Core 20'):
        st.session_state.stock_index=rotation_slot%len(FREE)
top_options=CORE if core_email and st.session_state.core_universe=='Core 20' else FREE
top_index_key='core_stock_index' if top_options==CORE else 'stock_index'
top_idx=st.session_state[top_index_key]
if not isinstance(top_idx,int) or not 0<=top_idx<len(top_options): top_idx=0
top_ticker=top_options[top_idx]
top_ticker_color=ticker_change_color(top_ticker) or '#D9FAED'
top_observation=pulse_for(top_ticker)
top_ticker_move='' if not top_observation else f'<div class="dq-top-move" style="color:{top_ticker_color}">{top_observation["change"]:.2f}%</div>'
st.markdown(f'<div class="dq-brand"><div class="dq-brand-top"><div><div class="dq-logo">DoolinIQ</div><div class="dq-brandnote">See what actually worked. · Research, not hype.</div></div><div class="dq-top-right"><div class="dq-top-ticker" style="color:{top_ticker_color}">{top_ticker}</div>{top_ticker_move}</div></div><div class="dq-legend"><span style="color:#B7E9CF">Color key</span><span style="color:#FF5A5A">&#8595; 5%</span><span style="color:#FFE066">&#8595; 0.25%</span><span style="color:#AEE6FF">=</span><span style="color:#90EE90">&#8593; 0.25%</span><span style="color:#0E7A36">&#8593; 5%</span></div></div>',unsafe_allow_html=True)
if top_ticker in ALL:
    if top_observation:
        pulse_change=top_observation['change'];pulse_move='Up' if pulse_change>0 else 'Down' if pulse_change<0 else 'Unchanged'
        pulse_text=f"Market Pulse · {top_ticker}: {pulse_move} {abs(pulse_change):.2f}%"
    else:
        pulse_text='Market Pulse · No current approved observation; not live pricing.'
    st.markdown(f'<div class="dq-pulsebar">{escape(pulse_text)}</div>',unsafe_allow_html=True)
if core_email:
    free_col,core_col=st.columns(2,gap='small')
    with free_col: st.button('Free Five',key='universe_free',use_container_width=True,type='primary' if st.session_state.core_universe=='Free Five' else 'secondary',on_click=choose_universe,args=('Free Five',))
    with core_col: st.button('Core 20',key='universe_core',use_container_width=True,type='primary' if st.session_state.core_universe=='Core 20' else 'secondary',on_click=choose_universe,args=('Core 20',))
else: st.session_state.core_universe='Free Five'
options=CORE if core_email and st.session_state.core_universe=='Core 20' else FREE
index_key='core_stock_index' if options==CORE else 'stock_index'
idx=st.session_state[index_key]
if not isinstance(idx,int) or not 0<=idx<len(options): idx=0;st.session_state[index_key]=0
ticker=options[idx]
private_profiles={}
if core_email:
    private_profiles,private_error=private_records()
    if private_error: st.warning(private_error)
private_profile=private_profiles.get(ticker) if core_email else None
public_profile=COMPANIES.get(ticker)
profile=private_profile or public_profile or {}
name=profile.get('name') or NAMES.get(ticker,ticker)
theme=profile.get('theme') or 'Core Intelligence'
definition=profile.get('definition') or profile.get('business') or 'Research pending'

center_ticker_color=ticker_change_color(ticker) or '#B7E9E4'

# Previous / position / searchable ticker picker / Next.
# The existing position display and selected section are never reset.
nav_left,nav_middle,nav_search,nav_right=st.columns([1,1.55,1.2,1],gap='small')
with nav_left:
    st.button('◀',key='previous_stock',on_click=navigate,args=(-1,),
              use_container_width=True,help='Previous stock')
with nav_middle:
    st.markdown(f'<div style="text-align:center;color:{center_ticker_color};font-weight:800;'
                f'padding:4px 0;white-space:nowrap">{ticker}</div>',
                unsafe_allow_html=True)
with nav_search:
    with st.popover('🔎 Search',use_container_width=True):
        st.caption('Enter a ticker directly, or choose from the list.')
        typed_ticker=st.text_input('Enter ticker',placeholder='e.g. DJT',
                                   key='ticker_search_text').strip().upper()
        selected_ticker=st.selectbox(
            'Or select ticker / company', options,
            index=idx,
            format_func=lambda symbol: f'{symbol} · {COMPANIES.get(symbol,{}).get("name") or NAMES.get(symbol,symbol)}'
        )
        if st.button('Go to ticker',key='ticker_search_go',use_container_width=True):
            target=typed_ticker if typed_ticker else selected_ticker
            if target in FREE:
                st.session_state.core_universe='Free Five'
                st.session_state.stock_index=FREE.index(target)
                st.rerun()
            elif target in CORE and core_email:
                st.session_state.core_universe='Core 20'
                st.session_state.core_stock_index=CORE.index(target)
                st.rerun()
            else:
                st.warning('Not available')
            # Section selection remains unchanged on all successful jumps.
with nav_right:
    st.button('▶',key='next_stock',on_click=navigate,args=(1,),
              use_container_width=True,help='Next stock')
# Separate navigation, ticker panel, win metrics and tabs with real vertical spacing.
panel(f'{ticker} · {theme}',name,definition,'navy')
if ticker=='BCNWF': st.caption('BCNWF: high-risk OTC security; exempt only from the cycle minimum.')
record=records.get(ticker) if ticker in FREE else None
if ticker not in FREE and isinstance(private_profile, dict):
    history=private_profile.get('history')
    if isinstance(history, dict) and history.get('historicalVerified') is True:
        record=history
if isinstance(record, dict):
    wins,cycles,losses=(record.get(k) for k in ('wins','completedCycles','losses'))
    valid=all(isinstance(v,int) and not isinstance(v,bool) and v>=0 for v in (wins,cycles,losses)) and wins+losses==cycles
    win_value=wins if valid else 'N/A'
    cycle_value=f'{wins}/{cycles}' if valid else 'N/A'
    st.markdown(f'<div class="dq-winrow"><div class="dq-win"><span>{escape(str(win_value))}</span> Historical wins</div><div class="dq-win"><span>{escape(str(cycle_value))}</span> Wins / cycles</div></div>',unsafe_allow_html=True)
st.markdown('<div style="height:16px"></div>',unsafe_allow_html=True)
SECTIONS=('Overview','Research','Portfolio','History','Risks','Charts')
section_columns=st.columns(6,gap='small')
for section_name,section_column in zip(SECTIONS,section_columns):
    with section_column:
        st.button(section_name,key='section_'+section_name.lower(),use_container_width=True,type='primary' if st.session_state.section==section_name else 'secondary',on_click=choose_section,args=(section_name,))
section=st.session_state.section

if section=='Overview':
    rationale=profile.get('rationale') or ('Additional editorial research is not installed.')
    take_text=rationale
    if isinstance(record, dict):
        take_wins,take_cycles,take_losses=(record.get(k) for k in ('wins','completedCycles','losses'))
        take_valid=all(isinstance(v,int) and not isinstance(v,bool) and v>=0 for v in (take_wins,take_cycles,take_losses)) and take_wins+take_losses==take_cycles
        if take_valid:
            take_text=f'{take_wins} wins of {take_cycles} completed cycles.'
    st.markdown(f'<div class="dq-panel dq-blue"><div class="dq-headline">What matters is did you make money?</div><div class="dq-body" style="text-align:center;font-weight:750;color:#194F62">{escape(str(take_text))}</div></div>',unsafe_allow_html=True)
    if take_text!=rationale:
        st.caption(rationale)
    watch=profile.get('watch')
    if isinstance(watch,list) and watch:
        with st.expander('Three things worth watching'): watch_cards(watch[:3])
    if private_profile:
        direction=private_profile.get('direction')
        if isinstance(direction,str) and direction.strip(): st.caption('CORE WATCH · '+direction)
elif section=='Research':
    if public_profile:
        with st.expander('Go deeper · Free research',expanded=False):
            st.write(public_profile['research'])
            extra=records[ticker].get('whyResearch')
            if isinstance(extra,str) and extra.strip(): st.write(extra)
    if private_profile:
        st.caption('CORE INTELLIGENCE · Subscriber research')
        research_section(private_profile,'Business, mission and vision','business','mission','vision')
        research_section(private_profile,'Products and production','products','production')
        research_section(private_profile,'Strategy and future expectations','directives','strategy','direction','expectations','outlook')
        research_section(private_profile,'Competitive position','competition','competitivePosition')
        research_section(private_profile,'Financial condition and cash flow','financialHealth','financials')
        research_section(private_profile,'Growth catalysts and milestones','catalysts','growthDrivers','milestones')
        research_answers(private_profile)
        st.caption(str(private_profile.get('researchUpdatedAt') or 'Dated financial assertions require primary-source support.'))
    elif core_email: st.info('The expanded subscriber report for this stock is not yet installed. Public research above remains available.')
    else:
        with st.expander('Core Intelligence · Five questions answered'):
            for question in QUESTIONS: st.markdown(f'- {question}')
            st.caption('Answers and detailed analysis are reserved for verified Core access.')
elif section=='Portfolio':
    balance_note='\n\n$8.97 is a fictional demonstration balance.' if ticker in FREE else ''
    panel('WATCH MINE · MAKE YOUR OWN DECISIONS','Learn the research process','Compare business developments, historical cycles and risks. No connected brokerage, orders or real portfolio balances.'+balance_note,'blue')
    if private_profile:
        with st.expander('Investment considerations'): show_field(profile,'Investment considerations','investmentConsiderations','portfolioLesson')
elif section=='History':
    workbook_sales_panel(ticker)
    if ticker in FREE: history_view(ticker,records[ticker])
    elif private_profile: history_view(ticker,private_profile.get('history'),private=True)
    else: st.info('Verified workbook-derived historical figures are not available.')
elif section=='Charts':
    if core_email:
        from dooliniq_price_chart import render_stock_charts
        render_stock_charts(ticker)
    else:
        st.info('Charts are available to verified Core subscribers.')
else:
    panel('RISK CHECK','What could go wrong?','Historical wins do not eliminate investment risk.','blue')
    with st.expander('Review the risks'):
        show_risks(profile.get('riskItems') or profile.get('risks'))
        if private_profile: show_field(profile,'Warning signs','warningSigns','downsideCase')

if core_email:
    with st.expander('✓ Core access · Account'):
        st.success('Verified local Core session active.')
        if st.button('Sign out',key='core_sign_out'):
            core_auth.revoke_session(token)
            st.session_state.pop('core_session_token',None)
            st.session_state.core_universe='Free Five'
            st.rerun()
else:
    # Independent subscriber sign-in, above the purchase expander.
    if 'subscriber_signin_open' not in st.session_state:
        st.session_state.subscriber_signin_open = False
    if st.button('Already subscribed? Sign in',key='core_open_signin',use_container_width=True,
                 type='primary' if st.session_state.subscriber_signin_open else 'secondary'):
        st.session_state.subscriber_signin_open = not st.session_state.subscriber_signin_open

    if st.session_state.subscriber_signin_open:
        st.markdown('**Subscriber verification**')
        email=st.text_input('Stripe subscription email',key='core_subscriber_email',
                            placeholder='you@example.com').strip().lower()
        if st.button('Send one-time verification code',key='core_send_code',use_container_width=True):
            try:
                if not email:
                    st.warning('Enter your subscription email.')
                else:
                    message=core_auth.send_code(email,st.secrets['RESEND_API_KEY'])
                    st.session_state['core_pending_email']=email
                    st.info(message)
            except ValueError:
                st.error('Enter a valid email address.')
            except (RuntimeError, KeyError, OSError) as exc:
                    print(f"Subscriber verification failure type: {type(exc).__name__}", flush=True)

        # The code and verify button appear immediately on entering sign-in,
        # without an extra expander or hover. Revealing is optional.
        show_code=st.checkbox('Show six-digit code',key='core_show_code')
        with st.form('core_verify_form',clear_on_submit=False):
            entered_code=st.text_input('Six-digit code',max_chars=6,
                                       type='default' if show_code else 'password',
                                       key='core_verification_code')
            verify=st.form_submit_button('Verify and unlock Core',use_container_width=True)
        if verify:
            if not st.session_state.get('core_pending_email'):
                st.warning('Send a verification code to your subscription email first.')
            else:
                try:
                    new_token=core_auth.authenticate(
                        st.session_state['core_pending_email'],entered_code,
                        st.secrets['STRIPE_SECRET_KEY'])
                    if new_token:
                        st.session_state['core_session_token']=new_token
                        st.session_state.pop('core_pending_email',None)
                        st.session_state.subscriber_signin_open=False
                        st.rerun()
                    else:
                        st.error('No eligible TEST subscription or invalid code. Do not pay twice.')
                except (RuntimeError, KeyError, OSError, stripe.error.StripeError) as exc:
                    print(type(exc).__name__, flush=True)
                    st.error('Verification temporarily unavailable.')
        st.caption('One-time code: 10 minutes · Subscriber session: 120 minutes')

    with st.expander('🔒 Unlock Core 25 · $0.99/month or $9.99/year'):
        st.caption('Five Free Forever · Core research behind verified access')
        m,y=st.columns(2)
        with m:
            monthly=st.button('Monthly $0.99',key='v2_monthly',use_container_width=True)
        with y:
            annual=st.button('Annual $9.99',key='v2_annual',use_container_width=True)
        if monthly or annual:
            try:
                url=checkout(CORE_MONTHLY_PRICE_ID if monthly else CORE_ANNUAL_PRICE_ID)
                if url:
                    st.session_state['core_checkout_url']=url
                else:
                    st.warning('Stripe TEST credentials are unavailable.')
            except stripe.error.StripeError:
                st.error('Stripe TEST Checkout is unavailable.')
        if st.session_state.get('core_checkout_url'):
            st.link_button('Continue to Stripe Checkout',
                           st.session_state['core_checkout_url'],use_container_width=True)
        st.caption('LIVE subscription checkout. Payment is completed on Stripe.')
        st.markdown('Support: [X direct messages](https://x.com/FierceLionPrv28)')
st.caption('DoolinIQ · Educational research · No live prices or brokerage connection')
components.html("""<script>
const wait = 300000 - (Date.now() % 300000) + 800;
setTimeout(function(){ window.parent.location.reload(); }, wait);
</script>""", height=0)
