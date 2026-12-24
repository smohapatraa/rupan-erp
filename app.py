import streamlit as st
import pandas as pd
import numpy as np
import io
from core import auth
from core import sheets_db
import plotly.express as px

# 1. Page Configuration
st.set_page_config(
    page_title="Rupan Renewables | Cost & Command Center",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============================================================
# PREMIUM CUSTOM CSS
# ============================================================
st.markdown("""
<style>
    [data-testid="stSidebar"] { display: none !important; }
    header { display: none !important; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .stApp { background-color: #f4f7f6; }
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
    }

    /* KPI Cards */
    div[data-testid="metric-container"] {
        background: #ffffff;
        border: none;
        padding: 16px;
        border-radius: 14px;
        box-shadow: 0 6px 18px rgba(149, 157, 165, 0.1);
        border-left: 6px solid #2e7d32;
    }
    div[data-testid="metric-container"] label {
        color: #64748b !important;
        font-weight: 600;
        font-size: 0.82rem;
        text-transform: uppercase;
    }
    div[data-testid="metric-container"] div[data-testid="stMetricValue"] {
        color: #1e293b !important;
        font-weight: 800;
        font-size: 1.6rem;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
        background-color: transparent;
        border-bottom: 2px solid #e2e8f0;
        padding-bottom: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 40px;
        font-weight: 700;
        font-size: 0.98rem;
        color: #64748b;
        background: transparent;
    }
    .stTabs [aria-selected="true"] {
        color: #2e7d32 !important;
        border-bottom: 4px solid #2e7d32;
    }

    /* Login Box */
    .login-container {
        background-color: #ffffff;
        padding: 2.5rem;
        border-radius: 20px;
        box-shadow: 0 20px 40px rgba(0,0,0,0.08);
        border-top: 8px solid #2e7d32;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# HELPERS: EXCEL & REPORT DESIGNER STYLER
# ============================================================
def to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Report") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buf.getvalue()

def style_cost_sheet(df: pd.DataFrame, fmt_dict: dict, is_supplier_sheet: bool = False):
    """
    Professional Excel-like grid designer:
    - Dark green header with crisp grid borders
    - Zebra striping for data rows
    - Distinct Total & Category summary rows at bottom
    - Red/Green variance coloring for Var vs Target
    - Vertical section dividers
    """
    section_start_cols = {
        "PURCHASE COST KG",
        "PURCHASE AMT",
        "PURCHASE AMT",
        "Process loss %",
        "PURCHASE/kg",
    }

    def row_style(row):
        styles = []
        row_idx = int(row.name) if hasattr(row, "name") and str(row.name).isdigit() else 0
        first = str(row.iloc[0]).strip().upper() if len(row) > 0 else ""
        supplier_val = str(row.get("SUPPLIER", "")).strip().upper()
        type_val = str(row.get("TYPE", "")).strip().upper()

        # Identify summary rows
        is_total = (
            supplier_val == "TOTAL"
            or first == "TOTAL"
            or "GRAND TOTAL" in first
        )
        is_cat = (
            supplier_val in {"PINE(WET)", "PINE(DRY)", "REG", "PINE", "PLY CHILKA", "RICE HUSK"}
            or first in {"PINE(WET)", "PINE(DRY)", "REG", "PINE", "MONTHLY", "PLY CHILKA"}
            or "PINE" in first and "TOTAL" not in first
            or first == "REG"
        )

        # Base row style
        if is_total:
            base = (
                "font-weight: 800 !important; "
                "background-color: #c8e6c9 !important; "
                "color: #064e3b !important; "
                "border-top: 3px solid #065f46 !important; "
                "border-bottom: 3px solid #065f46 !important; "
                "font-size: 12.5px !important;"
            )
        elif is_cat:
            base = (
                "font-weight: 700 !important; "
                "background-color: #e8f5e9 !important; "
                "color: #065f46 !important; "
                "border-top: 1.5px solid #10b981 !important; "
            )
        else:
            # Zebra striping for normal data rows
            base = (
                "background-color: #f8fafc !important;"
                if row_idx % 2 == 0
                else "background-color: #ffffff !important;"
            )

        for col_idx, col_name in enumerate(df.columns):
            val = row.iloc[col_idx]
            style = base

            # --- VARIANCE RED / GREEN ---
            if col_name == "Var vs Target" and pd.notna(val):
                try:
                    v = float(val)
                    if v > 0:
                        # Cost > Target => RED (Bad)
                        style = (
                            "background-color: #fee2e2 !important; "
                            "color: #b91c1c !important; "
                            "font-weight: 800 !important; "
                            "text-align: right !important;"
                        )
                    else:
                        # Cost <= Target => GREEN (Okay)
                        style = (
                            "background-color: #dcfce7 !important; "
                            "color: #166534 !important; "
                            "font-weight: 800 !important; "
                            "text-align: right !important;"
                        )
                except:
                    pass

            # --- TOTAL COST COLUMN HIGHLIGHT ---
            elif is_supplier_sheet and col_name == "Total Cost (₹/kg)":
                if is_total:
                    style += " background-color: #a5d6a7 !important; color: #064e3b !important; font-weight: 800 !important;"
                elif is_cat:
                    style += " background-color: #d1fae5 !important; color: #065f46 !important; font-weight: 700 !important;"
                else:
                    style += " font-weight: 700 !important; color: #0f172a !important;"

            # --- VERTICAL SECTION DIVIDERS ---
            if col_name in section_start_cols:
                style += " border-left: 2px solid #64748b !important;"

            # --- RIGHT ALIGN NUMERIC ---
            if col_name in fmt_dict and not any(k in col_name for k in ["EMPLOYEE", "SUPPLIER", "TYPE", "FARM", "Category"]):
                style += " text-align: right !important;"

            # Ensure grid borders on all cells
            style += " border: 1px solid #cbd5e1 !important; padding: 6px 8px !important;"

            styles.append(style)
        return styles

    styler = df.style.format(fmt_dict, na_rep="").apply(row_style, axis=1)
    styler = styler.set_table_styles([
        {
            "selector": "table",
            "props": [
                ("border-collapse", "collapse"),
                ("width", "100%"),
                ("border", "1px solid #94a3b8"),
            ],
        },
        {
            "selector": "thead th",
            "props": [
                ("background-color", "#1e5631"),
                ("color", "#ffffff"),
                ("font-weight", "700"),
                ("font-size", "11px"),
                ("text-align", "center"),
                ("border", "1px solid #0f381a"),
                ("padding", "8px 6px"),
                ("white-space", "normal"),
            ],
        },
        {
            "selector": "tbody tr:last-child td",
            "props": [("border-bottom", "3px solid #065f46 !important")],
        },
    ])
    return styler

def classify_type(item_name, moisture_val=0, party_name=""):
    s = str(item_name).upper()
    p = str(party_name).upper()
    if "CHILKA" in s or "CHILKHA" in s:
        return "Ply chilka"
    if "RICE HUSK" in s or "HUSK" in s:
        return "RICE HUSK"
    if "PINE" in s or "PINE" in p:
        if "WET" in s or "-W" in p:
            return "PIne(Wet)"
        if "DRY" in s or "-D" in p:
            return "PIne(DRY)"
        return "PIne(Wet)" if float(moisture_val or 0) >= 30 else "PIne(DRY)"
    return "REG"

def calc_own_veh_cost(transport_type, own_truck, own_pickup, apply_rule):
    if not apply_rule:
        return 0.0
    t = str(transport_type or "").strip().lower()
    if t in ("by vehicle", "own truck", "own vehicle"):
        return float(own_truck)
    if t in ("self pickup", "own pick-up", "own pickup"):
        return float(own_pickup)
    return 0.0

# ============================================================
# LOGIN / AUTH
# ============================================================
if "user" not in st.session_state:
    st.session_state["user"] = None

if st.session_state["user"] is None:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.write("")
        try:
            st.image("logo.png", use_container_width=True)
        except:
            pass
        st.markdown("<h2 style='text-align: center; color: #1e5631; font-weight: 800;'>Rupan Renewables</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #64748b; margin-bottom: 2rem;'>Enterprise Cost & Command Center</p>", unsafe_allow_html=True)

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
# HEADER & QUICK ACTIONS
# ============================================================
col1, col2 = st.columns([8, 2])
with col1:
    st.markdown("<h2 style='margin:0; color: #1e5631; font-weight: 800;'>🌱 Rupan Renewables — Cost Command Center</h2>", unsafe_allow_html=True)
    st.caption(f"Welcome back, **{user.get('Username')}** | Role: {user.get('Role')}")
with col2:
    if st.button("🚪 Logout", use_container_width=True):
        auth.logout()

st.markdown("<hr style='margin: 8px 0; border-color: #e2e8f0;'>", unsafe_allow_html=True)
qa1, qa2, qa3, qa4, qa5 = st.columns(5)
with qa1: st.page_link("pages/6_Purchase_Entry.py", label="➕ New Purchase", icon="🛒")
with qa2: st.page_link("pages/7_Purchase_Register.py", label="📋 Register", icon="📑")
with qa3: st.page_link("pages/9_Daily_Purchase_Report.py", label="📅 Daily Report", icon="📊")
with qa4: st.page_link("pages/1_Party_Master.py", label="🤝 Parties", icon="👥")
with qa5: st.page_link("pages/2_Item_Master.py", label="📦 Items", icon="🏷️")

# ============================================================
# DATA LOADING & CLEANING
# ============================================================
@st.cache_data(ttl=300, show_spinner="Loading database…")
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

df["Date"] = pd.to_datetime(df.get("Date"), errors="coerce")
df["Farm Name"] = df.get("Farm Name", "Unknown").fillna("Unknown").astype(str).str.strip()
df["Total amount"] = pd.to_numeric(df.get("Total amount"), errors="coerce").fillna(0)
df["Amount"] = pd.to_numeric(df.get("Amount"), errors="coerce").fillna(0)
df["Qty"] = pd.to_numeric(df.get("Qty"), errors="coerce").fillna(0)
df["Year"] = pd.to_numeric(df.get("Year"), errors="coerce")
df["Month"] = df.get("Month", "").astype(str).str.strip()
df["Employee Name"] = df.get("Employee Name", "Unknown").fillna("Unknown").astype(str).str.strip()
df["Party name"] = df.get("Party name", "Unknown").fillna("Unknown").astype(str).str.strip()
df["Item"] = df.get("Item", "").fillna("").astype(str).str.strip()
df["Moisture %"] = pd.to_numeric(df.get("Moisture %"), errors="coerce").fillna(0)
df["Moisture Qty"] = pd.to_numeric(df.get("Moisture Qty"), errors="coerce").fillna(df["Qty"] * df["Moisture %"] / 100)
df["Transportation Amount"] = pd.to_numeric(df.get("Transportation Amount"), errors="coerce").fillna(0)
df["Other Charges"] = pd.to_numeric(df.get("Other Charges"), errors="coerce").fillna(0)
df["Transport Type"] = df.get("Transport Type", "").fillna("").astype(str).str.strip()

# ============================================================
# GLOBAL FILTERS
# ============================================================
st.markdown("### 🎯 Report Filters")
f1, f2, f3 = st.columns([2, 1.5, 1.5])

farm_vals = sorted([v for v in df["Farm Name"].dropna().unique().tolist() if v not in ("", "None")])
with f1:
    selected_farm = st.selectbox("🏞️ Farm", ["All Farms"] + farm_vals, index=0)

year_vals = sorted([int(y) for y in df["Year"].dropna().unique().tolist()], reverse=True)
with f2:
    selected_year = st.selectbox("📅 Year", ["All"] + [int(y) for y in year_vals], index=0)

month_names = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
with f3:
    selected_month = st.selectbox("🗓️ Month", ["All"] + month_names, index=0)

mask = pd.Series(True, index=df.index)
if selected_farm != "All Farms":
    mask &= df["Farm Name"] == selected_farm
if selected_year != "All":
    mask &= df["Year"] == selected_year
if selected_month != "All":
    mask &= df["Month"].str.lower() == selected_month.lower()

fdf = df.loc[mask].copy()
if fdf.empty:
    st.warning("No records match the selected Farm / Year / Month filter.")
    st.stop()

# ============================================================
# COST PARAMETERS PANEL (Editable)
# ============================================================
with st.expander("⚙️ Cost Parameters, Lookup Rates & Own Vehicle Rules (Editable)", expanded=False):
    pc1, pc2, pc3, pc4 = st.columns(4)
    with pc1:
        apply_own_veh = st.checkbox("Apply Own Vehicle Allowance", value=True)
        own_truck_rate = st.number_input("Own Truck (By Vehicle) ₹", value=8000.0, step=500.0)
    with pc2:
        own_pickup_rate = st.number_input("Own Pick-up (Self Pickup) ₹", value=1000.0, step=100.0)
    with pc3:
        other_overhead = st.number_input("Other Overhead (₹/kg)", value=3.5, step=0.1, format="%.2f")
    with pc4:
        st.caption("Defaults from Cost Sheet DEC 2026:\n- REG: Target 11, Loss 3%, Dry 0.85\n- Pine Wet: Target 14, Loss 1%, Dry 0.85\n- Pine Dry: Target 14, Loss 1%, Dry 0.15\n- Ply Chilka: Target 11, Loss 3%, Dry 0.85")

    st.markdown("##### Category Parameters (Editable Table)")
    default_params = pd.DataFrame([
        {"TYPE": "REG", "Target (₹/kg)": 11.0, "Process Loss %": 0.03, "Drying Cost (₹/kg)": 0.85},
        {"TYPE": "PIne(Wet)", "Target (₹/kg)": 14.0, "Process Loss %": 0.01, "Drying Cost (₹/kg)": 0.85},
        {"TYPE": "PIne(DRY)", "Target (₹/kg)": 14.0, "Process Loss %": 0.01, "Drying Cost (₹/kg)": 0.15},
        {"TYPE": "Ply chilka", "Target (₹/kg)": 11.0, "Process Loss %": 0.03, "Drying Cost (₹/kg)": 0.85},
        {"TYPE": "RICE HUSK", "Target (₹/kg)": 11.0, "Process Loss %": 0.02, "Drying Cost (₹/kg)": 0.00},
    ])

    edited_params = st.data_editor(
        default_params,
        num_rows="dynamic",
        use_container_width=True,
        key="cost_params_editor"
    )
    param_map = {row["TYPE"]: row for _, row in edited_params.iterrows()}

def get_param(t):
    p = param_map.get(t, {"Target (₹/kg)": 0.0, "Process Loss %": 0.0, "Drying Cost (₹/kg)": 0.0})
    return float(p["Target (₹/kg)"]), float(p["Process Loss %"]), float(p["Drying Cost (₹/kg)"])

# Add Own Vehicle allowance to header fdf
fdf["Own Veh Cost"] = fdf["Transport Type"].apply(
    lambda x: calc_own_veh_cost(x, own_truck_rate, own_pickup_rate, apply_own_veh)
)
fdf["Total Freight"] = fdf["Transportation Amount"] + fdf["Own Veh Cost"]

st.caption(
    f"Showing **{len(fdf):,}** purchases | Farm: **{selected_farm}** | Period: **{selected_month} {selected_year}**"
)
st.markdown("---")

# ============================================================
# TABS
# ============================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Executive Summary",
    "👷 Employee Cost Sheet",
    "🏢 Supplier Landed Cost Sheet",
    "📅 Monthly P&L Breakdown"
])

# ------------------------------------------------------------
# TAB 1: EXECUTIVE SUMMARY
# ------------------------------------------------------------
with tab1:
    total_qty = fdf["Qty"].sum()
    total_cost = fdf["Total amount"].sum()
    total_pur = fdf["Amount"].sum()
    total_frt = fdf["Total Freight"].sum()
    total_oth = fdf["Other Charges"].sum()
    avg_moisture = (fdf["Moisture %"] * fdf["Qty"]).sum() / total_qty if total_qty > 0 else 0
    dry_qty = total_qty * (1 - (avg_moisture / 100))
    avg_dry_cost = total_cost / dry_qty if dry_qty > 0 else 0

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1: st.metric("📦 Total Qty (MT)", f"{total_qty/1000:,.2f}")
    with k2: st.metric("🌿 Dry Qty (MT)", f"{dry_qty/1000:,.2f}")
    with k3: st.metric("💰 Total Landed (₹)", f"₹{total_cost/100000:,.2f} L")
    with k4: st.metric("💧 Avg Moisture", f"{avg_moisture:.2f}%")
    with k5: st.metric("🎯 Effective Dry Cost/kg", f"₹{avg_dry_cost:,.2f}")

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([7, 5])
    with c1:
        st.markdown("#### Procurement Trend")
        trend_df = fdf.dropna(subset=["Date"]).copy()
        if not trend_df.empty:
            trend_df["Month_Year"] = trend_df["Date"].dt.strftime("%b %Y")
            tg = trend_df.groupby("Month_Year").agg(Cost=("Total amount", "sum")).reset_index()
            fig = px.area(tg, x="Month_Year", y="Cost", title="Spend by Month", markers=True, color_discrete_sequence=["#2e7d32"])
            fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", xaxis_title="", yaxis_title="Amount (₹)", margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("#### Farm Distribution")
        farm_df = fdf.groupby("Farm Name").agg(Qty=("Qty", "sum"), Amount=("Total amount", "sum")).reset_index()
        if not farm_df.empty:
            fig = px.pie(farm_df, values="Qty", names="Farm Name", hole=0.6, color_discrete_sequence=px.colors.sequential.Greens_r)
            fig.update_layout(margin=dict(l=0, r=0, t=30, b=0), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
            fig.update_traces(textposition="inside", textinfo="percent+label")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.markdown("#### 📋 Farm-wise Reconciliation Summary")
    farm_rows = []
    for farm, grp in fdf.groupby("Farm Name"):
        q = grp["Qty"].sum()
        if q == 0: continue
        m = (grp["Moisture %"] * grp["Qty"]).sum() / q
        p_amt = grp["Amount"].sum()
        f_amt = grp["Total Freight"].sum()
        o_amt = grp["Other Charges"].sum()
        t_amt = grp["Total amount"].sum()
        dry_q = q * (1 - m / 100)
        farm_rows.append({
            "Farm": farm, "Purchases": len(grp),
            "Qty (MT)": q / 1000, "Dry Qty (MT)": dry_q / 1000, "Moisture %": m,
            "Purchase Amt": p_amt, "Freight Amt": f_amt, "Other Charges": o_amt,
            "Total Landed Amt": t_amt, "Avg Cost/kg": t_amt / q,
            "Dry Cost/kg": t_amt / dry_q if dry_q > 0 else 0
        })
    if farm_rows:
        fdf_sum = pd.DataFrame(farm_rows).sort_values("Qty (MT)", ascending=False)
        g_dry = total_qty * (1 - avg_moisture / 100)
        grand_total = {
            "Farm": "GRAND TOTAL", "Purchases": len(fdf),
            "Qty (MT)": total_qty / 1000, "Dry Qty (MT)": g_dry / 1000, "Moisture %": avg_moisture,
            "Purchase Amt": total_pur, "Freight Amt": total_frt, "Other Charges": total_oth,
            "Total Landed Amt": total_cost, "Avg Cost/kg": total_cost / total_qty if total_qty > 0 else 0,
            "Dry Cost/kg": total_cost / g_dry if g_dry > 0 else 0
        }
        fdf_sum = pd.concat([fdf_sum, pd.DataFrame([grand_total])], ignore_index=True)
        fmt1 = {
            "Purchases": "{:,.0f}", "Qty (MT)": "{:,.2f}", "Dry Qty (MT)": "{:,.2f}", "Moisture %": "{:.2f}%",
            "Purchase Amt": "₹{:,.2f}", "Freight Amt": "₹{:,.2f}", "Other Charges": "₹{:,.2f}",
            "Total Landed Amt": "₹{:,.2f}", "Avg Cost/kg": "₹{:.2f}", "Dry Cost/kg": "₹{:.2f}"
        }
        st.dataframe(style_cost_sheet(fdf_sum, fmt1), use_container_width=True, hide_index=True)
        st.download_button("⬇️ Download Executive Summary Excel", data=to_excel_bytes(fdf_sum, "Exec Summary"), file_name="executive_summary.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

# ------------------------------------------------------------
# TAB 2: EMPLOYEE COST SHEET
# ------------------------------------------------------------
with tab2:
    st.markdown("#### 👷 Employee Cost Sheet")

    emp_rows = []
    for emp, group in fdf.groupby("Employee Name"):
        if not emp or emp in ("None", "Unknown"): continue
        qty = group["Qty"].sum()
        if qty == 0: continue

        moist_qty = group["Moisture Qty"].sum()
        moist_pct = moist_qty / qty if qty > 0 else 0
        pur_amt = group["Amount"].sum()
        frt_amt = group["Total Freight"].sum()

        qty_tonne = qty / 1000.0
        moist_tonne = moist_qty / 1000.0
        avg_cost_kg = pur_amt / qty if qty > 0 else 0
        frt_per_kg = frt_amt / qty if qty > 0 else 0
        total_cost_kg = avg_cost_kg + frt_per_kg
        dry_cost_kg = total_cost_kg / (1 - moist_pct) if moist_pct < 1 else 0

        emp_rows.append({
            "EMPLOYEE": emp,
            "Saw Dust Qty(Tonne)": qty_tonne,
            "Moisture Qty": moist_tonne,
            "Moist %": moist_pct,
            "AVG COST KG": avg_cost_kg,
            "FRT PER KG": frt_per_kg,
            "TOTAL COST PER KG": total_cost_kg,
            "TOTAL COST / KG W/O MOISTURE": dry_cost_kg
        })

    if emp_rows:
        emp_df = pd.DataFrame(emp_rows).sort_values("Saw Dust Qty(Tonne)", ascending=False)

        tq = fdf["Qty"].sum()
        tm_qty = fdf["Moisture Qty"].sum()
        tm_pct = tm_qty / tq if tq > 0 else 0
        t_pur = fdf["Amount"].sum()
        t_frt = fdf["Total Freight"].sum()
        t_avg = t_pur / tq if tq > 0 else 0
        t_frt_kg = t_frt / tq if tq > 0 else 0
        t_tot = t_avg + t_frt_kg
        t_dry = t_tot / (1 - tm_pct) if tm_pct < 1 else 0

        total_row = {
            "EMPLOYEE": "TOTAL",
            "Saw Dust Qty(Tonne)": tq / 1000,
            "Moisture Qty": tm_qty / 1000,
            "Moist %": tm_pct,
            "AVG COST KG": t_avg,
            "FRT PER KG": t_frt_kg,
            "TOTAL COST PER KG": t_tot,
            "TOTAL COST / KG W/O MOISTURE": t_dry
        }
        emp_df = pd.concat([emp_df, pd.DataFrame([total_row])], ignore_index=True)

        fmt2 = {
            "Saw Dust Qty(Tonne)": "{:,.2f}",
            "Moisture Qty": "{:,.2f}",
            "Moist %": "{:.2%}",
            "AVG COST KG": "₹{:.2f}",
            "FRT PER KG": "₹{:.2f}",
            "TOTAL COST PER KG": "₹{:.2f}",
            "TOTAL COST / KG W/O MOISTURE": "₹{:.2f}"
        }
        st.dataframe(style_cost_sheet(emp_df, fmt2), use_container_width=True, hide_index=True, height=420)
        st.download_button("⬇️ Download Employee Cost Sheet Excel", data=to_excel_bytes(emp_df, "Employee Cost"), file_name="employee_cost_sheet.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    else:
        st.info("No employee data for this filter.")

# ------------------------------------------------------------
# TAB 3: SUPPLIER LANDED & PRODUCTION COST SHEET
# ------------------------------------------------------------
with tab3:
    st.markdown("#### 🏢 Supplier Landed Cost & Production Cost Sheet")
    st.caption("Multi-item invoices are exploded by line item (Option A). Freight, Other Charges & Own Veh allowance are allocated proportionally by Qty.")

    items_df_clean = items_df.copy()
    if "Purchase ID" not in items_df_clean.columns:
        items_df_clean["Purchase ID"] = ""
    items_df_clean["Purchase ID"] = items_df_clean["Purchase ID"].astype(str).str.strip()
    linked_ids = set(items_df_clean.loc[items_df_clean["Purchase ID"] != "", "Purchase ID"].unique())

    exploded_rows = []
    for _, p in fdf.iterrows():
        pid = str(p["Purchase ID"]).strip()
        party = p["Party name"]
        farm = p["Farm Name"]
        header_item = p["Item"]
        header_qty = float(p["Qty"] or 0)
        header_moist_pct = float(p["Moisture %"] or 0)
        header_frt = float(p["Total Freight"] or 0)
        header_oth = float(p["Other Charges"] or 0)

        if pid in linked_ids:
            sub = items_df_clean[items_df_clean["Purchase ID"] == pid]
            sub_qty = pd.to_numeric(sub["Qty"], errors="coerce").fillna(0).sum()
            if sub_qty <= 0:
                sub_qty = header_qty if header_qty > 0 else 1.0

            for _, li in sub.iterrows():
                lqty = float(pd.to_numeric(li.get("Qty"), errors="coerce") or 0)
                if lqty <= 0: continue
                share = lqty / sub_qty
                l_item = str(li.get("Item", "")).strip()
                l_moist = float(pd.to_numeric(li.get("Moisture %"), errors="coerce") or 0)
                l_amt = float(pd.to_numeric(li.get("Amount"), errors="coerce") or 0)
                l_moist_qty = lqty * l_moist / 100.0
                l_type = classify_type(l_item, l_moist, party)

                exploded_rows.append({
                    "FARM": farm, "SUPPLIER": party, "TYPE": l_type,
                    "Qty": lqty, "Moisture Qty": l_moist_qty, "Moist %": l_moist,
                    "Purchase Amt": l_amt,
                    "Freight Amt": header_frt * share,
                    "Other Amt": header_oth * share,
                })
        else:
            if header_qty <= 0: continue
            l_type = classify_type(header_item, header_moist_pct, party)
            l_moist_qty = float(p["Moisture Qty"] or (header_qty * header_moist_pct / 100.0))
            exploded_rows.append({
                "FARM": farm, "SUPPLIER": party, "TYPE": l_type,
                "Qty": header_qty, "Moisture Qty": l_moist_qty, "Moist %": header_moist_pct,
                "Purchase Amt": float(p["Amount"] or 0),
                "Freight Amt": header_frt,
                "Other Amt": header_oth,
            })

    exp_df = pd.DataFrame(exploded_rows)
    if exp_df.empty:
        st.info("No supplier item data for this filter.")
    else:
        supp_rows = []
        group_cols = ["FARM", "SUPPLIER", "TYPE"] if selected_farm == "All Farms" else ["SUPPLIER", "TYPE"]

        for key, group in exp_df.groupby(group_cols):
            if selected_farm == "All Farms":
                farm_k, party, typ = key
            else:
                farm_k = selected_farm
                party, typ = key

            qty = group["Qty"].sum()
            if qty <= 0: continue

            m_qty = group["Moisture Qty"].sum()
            moist = m_qty / qty if qty > 0 else 0
            pur_amt = group["Purchase Amt"].sum()
            frt_amt = group["Freight Amt"].sum()
            oth_amt = group["Other Amt"].sum()

            pur_kg = pur_amt / qty if qty > 0 else 0
            frt_kg = frt_amt / qty if qty > 0 else 0
            oth_kg = oth_amt / qty if qty > 0 else 0
            tot_kg = pur_kg + frt_kg + oth_kg
            eff_dry = tot_kg / (1 - moist) if moist < 1 else 0

            target, loss_pct, drying_cost = get_param(typ)
            process_loss = eff_dry * loss_pct
            total_cost = eff_dry + drying_cost + process_loss + other_overhead
            variance = total_cost - target

            row_dict = {
                "SUPPLIER": party,
                "TYPE": typ,
                "Saw Dust Qty(Tonne)": qty / 1000.0,
                "Moisture Qty": m_qty / 1000.0,
                "Moist %": moist,
                "PURCHASE COST KG": pur_kg,
                "FRT PER KG": frt_kg,
                "OTHER PER KG": oth_kg,
                "TOTAL COST PER KG": tot_kg,
                "EFFECTIVE COST DRY MATERIAL": eff_dry,
                "PURCHASE AMT": pur_amt,
                "FRT AMT": frt_amt,
                "OTHER EXP": oth_amt,
                "Process loss %": loss_pct,
                "Drying Cost": drying_cost,
                "Process Loss": process_loss,
                "Other Overhead": other_overhead,
                "TARGET": target,
                "Total Cost (₹/kg)": total_cost,
                "Var vs Target": variance,
            }
            if selected_farm == "All Farms":
                row_dict = {"FARM": farm_k, **row_dict}
            supp_rows.append(row_dict)

        supp_base = pd.DataFrame(supp_rows).sort_values(["SUPPLIER", "TYPE"])

        def make_summary_row(sub_df, label):
            if sub_df.empty:
                return None
            q_tonne = sub_df["Saw Dust Qty(Tonne)"].sum()
            if q_tonne <= 0:
                return None
            q = q_tonne * 1000.0
            mq_tonne = sub_df["Moisture Qty"].sum()
            mq = mq_tonne * 1000.0
            m_pct = mq / q

            p_amt = sub_df["PURCHASE AMT"].sum()
            f_amt = sub_df["FRT AMT"].sum()
            o_amt = sub_df["OTHER EXP"].sum()

            p_kg = p_amt / q
            f_kg = f_amt / q
            o_kg = o_amt / q
            t_kg = p_kg + f_kg + o_kg
            eff = t_kg / (1 - m_pct) if m_pct < 1 else 0

            w_loss = (sub_df["Process loss %"] * sub_df["Saw Dust Qty(Tonne)"]).sum() / q_tonne
            w_drying = (sub_df["Drying Cost"] * sub_df["Saw Dust Qty(Tonne)"]).sum() / q_tonne
            w_target = (sub_df["TARGET"] * sub_df["Saw Dust Qty(Tonne)"]).sum() / q_tonne

            proc_loss = eff * w_loss
            tot_cost = eff + w_drying + proc_loss + other_overhead
            var = tot_cost - w_target

            base = {
                "SUPPLIER": label,
                "TYPE": "",
                "Saw Dust Qty(Tonne)": q_tonne,
                "Moisture Qty": mq_tonne,
                "Moist %": m_pct,
                "PURCHASE COST KG": p_kg,
                "FRT PER KG": f_kg,
                "OTHER PER KG": o_kg,
                "TOTAL COST PER KG": t_kg,
                "EFFECTIVE COST DRY MATERIAL": eff,
                "PURCHASE AMT": p_amt,
                "FRT AMT": f_amt,
                "OTHER EXP": o_amt,
                "Process loss %": w_loss,
                "Drying Cost": w_drying,
                "Process Loss": proc_loss,
                "Other Overhead": other_overhead,
                "TARGET": w_target,
                "Total Cost (₹/kg)": tot_cost,
                "Var vs Target": var,
            }
            if selected_farm == "All Farms":
                base = {"FARM": "", **base}
            return base

        summary_frames = []
        tot_r = make_summary_row(supp_base, "TOTAL")
        if tot_r: summary_frames.append(tot_r)

        for cat_label, cond in [
            ("PIne(Wet)", supp_base["TYPE"] == "PIne(Wet)"),
            ("PIne(DRY)", supp_base["TYPE"] == "PIne(DRY)"),
            ("REG", supp_base["TYPE"] == "REG"),
            ("PINE", supp_base["TYPE"].isin(["PIne(Wet)", "PIne(DRY)"])),
        ]:
            sub = supp_base.loc[cond]
            if not sub.empty:
                r = make_summary_row(sub, cat_label)
                if r: summary_frames.append(r)

        supp_display = pd.concat([supp_base, pd.DataFrame(summary_frames)], ignore_index=True) if summary_frames else supp_base.copy()

        fmt3 = {
            "Saw Dust Qty(Tonne)": "{:,.2f}",
            "Moisture Qty": "{:,.2f}",
            "Moist %": "{:.2%}",
            "PURCHASE COST KG": "₹{:.2f}",
            "FRT PER KG": "₹{:.2f}",
            "OTHER PER KG": "₹{:.2f}",
            "TOTAL COST PER KG": "₹{:.2f}",
            "EFFECTIVE COST DRY MATERIAL": "₹{:.2f}",
            "PURCHASE AMT": "₹{:,.2f}",
            "FRT AMT": "₹{:,.2f}",
            "OTHER EXP": "₹{:,.2f}",
            "Process loss %": "{:.2%}",
            "Drying Cost": "₹{:.2f}",
            "Process Loss": "₹{:.2f}",
            "Other Overhead": "₹{:.2f}",
            "TARGET": "₹{:.2f}",
            "Total Cost (₹/kg)": "₹{:.2f}",
            "Var vs Target": "₹{:+.2f}",
        }
        if selected_farm == "All Farms":
            fmt3["FARM"] = "{}"

        st.dataframe(
            style_cost_sheet(supp_display, fmt3, is_supplier_sheet=True),
            use_container_width=True,
            hide_index=True,
            height=560
        )
        st.download_button("⬇️ Download Supplier Cost Sheet Excel", data=to_excel_bytes(supp_display, "Supplier Cost"), file_name="supplier_cost_sheet.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

# ------------------------------------------------------------
# TAB 4: MONTHLY P&L BREAKDOWN
# ------------------------------------------------------------
with tab4:
    st.markdown("### 📅 Monthly P&L Breakdown")
    st.caption("Summary by Supplier with bottom-line totals.")

    supp_rows = []
    for (farm, party), group in fdf.groupby(["Farm Name", "Party name"]):
        if not party or party in ("None", "Unknown"): continue
        qty = group["Qty"].sum()
        if qty == 0: continue

        amt = group["Amount"].sum()
        frt = group["Total Freight"].sum()
        oth = group["Other Charges"].sum()
        tot_amt = group["Total amount"].sum()
        moist = (group["Moisture %"] * group["Qty"]).sum() / qty

        pur_c = amt / qty
        frt_c = frt / qty
        oth_c = oth / qty
        tot_c = tot_amt / qty
        dry_c = tot_c / (1 - moist / 100) if moist < 100 else 0
        dry_wt = qty * (1 - moist / 100) / 1000

        row_dict = {
            "SUPPLIER": party,
            "Qty(Tonne)": qty / 1000,
            "Moist %": moist / 100.0,
            "PURCHASE/kg": pur_c,
            "FRT/kg": frt_c,
            "OTHER/kg": oth_c,
            "TOTAL COST/kg": tot_c,
            "EFFECTIVE COST": dry_c,
            "PURCHASE AMT": amt,
            "FRT AMT": frt,
            "OTHER AMT": oth,
            "TOTAL LANDED AMT": tot_amt,
            "Dry Wt (Tonne)": dry_wt
        }
        if selected_farm == "All Farms":
            row_dict = {"FARM": farm, **row_dict}
        supp_rows.append(row_dict)

    if supp_rows:
        mdf_display = pd.DataFrame(supp_rows).sort_values("SUPPLIER")
        tot_qty = fdf["Qty"].sum()
        tot_moist_raw = (fdf["Moisture %"] * fdf["Qty"]).sum() / tot_qty if tot_qty > 0 else 0
        tot_pur = fdf["Amount"].sum()
        tot_frt = fdf["Total Freight"].sum()
        tot_oth = fdf["Other Charges"].sum()
        tot_landed = fdf["Total amount"].sum()
        tot_dry_wt = tot_qty * (1 - tot_moist_raw / 100) / 1000

        tot_pur_kg = tot_pur / tot_qty if tot_qty > 0 else 0
        tot_frt_kg = tot_frt / tot_qty if tot_qty > 0 else 0
        tot_oth_kg = tot_oth / tot_qty if tot_qty > 0 else 0
        tot_all_kg = tot_landed / tot_qty if tot_qty > 0 else 0
        tot_eff = tot_all_kg / (1 - tot_moist_raw / 100) if tot_moist_raw < 100 else 0

        total_row = {
            "SUPPLIER": "TOTAL",
            "Qty(Tonne)": tot_qty / 1000,
            "Moist %": tot_moist_raw / 100.0,
            "PURCHASE/kg": tot_pur_kg,
            "FRT/kg": tot_frt_kg,
            "OTHER/kg": tot_oth_kg,
            "TOTAL COST/kg": tot_all_kg,
            "EFFECTIVE COST": tot_eff,
            "PURCHASE AMT": tot_pur,
            "FRT AMT": tot_frt,
            "OTHER AMT": tot_oth,
            "TOTAL LANDED AMT": tot_landed,
            "Dry Wt (Tonne)": tot_dry_wt
        }
        if selected_farm == "All Farms":
            total_row = {"FARM": "", **total_row}

        mdf_display = pd.concat([mdf_display, pd.DataFrame([total_row])], ignore_index=True)

        fmt4 = {
            "Qty(Tonne)": "{:,.2f}",
            "Moist %": "{:.2%}",
            "PURCHASE/kg": "₹{:.2f}",
            "FRT/kg": "₹{:.2f}",
            "OTHER/kg": "₹{:.2f}",
            "TOTAL COST/kg": "₹{:.2f}",
            "EFFECTIVE COST": "₹{:.2f}",
            "PURCHASE AMT": "₹{:,.2f}",
            "FRT AMT": "₹{:,.2f}",
            "OTHER AMT": "₹{:,.2f}",
            "TOTAL LANDED AMT": "₹{:,.2f}",
            "Dry Wt (Tonne)": "{:,.2f}"
        }
        if selected_farm == "All Farms":
            fmt4["FARM"] = "{}"

        st.dataframe(style_cost_sheet(mdf_display, fmt4), use_container_width=True, hide_index=True)
        st.download_button("⬇️ Download Monthly P&L Excel", data=to_excel_bytes(mdf_display, "Monthly P&L"), file_name=f"monthly_pl_{selected_month}_{selected_year}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    else:
        st.info("No detailed breakdown available for this filter.")
