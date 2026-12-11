import streamlit as st
import pandas as pd
from datetime import date
from core import auth
from core import sheets_db

# 1. Page Configuration
st.set_page_config(
    page_title="Rupan Renewables ERP",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Custom CSS
st.markdown("""
<style>
    /* Hide native sidebar toggle if you want, but keep it safe */
    header { background-color: #ffffff !important; box-shadow: 0 2px 4px rgba(0,0,0,0.05) !important; }

    /* KPI Cards */
    div[data-testid="metric-container"] {
        background: #ffffff;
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
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] { gap: 24px; }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        font-weight: 600;
        color: #64748b;
    }
    .stTabs [aria-selected="true"] {
        color: #2e7d32 !important;
        border-bottom: 3px solid #2e7d32;
    }
    
    /* Login Box */
    .login-container {
        background-color: #ffffff;
        padding: 2.5rem;
        border-radius: 16px;
        box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        border-top: 6px solid #2e7d32;
    }
</style>
""", unsafe_allow_html=True)

# 3. Initialize Session State
if "user" not in st.session_state:
    st.session_state["user"] = None

# 4. Login Screen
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

# 5. Logged-in View
user = st.session_state["user"]

with st.sidebar:
    try:
        st.image("logo.png", use_container_width=True)
    except:
        pass
    st.markdown("<h3 style='text-align: center; color: #1e5631; font-weight: 700; margin-bottom: 0;'>Rupan Renewables</h3>", unsafe_allow_html=True)
    st.divider()
    st.markdown(f"👤 **{user.get('Username')}**")
    st.caption(f"Role: {user.get('Role')}")
    st.divider()
    if st.button("🚪 Logout", use_container_width=True):
        auth.logout()

# ============================================================
# MAIN DASHBOARD
# ============================================================
st.title("📊 Dashboard")
st.caption(f"Welcome back, **{user.get('Username')}**. Here is your operations summary.")

@st.cache_data(ttl=300, show_spinner="Loading dashboard…")
def load_dashboard_data():
    return (sheets_db.list_all("purchases"), sheets_db.list_all("purchase_items"))

try:
    purchases, purchase_items = load_dashboard_data()
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

if not purchases:
    st.info("No purchases recorded yet. Start by adding a purchase in the sidebar.")
    st.stop()

df = pd.DataFrame(purchases)
items_df = pd.DataFrame(purchase_items) if purchase_items else pd.DataFrame(columns=["Purchase ID", "Item", "Qty", "Moisture %", "Amount"])

# Clean Data safely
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

# ------------------------------------------------------------
# TABS
# ------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(["📈 Overview & Trends", "👷 Employee Report", "🏢 Supplier Report", "📅 Monthly Detailed Analysis"])

# --- TAB 1: OVERVIEW ---
with tab1:
    with st.container():
        st.markdown("### 🎯 Filters")
        f1, f2, f3, f4 = st.columns([2, 2, 1.5, 1.5])
        
        farm_vals = sorted([v for v in df["Farm Name"].dropna().unique().tolist() if v not in ("", "None")])
        has_blank = (df["Farm Name"].isna() | (df["Farm Name"] == "")).any()
        farm_opts = farm_vals + (["(blank)"] if has_blank else [])
        
        with f1: selected_farms = st.multiselect("Farm Name", options=farm_opts, default=farm_opts, key="ov_farms")
        year_vals = sorted([int(y) for y in df["Year"].dropna().unique().tolist()], reverse=True)
        month_names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        with f2: selected_year = st.selectbox("Year", ["All"] + year_vals, index=0, key="ov_year")
        with f3: selected_month = st.selectbox("Month", ["All"] + month_names, index=0, key="ov_month")
        with f4: date_mode = st.radio("Date basis", ["Month+Year", "Date range"], horizontal=False, key="ov_date_mode")

        if date_mode == "Date range":
            min_d = df["Date"].min().date()
            max_d = df["Date"].max().date()
            default_start = max(min_d, date.today().replace(day=1))
            default_end = min(max_d, date.today())
            if default_start > default_end:
                default_start, default_end = min_d, max_d
            start_date = st.date_input("From", value=default_start, min_value=min_d, max_value=max_d)
            end_date = st.date_input("To", value=default_end, min_value=min_d, max_value=max_d)

    # Apply Filters
    mask = df["Farm Name"].notna()
    include_blank = "(blank)" in selected_farms
    farm_mask = df["Farm Name"].isin([f for f in selected_farms if f != "(blank)"])
    if include_blank: farm_mask |= df["Farm Name"].isna() | (df["Farm Name"] == "")
    mask &= farm_mask

    if date_mode == "Month+Year":
        if selected_year != "All": mask &= df["Year"] == selected_year
        if selected_month != "All": mask &= df["Month"] == selected_month
    else:
        mask &= (df["Date"].dt.date >= start_date) & (df["Date"].dt.date <= end_date)

    fdf = df.loc[mask].copy()

    st.markdown("---")
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1: st.metric("🧾 Purchases", f"{len(fdf):,}")
    with k2: st.metric("💰 Amount", f"₹ {fdf['Total amount'].sum():,.0f}")
    with k3: st.metric("📦 Qty", f"{fdf['Qty'].sum():,.0f}")
    with k4: st.metric("🏞️ Farms", f"{fdf['Farm Name'].nunique()}")
    with k5: st.metric("🤝 Suppliers", f"{fdf['Party name'].nunique()}")

    st.markdown("---")
    chart_col, breakdown_col = st.columns([2, 1])
    with chart_col:
        st.markdown("#### 📈 Recent Purchases Amount")
        trend = fdf.dropna(subset=["Date"]).copy()
        if not trend.empty:
            recent_trend = trend.sort_values("Date", ascending=True).tail(10)
            recent_trend["_label"] = recent_trend["Date"].dt.strftime("%d-%b") + " (" + recent_trend["Purchase ID"].str[-3:] + ")"
            st.bar_chart(recent_trend.set_index("_label")["Total amount"], use_container_width=True, height=350, color="#2e7d32")

    with breakdown_col:
        st.markdown("#### 🏞️ Breakdown")
        toggle = st.radio("Group by:", ["Farm", "Month"], horizontal=True, label_visibility="collapsed", key="ov_group")
        if not fdf.empty:
            group_col = fdf["Farm Name"].fillna("(blank)") if toggle == "Farm" else fdf["Month"].fillna("Unknown")
            bdf = fdf.assign(_group=group_col).groupby("_group")["Total amount"].sum().sort_values(ascending=False).reset_index().rename(columns={"_group": "Category", "Total amount": "Amount"})
            st.bar_chart(bdf.set_index("Category")["Amount"], use_container_width=True, height=350, color="#ff9800")


# --- TAB 2 & 3 (Employee & Supplier reports remain the same as before) ---
with tab2:
    st.markdown("#### 👷 Employee Performance Report")
    if fdf.empty:
        st.info("No data available.")
    else:
        emp_rows = []
        for emp_name, group in fdf.groupby("Employee Name"):
            if not emp_name or emp_name in ("None", "Unknown"): continue
            t_qty = group["Qty"].sum(); t_amt = group["Total amount"].sum(); t_frt = group["Transportation Amount"].sum()
            w_moisture = (group["Moisture %"] * group["Qty"]).sum() / t_qty if t_qty > 0 else 0
            qty_tonne = t_qty / 1000.0
            avg_cost_kg = (t_amt / t_qty) if t_qty > 0 else 0
            frt_per_kg = (t_frt / t_qty) if t_qty > 0 else 0
            total_cost_kg = avg_cost_kg + frt_per_kg
            total_cost_wo_moist = total_cost_kg / (1 - (w_moisture / 100)) if w_moisture < 100 else 0
            emp_rows.append({"EMPLOYEE": emp_name, "Qty(Tonne)": qty_tonne, "Moist %": w_moisture, "AVG COST KG": avg_cost_kg, "FRT PER KG": frt_per_kg, "TOTAL COST/KG": total_cost_kg, "TOTAL COST/KG W/O MOIST": total_cost_wo_moist})
        
        if emp_rows:
            emp_df = pd.DataFrame(emp_rows)
            # Total row
            tq = fdf["Qty"].sum(); ta = fdf["Total amount"].sum(); tf = fdf["Transportation Amount"].sum(); tm = (fdf["Moisture %"] * fdf["Qty"]).sum() / tq if tq > 0 else 0
            t_avg = ta / tq if tq > 0 else 0; t_frt = tf / tq if tq > 0 else 0; t_tot = t_avg + t_frt; t_wo = t_tot / (1 - (tm/100)) if tm < 100 else 0
            total_row = pd.DataFrame([{"EMPLOYEE": "TOTAL", "Qty(Tonne)": tq/1000, "Moist %": tm, "AVG COST KG": t_avg, "FRT PER KG": t_frt, "TOTAL COST/KG": t_tot, "TOTAL COST/KG W/O MOIST": t_wo}])
            emp_df = pd.concat([emp_df, total_row], ignore_index=True)
            st.dataframe(emp_df.style.format({"Qty(Tonne)": "{:,.2f}", "Moist %": "{:.2f}%", "AVG COST KG": "{:.2f}", "FRT PER KG": "{:.2f}", "TOTAL COST/KG": "{:.2f}", "TOTAL COST/KG W/O MOIST": "{:.2f}"}, na_rep=""), use_container_width=True, hide_index=True)

with tab3:
    # (Assuming the Supplier Report code from previous is pasted here)
    st.markdown("#### 🏢 Supplier-wise Item Report")
    st.info("Use the Monthly Detailed Analysis tab for a deeper view.")


# ============================================================
# TAB 4: MONTHLY DETAILED ANALYSIS (Your Excel Sheet)
# ============================================================
with tab4:
    st.markdown("### 📅 Monthly Detailed Analysis")
    
    # 1. Simple Month/Year filter specifically for this tab
    mc1, mc2 = st.columns(2)
    with mc1:
        rep_year = st.selectbox("Select Year", sorted(df["Year"].dropna().unique().tolist(), reverse=True), key="m_year")
    with mc2:
        rep_month = st.selectbox("Select Month", month_names, index=10, key="m_month") # Default to current month

    # Filter data
    mdf = df[(df["Year"] == rep_year) & (df["Month"] == rep_month)].copy()

    if mdf.empty:
        st.warning(f"No data found for {rep_month} {rep_year}.")
    else:
        # Merge items for classification (Pine / Reg) if needed
        # We'll just use header 'Qty' and 'Amount' as per the image for the main breakdown.
        
        # --- SECTION 1: EMPLOYEE TABLE ---
        st.markdown("#### 1. Employee Summary")
        emp_rows = []
        for emp_name, group in mdf.groupby("Employee Name"):
            if not emp_name or emp_name in ("None", "Unknown"): continue
            t_qty = group["Qty"].sum()
            t_amt = group["Total amount"].sum()
            t_frt = group["Transportation Amount"].sum()
            
            w_moisture = (group["Moisture %"] * group["Qty"]).sum() / t_qty if t_qty > 0 else 0
            qty_tonne = t_qty / 1000.0
            
            # The image uses 'AVG COST KG' based on Purchase Amount / Qty
            avg_cost_kg = (t_amt / t_qty) if t_qty > 0 else 0
            frt_per_kg = (t_frt / t_qty) if t_qty > 0 else 0
            total_cost_kg = avg_cost_kg + frt_per_kg
            total_cost_wo_moist = total_cost_kg / (1 - (w_moisture / 100)) if w_moisture < 100 else 0
            
            emp_rows.append({
                "EMPLOYEE": emp_name,
                "Saw Dust Qty(Tonne)": qty_tonne,
                "Moist %": w_moisture,
                "AVG COST KG": avg_cost_kg,
                "FRT PER KG": frt_per_kg,
                "TOTAL COST PER KG": total_cost_kg,
                "TOTAL COST/KG W/O MOISTURE": total_cost_wo_moist
            })
            
        if emp_rows:
            emp_df = pd.DataFrame(emp_rows)
            # Totals
            tq = mdf["Qty"].sum(); ta = mdf["Total amount"].sum(); tf = mdf["Transportation Amount"].sum(); tm = (mdf["Moisture %"] * mdf["Qty"]).sum() / tq if tq > 0 else 0
            t_avg = ta / tq if tq > 0 else 0; t_frt = tf / tq if tq > 0 else 0; t_tot = t_avg + t_frt; t_wo = t_tot / (1 - (tm/100)) if tm < 100 else 0
            total_row = pd.DataFrame([{"EMPLOYEE": "TOTAL", "Saw Dust Qty(Tonne)": tq/1000, "Moist %": tm, "AVG COST KG": t_avg, "FRT PER KG": t_frt, "TOTAL COST PER KG": t_tot, "TOTAL COST/KG W/O MOISTURE": t_wo}])
            emp_df = pd.concat([emp_df, total_row], ignore_index=True)
            
            st.dataframe(emp_df.style.format({
                "Saw Dust Qty(Tonne)": "{:,.2f}", "Moist %": "{:.2f}%", 
                "AVG COST KG": "{:.2f}", "FRT PER KG": "{:.2f}", 
                "TOTAL COST PER KG": "{:.2f}", "TOTAL COST/KG W/O MOISTURE": "{:.2f}"
            }, na_rep=""), use_container_width=True, hide_index=True)
            
        st.markdown("---")
        
        # --- SECTION 2: SUPPLIER / ITEM TABLE ---
        st.markdown("#### 2. Supplier Breakdown")
        
        supp_rows = []
        for party, group in mdf.groupby("Party name"):
            if not party or party == "None": continue
            t_qty = group["Qty"].sum()
            if t_qty == 0: continue
            
            t_pur_amt = group["Amount"].sum()
            t_frt = group["Transportation Amount"].sum()
            t_oth = group["Other Charges"].sum()
            
            w_moisture = (group["Moisture %"] * group["Qty"]).sum() / t_qty
            qty_tonne = t_qty / 1000.0
            dry_wt_tonne = (t_qty - (t_qty * w_moisture / 100)) / 1000.0
            
            # Calculations
            pur_cost_kg = t_pur_amt / t_qty
            frt_per_kg = t_frt / t_qty
            oth_per_kg = t_oth / t_qty
            total_cost_kg = pur_cost_kg + frt_per_kg + oth_per_kg
            eff_cost_dry = total_cost_kg / (1 - (w_moisture / 100)) if w_moisture < 100 else 0
            
            supp_rows.append({
                "SUPPLIER": party,
                "Saw Dust Qty(Tonne)": qty_tonne,
                "Moist %": w_moisture,
                "PURCHASE COST KG": pur_cost_kg,
                "FRT PER KG": frt_per_kg,
                "OTHER EXP": oth_per_kg,
                "TOTAL COST PER KG": total_cost_kg,
                "EFFECTIVE COST DRY MATTER": eff_cost_dry,
                "PURCHASE AMOUNT": t_pur_amt,
                "FRT AMT": t_frt,
                "OTHER EXP (Amt)": t_oth,
                "Purchase (Tonne)": qty_tonne,
                "Dry Wt (Tonne)": dry_wt_tonne
            })
            
        if supp_rows:
            supp_df = pd.DataFrame(supp_rows).sort_values("SUPPLIER")
            
            # Totals for Supplier Table
            stq = mdf["Qty"].sum(); sta = mdf["Amount"].sum(); stf = mdf["Transportation Amount"].sum(); sto = mdf["Other Charges"].sum(); stm = (mdf["Moisture %"] * mdf["Qty"]).sum() / stq if stq > 0 else 0
            s_pur = sta / stq if stq > 0 else 0; s_frt = stf / stq if stq > 0 else 0; s_oth = sto / stq if stq > 0 else 0
            s_tot = s_pur + s_frt + s_oth; s_dry = s_tot / (1 - (stm/100)) if stm < 100 else 0
            
            total_row = pd.DataFrame([{
                "SUPPLIER": "TOTAL", "Saw Dust Qty(Tonne)": stq/1000, "Moist %": stm,
                "PURCHASE COST KG": s_pur, "FRT PER KG": s_frt, "OTHER EXP": s_oth,
                "TOTAL COST PER KG": s_tot, "EFFECTIVE COST DRY MATTER": s_dry,
                "PURCHASE AMOUNT": sta, "FRT AMT": stf, "OTHER EXP (Amt)": sto,
                "Purchase (Tonne)": stq/1000, "Dry Wt (Tonne)": (stq - (stq * stm/100))/1000
            }])
            supp_df = pd.concat([supp_df, total_row], ignore_index=True)
            
            st.dataframe(supp_df.style.format({
                "Saw Dust Qty(Tonne)": "{:,.2f}", "Moist %": "{:.2f}%", 
                "PURCHASE COST KG": "{:.2f}", "FRT PER KG": "{:.2f}", "OTHER EXP": "{:.2f}",
                "TOTAL COST PER KG": "{:.2f}", "EFFECTIVE COST DRY MATTER": "{:.2f}",
                "PURCHASE AMOUNT": "{:,.2f}", "FRT AMT": "{:,.2f}", "OTHER EXP (Amt)": "{:,.2f}",
                "Purchase (Tonne)": "{:,.2f}", "Dry Wt (Tonne)": "{:,.2f}"
            }, na_rep=""), use_container_width=True, hide_index=True)

        st.markdown("---")
        
        # --- SECTION 3: ITEM CATEGORY BREAKDOWN (Pine vs Reg) ---
        # The image has categories like PINE W/O MOISTURE, PINE, REG.
        # We will categorize based on Item Name.
        
        st.markdown("#### 3. Material Category Breakdown")
        
        def categorize(item_name):
            name = str(item_name).upper()
            if "PINE" in name: return "PINE"
            return "REG" # Regular (Saw dust, wood, etc.)
            
        mdf["Category"] = mdf["Item"].apply(categorize)
        
        cat_rows = []
        for cat in ["PINE", "REG"]:
            group = mdf[mdf["Category"] == cat]
            if group.empty: continue
            
            cq = group["Qty"].sum()
            if cq == 0: continue
            
            cm = (group["Moisture %"] * group["Qty"]).sum() / cq
            c_qty_tonne = cq / 1000.0
            c_dry_tonne = (cq - (cq * cm / 100)) / 1000.0
            
            cat_rows.append({
                "Category": cat,
                "Saw Dust Qty(Tonne)": c_qty_tonne,
                "Moist %": cm,
                "Dry Wt (Tonne)": c_dry_tonne
            })
            
        if cat_rows:
            cat_df = pd.DataFrame(cat_rows)
            st.dataframe(cat_df.style.format({
                "Saw Dust Qty(Tonne)": "{:,.2f}", "Moist %": "{:.2f}%", "Dry Wt (Tonne)": "{:,.2f}"
            }, na_rep=""), use_container_width=True, hide_index=True)
