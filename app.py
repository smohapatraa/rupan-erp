import streamlit as st
import pandas as pd
from datetime import date
from core import auth
from core import sheets_db

# 1. Page Configuration (FORCE sidebar to be hidden)
st.set_page_config(
    page_title="Rupan Renewables ERP",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed"  # <--- Sidebar is GONE permanently
)

# ------------------------------------------------------------
# PREMIUM CSS: Hide all streamlit elements, build custom UI
# ------------------------------------------------------------
st.markdown("""
<style>
    /* Hide Sidebar, Header, Footer, MainMenu completely */
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="stHeader"] { display: none !important; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Main container spacing */
    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 2rem !important;
    }

    /* Glassmorphism KPI Cards */
    div[data-testid="metric-container"] {
        background: rgba(255, 255, 255, 0.9);
        border: 1px solid #e2e8f0;
        padding: 15px;
        border-radius: 12px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
        border-left: 5px solid #2e7d32;
    }
    div[data-testid="metric-container"] label {
        color: #64748b !important;
        font-weight: 600;
        font-size: 0.9rem;
        text-transform: uppercase;
    }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        color: #1e293b !important;
        font-weight: 700;
    }
    
    /* Style the Tabs (Our new Navigation) */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: transparent;
        border-bottom: 2px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: transparent;
        border-radius: 8px 8px 0px 0px;
        font-weight: 600;
        font-size: 1.05rem;
        color: #64748b;
        padding: 10px 20px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ffffff;
        color: #2e7d32 !important;
        border-bottom: 3px solid #2e7d32;
    }

    /* Login Box Styling */
    .login-container {
        background-color: #ffffff;
        padding: 2.5rem;
        border-radius: 16px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        border-top: 6px solid #2e7d32;
    }
</style>
""", unsafe_allow_html=True)

# 2. Initialize Session State
if "user" not in st.session_state:
    st.session_state["user"] = None

# 3. Login Screen
if st.session_state["user"] is None:
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        try:
            logo_col1, logo_col2, logo_col3 = st.columns([1, 2, 1])
            with logo_col2:
                st.image("logo.png", use_container_width=True) 
        except:
            pass 
            
        st.markdown("<p style='text-align: center; color: #64748b; font-size: 1.1em; margin-bottom: 2rem; margin-top: 1rem;'>Sustainable Energy Solutions for a Greener Tomorrow</p>", unsafe_allow_html=True)
        
        with st.container():
            st.markdown('<div class="login-container">', unsafe_allow_html=True)
            with st.form("login_form"):
                st.subheader("🔐 Enterprise Login")
                username = st.text_input("Username", placeholder="Enter username")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                st.write("")
                submit = st.form_submit_button("Sign In", use_container_width=True, type="primary")
                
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
                                st.error("Invalid username or password.")
            st.markdown('</div>', unsafe_allow_html=True)
                            
    st.stop()

# 4. Top Navigation Bar & Logout
user = st.session_state["user"]

col1, col2 = st.columns([8, 1])
with col1:
    st.markdown("<h2 style='margin:0; color: #1e5631;'>🌱 Rupan Renewables ERP</h2>", unsafe_allow_html=True)
with col2:
    if st.button("🚪 Logout", use_container_width=True):
        auth.logout()

st.markdown("<hr style='margin-top: 0;'>", unsafe_allow_html=True)

# ============================================================
# 5. TABS FOR NAVIGATION (Replaces Sidebar)
# ============================================================
tab_dash, tab_purch, tab_masters, tab_reports = st.tabs([
    "📊 Dashboard", 
    "🧾 Purchases", 
    "🗂️ Master Data", 
    "📈 Reports"
])

