import streamlit as st
import pandas as pd
from datetime import date
from core import auth
from core import sheets_db
import plotly.express as px
import plotly.graph_objects as go

# 1. Page Configuration
st.set_page_config(
    page_title="Rupan Renewables | Command Center",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed" # We use top nav now
)

# ============================================================
# PREMIUM CUSTOM CSS
# ============================================================
st.markdown("""
<style>
    /* Hide native sidebar and header for a clean app feel */
    [data-testid="stSidebar"] { display: none !important; }
    header { display: none !important; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Global Background */
    .stApp {
        background-color: #f4f7f6;
    }
    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 2rem !important;
    }

    /* KPI Cards */
    div[data-testid="metric-container"] {
        background: #ffffff;
        border: none;
        padding: 20px;
        border-radius: 16px;
        box-shadow: 0 8px 24px rgba(149, 157, 165, 0.1);
        border-left: 6px solid #2e7d32;
        transition: transform 0.2s ease;
    }
    div[data-testid="metric-container"]:hover {
        transform: translateY(-3px);
    }
    div[data-testid="metric-container"] label {
        color: #64748b !important;
        font-weight: 600;
        font-size: 0.85rem;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        color: #1e293b !important;
        font-weight: 800;
        font-size: 2rem;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 30px;
        background-color: transparent;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 40px;
        font-weight: 700;
        font-size: 1.05rem;
        color: #64748b;
        background: transparent;
        border-radius: 0;
    }
    .stTabs [aria-selected="true"] {
        color: #2e7d32 !important;
        border-bottom: 4px solid #2e7d32;
    }

    /* Login Box */
    .login-container {
        background-color: #ffffff;
        padding: 3rem;
        border-radius: 20px;
        box-shadow: 0 20px 40px rgba(0,0,0,0.08);
        border-top: 8px solid #2e7d32;
        text-align: center;
    }
    
    /* Page Links */
    .stPageLink {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 15px;
        border-radius: 12px;
        text-align: center;
        font-weight: 600;
        color: #1e293b;
        transition: 0.3s;
    }
    .stPageLink:hover {
        border-color: #2e7d32;
        color: #2e7d32;
        box-shadow: 0 4px 12px rgba(46, 125, 50, 0.1);
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# LOGIN / AUTH
# ============================================================
if "user" not in st.session_state:
    st.session_state["user"] = None

if st.session_state["user"] is None:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.write("")
        st.write("")
        try:
            st.image("logo.png", use_container_width=True) 
        except:
            pass 
            
        st.markdown("<h2 style='text-align: center; color: #1e5631; font-weight: 800;'>Rupan Renewables</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #64748b; margin-bottom: 2rem;'>Enterprise Command Center</p>", unsafe_allow_html=True)
        
        with st.container():
            st.markdown('<div class="login-container">', unsafe_allow_html=True)
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter username")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                st.write("")
                submit = st.form_submit_button("Secure Sign In", use_container_width=True, type="primary")
                
                if submit:
                    if not username or not password:
                        st.error("Please enter both username and password.")
                    else:
                        with st.spinner("Authenticating..."):
                            user = auth.login(username, password)
                            if user:
                                st.session_state["user"] = user
                                st.rerun()
                            else:
                                st.error("Invalid credentials.")
            st.markdown('</div>', unsafe_allow_html=True)
    st.stop()

user = st.session_state["user"]

# ============================================================
# TOP NAVIGATION HEADER
# ============================================================
col1, col2 = st.columns([8, 2])
with col1:
    st.markdown("<h2 style='margin:0; color: #1e5631; font-weight: 800;'>🌱 Rupan Renewables</h2>", unsafe_allow_html=True)
    st.caption(f"Welcome back, **{user.get('Username')}** | Role: {user.get('Role')}")
with col2:
    if st.button("🚪 Logout", use_container_width=True):
        auth.logout()

# Quick Actions (Replaces Sidebar)
st.markdown("<hr style='margin: 10px 0; border-color: #e2e8f0;'>", unsafe_allow_html=True)
qa1, qa2, qa3, qa4, qa5 = st.columns(5)
with qa1: st.page_link("pages/6_Purchase_Entry.py", label="➕ New Purchase", icon="🛒")
with qa2: st.page_link("pages/7_Purchase_Register.py", label="📋 Register", icon="📑")
with qa3: st.page_link("pages/9_Daily_Purchase_Report.py", label="📅 Daily Report", icon="📊")
with qa4: st.page_link("pages/1_Party_Master.py", label="🤝 Parties", icon="👥")
with qa5: st.page_link("pages/2_Item_Master.py", label="📦 Items", icon="🏷️")

st.markdown("<br>", unsafe_allow_html=True)

# ============================================================
# DATA LOADING
# ============================================================
@st.cache_data(ttl=300, show_spinner="Connecting to database…")
def load_dashboard_data():
    return (sheets_db.list_all("purchases"), sheets_db.list_all("purchase_items"))

try:
    purchases, purchase_items = load_dashboard_data()
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

if not purchases:
    st.info("No purchases recorded yet.")
    st.stop()

df = pd.DataFrame(purchases)
items_df = pd.DataFrame(purchase_items) if purchase_items else pd.DataFrame(columns=["Purchase ID", "Item", "Qty", "Moisture %", "Amount"])

# Clean Data
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df["Farm Name"] = df["Farm Name"].astype("string").str.strip()
df["Total amount"] = pd.to_numeric(df.get("Total amount"), errors="coerce").fillna(0)
df["Amount"] = pd.to_numeric(df.get("Amount"), errors="coerce").fillna(0)
df["Qty"] = pd.to_numeric(df.get("Qty"), errors="coerce").fillna(0)
df["Year"] = pd.to_numeric(df.get("Year"), errors="coerce")
df["Month"] = df["Month"].astype("string").str.strip()
df["Employee Name"] = df.get("Employee Name", "Unknown").fillna("Unknown")
df["Moisture %"] = pd.to_numeric(df.get("Moisture %"), errors="coerce").fillna(0)
df["Transportation Amount"] = pd.to_numeric(df.get("Transportation Amount"), errors="coerce").fillna(0)
df["Other Charges"] = pd.to_numeric(df.get("Other Charges"), errors="coerce").fillna(0)

# ============================================================
# MAIN TABS
# ============================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Executive Summary", 
    "👷 Team Analytics", 
    "🏢 Supplier & Cost Matrix", 
    "📅 Monthly P&L Breakdown"
])

# ------------------------------------------------------------
# TAB 1: EXECUTIVE SUMMARY
# ------------------------------------------------------------
with tab1:
    # Top KPI Row
    k1, k2, k3, k4 = st.columns(4)
    
    total_qty = df["Qty"].sum()
    total_cost = df["Total amount"].sum()
    avg_moisture = (df["Moisture %"] * df["Qty"]).sum() / total_qty if total_qty > 0 else 0
    dry_qty = total_qty * (1 - (avg_moisture / 100))
    avg_dry_cost = total_cost / dry_qty if dry_qty > 0 else 0

    with k1: st.metric("📦 Total Procured (MT)", f"{total_qty/1000:,.2f}")
    with k2: st.metric("💰 Total Cost (₹)", f"₹{total_cost/100000:,.2f} Lakhs")
    with k3: st.metric("💧 Avg Moisture", f"{avg_moisture:.2f}%")
    with k4: st.metric("🌿 Dry Matter Cost", f"₹{avg_dry_cost:,.2f}/kg")

    st.markdown("<br>", unsafe_allow_html=True)

    # Charts Row
    c1, c2 = st.columns([7, 5])
    
    with c1:
        st.markdown("#### Procurement Trend")
        trend_df = df.dropna(subset=["Date"]).copy()
        trend_df["Month_Year"] = trend_df["Date"].dt.strftime("%b %Y")
        trend_grouped = trend_df.groupby("Month_Year").agg(
            Qty=("Qty", "sum"),
            Cost=("Total amount", "sum")
        ).reset_index()
        
        fig = px.area(
            trend_grouped, x="Month_Year", y="Cost", 
            title="Monthly Spend", 
            markers=True,
            color_discrete_sequence=["#2e7d32"]
        )
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
            xaxis_title="", yaxis_title="Amount (₹)",
            margin=dict(l=0, r=0, t=30, b=0)
        )
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown("#### Farm Distribution")
        farm_df = df.groupby("Farm Name")["Qty"].sum().reset_index()
        fig = px.pie(
            farm_df, values="Qty", names="Farm Name", hole=0.6,
            color_discrete_sequence=px.colors.sequential.Greens_r
        )
        fig.update_layout(
            margin=dict(l=0, r=0, t=30, b=0),
            plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)"
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig, use_container_width=True)

# ------------------------------------------------------------
# TAB 2: TEAM ANALYTICS (EMPLOYEES)
# ------------------------------------------------------------
with tab2:
    st.markdown("#### 👷 Employee Performance Matrix")
    emp_rows = []
    for emp, group in df.groupby("Employee Name"):
        if not emp or emp in ("None", "Unknown"): continue
        qty = group["Qty"].sum()
        if qty == 0: continue
        
        amt = group["Total amount"].sum()
        frt = group["Transportation Amount"].sum()
        moist = (group["Moisture %"] * group["Qty"]).sum() / qty
        
        avg_c = amt / qty
        frt_c = frt / qty
        tot_c = avg_c + frt_c
        dry_c = tot_c / (1 - (moist/100)) if moist < 100 else 0
        
        emp_rows.append({
            "Employee": emp,
            "Qty (MT)": qty / 1000,
            "Moisture %": moist,
            "Base Cost/kg": avg_c,
            "Freight/kg": frt_c,
            "Total Cost/kg": tot_c,
            "Dry Cost/kg": dry_c
        })
        
    if emp_rows:
        emp_df = pd.DataFrame(emp_rows).sort_values("Qty (MT)", ascending=False)
        st.dataframe(
            emp_df.style.background_gradient(subset=["Moisture %"], cmap="Reds")
                       .background_gradient(subset=["Dry Cost/kg"], cmap="Greens_r")
                       .format({"Qty (MT)": "{:,.2f}", "Moisture %": "{:.2f}%", "Base Cost/kg": "₹{:.2f}", "Freight/kg": "₹{:.2f}", "Total Cost/kg": "₹{:.2f}", "Dry Cost/kg": "₹{:.2f}"}),
            use_container_width=True, hide_index=True, height=400
        )

# ------------------------------------------------------------
# TAB 3: SUPPLIER & COST MATRIX
# ------------------------------------------------------------
with tab3:
    st.markdown("#### 🏢 Supplier Landed Cost Analysis")
    supp_rows = []
    for party, group in df.groupby("Party name"):
        if not party or party == "None": continue
        qty = group["Qty"].sum()
        if qty == 0: continue
        
        amt = group["Amount"].sum()
        frt = group["Transportation Amount"].sum()
        oth = group["Other Charges"].sum()
        moist = (group["Moisture %"] * group["Qty"]).sum() / qty
        
        pur_c = amt / qty
        frt_c = frt / qty
        oth_c = oth / qty
        tot_c = pur_c + frt_c + oth_c
        dry_c = tot_c / (1 - (moist/100)) if moist < 100 else 0
        
        supp_rows.append({
            "Supplier": party,
            "Qty (MT)": qty / 1000,
            "Moisture %": moist,
            "Purchase/kg": pur_c,
            "Freight/kg": frt_c,
            "Other/kg": oth_c,
            "Total Cost/kg": tot_c,
            "Dry Cost/kg": dry_c
        })
        
    if supp_rows:
        supp_df = pd.DataFrame(supp_rows).sort_values("Dry Cost/kg", ascending=False)
        st.dataframe(
            supp_df.style.background_gradient(subset=["Dry Cost/kg"], cmap="Reds")
                       .format({"Qty (MT)": "{:,.2f}", "Moisture %": "{:.2f}%", "Purchase/kg": "₹{:.2f}", "Freight/kg": "₹{:.2f}", "Other/kg": "₹{:.2f}", "Total Cost/kg": "₹{:.2f}", "Dry Cost/kg": "₹{:.2f}"}),
            use_container_width=True, hide_index=True, height=400
        )

# ------------------------------------------------------------
# TAB 4: MONTHLY P&L BREAKDOWN (Your Excel Sheet)
# ------------------------------------------------------------
with tab4:
    st.markdown("### 📅 Monthly Detailed Breakdown")
    
    # Filters
    mc1, mc2 = st.columns(2)
    with mc1:
        rep_year = st.selectbox("Select Year", sorted(df["Year"].dropna().unique().tolist(), reverse=True))
    with mc2:
        month_names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        # Default to latest month in data
        latest_month = df["Month"].iloc[0] if not df.empty else "October"
        rep_month = st.selectbox("Select Month", month_names, index=month_names.index(latest_month) if latest_month in month_names else 0)

    mdf = df[(df["Year"] == rep_year) & (df["Month"] == rep_month)].copy()

    if mdf.empty:
        st.warning(f"No data found for {rep_month} {rep_year}.")
    else:
        # The detailed table from your screenshot
        supp_rows = []
        for party, group in mdf.groupby("Party name"):
            if not party or party == "None": continue
            qty = group["Qty"].sum()
            if qty == 0: continue
            
            amt = group["Amount"].sum()
            frt = group["Transportation Amount"].sum()
            oth = group["Other Charges"].sum()
            moist = (group["Moisture %"] * group["Qty"]).sum() / qty
            
            pur_c = amt / qty
            frt_c = frt / qty
            oth_c = oth / qty
            tot_c = pur_c + frt_c + oth_c
            dry_c = tot_c / (1 - (moist/100)) if moist < 100 else 0
            
            supp_rows.append({
                "SUPPLIER": party,
                "Qty(Tonne)": qty / 1000,
                "Moist %": moist,
                "PURCHASE/kg": pur_c,
                "FRT/kg": frt_c,
                "OTHER/kg": oth_c,
                "TOTAL COST/kg": tot_c,
                "EFFECTIVE COST": dry_c,
                "PURCHASE AMT": amt,
                "FRT AMT": frt,
                "OTHER AMT": oth,
            })
            
        if supp_rows:
            mdf_display = pd.DataFrame(supp_rows)
            st.dataframe(
                mdf_display.style.format({
                    "Qty(Tonne)": "{:,.2f}", "Moist %": "{:.2f}%", 
                    "PURCHASE/kg": "₹{:.2f}", "FRT/kg": "₹{:.2f}", "OTHER/kg": "₹{:.2f}",
                    "TOTAL COST/kg": "₹{:.2f}", "EFFECTIVE COST": "₹{:.2f}",
                    "PURCHASE AMT": "₹{:,.2f}", "FRT AMT": "₹{:,.2f}", "OTHER AMT": "₹{:,.2f}"
                }),
                use_container_width=True, hide_index=True
            )