# ------------------------------------------------------------
# TAB 1: DASHBOARD
# ------------------------------------------------------------
with tab_dash:
    st.markdown("### 🎯 Dashboard Summary")
    
    @st.cache_data(ttl=300, show_spinner="Loading dashboard…")
    def load_dashboard_data():
        return (sheets_db.list_all("purchases"), sheets_db.list_all("purchase_items"))

    try:
        purchases, purchase_items = load_dashboard_data()
    except Exception as e:
        st.error(f"Failed to load data: {e}")
        st.stop()

    if not purchases:
        st.info("No purchases recorded yet.")
    else:
        df = pd.DataFrame(purchases)
        items_df = pd.DataFrame(purchase_items) if purchase_items else pd.DataFrame(columns=["Purchase ID", "Item", "Qty", "Moisture %", "Amount"])

        # Clean Data safely
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        df["Farm Name"] = df["Farm Name"].astype("string").str.strip()
        df["Total amount"] = pd.to_numeric(df.get("Total amount"), errors="coerce").fillna(0)
        df["Qty"] = pd.to_numeric(df.get("Qty"), errors="coerce").fillna(0)
        df["Year"] = pd.to_numeric(df.get("Year"), errors="coerce")
        df["Month"] = df["Month"].astype("string").str.strip()
        df["Employee Name"] = df.get("Employee Name", "Unknown").fillna("Unknown")
        df["Moisture %"] = pd.to_numeric(df.get("Moisture %"), errors="coerce").fillna(0)
        df["Transportation Amount"] = pd.to_numeric(df.get("Transportation Amount"), errors="coerce").fillna(0)

        # KPI CARDS
        k1, k2, k3, k4, k5 = st.columns(5)
        with k1: st.metric("🧾 Purchases", f"{len(df):,}")
        with k2: st.metric("💰 Amount", f"₹ {df['Total amount'].sum():,.0f}")
        with k3: st.metric("📦 Qty", f"{df['Qty'].sum():,.0f}")
        with k4: st.metric("🏞️ Farms", f"{df['Farm Name'].nunique()}")
        with k5: st.metric("🤝 Suppliers", f"{df['Party name'].nunique()}")

        st.markdown("---")
        st.markdown("#### 🕒 Recent Purchases")
        recent = df.sort_values("Date", ascending=False).head(10)[["Purchase ID", "Date", "Party name", "Farm Name", "Item", "Qty", "Total amount"]]
        recent["Date"] = recent["Date"].dt.strftime("%d-%b-%Y")
        st.dataframe(recent.style.format({"Qty": "{:,.2f}", "Total amount": "₹ {:,.2f}"}, na_rep=""), use_container_width=True, hide_index=True)

# ------------------------------------------------------------
# TAB 2: PURCHASES
# ------------------------------------------------------------
with tab_purch:
    st.markdown("### 🧾 Purchase Management")
    colA, colB = st.columns(2)
    with colA:
        st.info("**Add New Purchase**\n\nCreate a new multi-item purchase invoice.")
        st.page_link("pages/6_Purchase_Entry.py", label="Go to Purchase Entry", icon="➕")
    with colB:
        st.info("**Purchase Register**\n\nView, filter, and download purchase records.")
        st.page_link("pages/7_Purchase_Register.py", label="Go to Register", icon="📋")

# ------------------------------------------------------------
# TAB 3: MASTER DATA
# ------------------------------------------------------------
with tab_masters:
    st.markdown("### 🗂️ Master Data Management")
    m1, m2, m3 = st.columns(3)
    with m1:
        st.page_link("pages/1_Party_Master.py", label="Party Master", icon="🤝")
        st.page_link("pages/2_Item_Master.py", label="Item Master", icon="📦")
    with m2:
        st.page_link("pages/3_Transporter_Master.py", label="Transporter Master", icon="🚚")
        st.page_link("pages/4_Employee_Master.py", label="Employee Master", icon="👷")
    with m3:
        st.page_link("pages/5_Farm_Master.py", label="Farm Master", icon="🏞️")
        st.page_link("pages/8_User_Management.py", label="User Management", icon="👤")

# ------------------------------------------------------------
# TAB 4: REPORTS
# ------------------------------------------------------------
with tab_reports:
    st.markdown("### 📈 Reports & Analytics")
    r1, r2 = st.columns(2)
    with r1:
        st.info("**Daily Purchase Report**\n\nGenerate the daily PDF/Excel report.")
        st.page_link("pages/9_Daily_Purchase_Report.py", label="Go to Daily Report", icon="📅")
    with r2:
        st.info("**Download Data**\n\nExport filtered purchase data.")
        st.page_link("pages/8_Purchase_Register_Download.py", label="Download Register", icon="⬇️")
