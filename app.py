import streamlit as st
import pandas as pd
import numpy as np
import io
import html
import streamlit.components.v1 as st_components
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
# CSS
# ============================================================
st.markdown("""
<style>
    [data-testid="stSidebar"] { display: none !important; }
    header { display: none !important; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    .stApp { background-color: #f4f7f6 !important; }
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
    }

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

    .login-container {
        background-color: #ffffff;
        padding: 2.5rem;
        border-radius: 20px;
        box-shadow: 0 20px 40px rgba(0,0,0,0.08);
        border-top: 8px solid #2e7d32;
    }

    .excel-scroll {
        position: relative;
        width: 100%;
        max-height: 68vh;
        overflow: auto;
        background: #ffffff;
        border-radius: 10px;
        border: 1px solid #94a3b8;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.08);
        margin-bottom: 14px;
        outline: none;
        scrollbar-width: thin;
        scrollbar-color: #2e7d32 #e2e8f0;
    }
    .excel-scroll:focus {
        border-color: #2e7d32;
        box-shadow: 0 0 0 3px rgba(46, 125, 50, 0.25);
    }
    .excel-scroll::-webkit-scrollbar { width: 10px; height: 10px; }
    .excel-scroll::-webkit-scrollbar-track { background: #e2e8f0; }
    .excel-scroll::-webkit-scrollbar-thumb {
        background: #2e7d32;
        border-radius: 6px;
    }

    table.excel-grid {
        width: max-content;
        min-width: 100%;
        border-collapse: separate;
        border-spacing: 0;
        font-family: 'Segoe UI', Roboto, Arial, sans-serif;
        font-size: 12.5px;
        color: #0f172a;
        background: #ffffff;
    }
    table.excel-grid thead th {
        position: sticky;
        top: 0;
        z-index: 6;
        background: #1e5631;
        color: #ffffff;
        font-weight: 700;
        font-size: 11.5px;
        text-align: center;
        padding: 10px 8px;
        border-right: 1px solid #0f381a;
        border-bottom: 2px solid #0f381a;
        white-space: normal;
        min-width: 88px;
        line-height: 1.25;
    }
    table.excel-grid tbody td {
        padding: 7px 9px;
        border-right: 1px solid #cbd5e1;
        border-bottom: 1px solid #cbd5e1;
        white-space: nowrap;
        vertical-align: middle;
        background-color: #ffffff;
    }
    table.excel-grid tbody tr:nth-child(even) td {
        background-color: #f8fafc;
    }
    table.excel-grid tbody tr:hover td {
        background-color: #eef6f0 !important;
    }
    td.sec-div, th.sec-div {
        border-left: 2.5px solid #64748b !important;
    }
    tr.row-total td {
        background-color: #c8e6c9 !important;
        color: #064e3b !important;
        font-weight: 800 !important;
        font-size: 13px !important;
        border-top: 3px solid #065f46 !important;
        border-bottom: 3px solid #065f46 !important;
    }
    tr.row-cat td {
        background-color: #e8f5e9 !important;
        color: #065f46 !important;
        font-weight: 700 !important;
        border-top: 2px solid #10b981 !important;
    }
    td.col-totalcost {
        font-weight: 800 !important;
        color: #0f172a !important;
        background-color: #f1f8e9 !important;
    }
    tr.row-total td.col-totalcost {
        background-color: #a5d6a7 !important;
        color: #064e3b !important;
    }
    td.var-bad {
        background-color: #fee2e2 !important;
        color: #b91c1c !important;
        font-weight: 800 !important;
        text-align: right;
    }
    td.var-ok {
        background-color: #dcfce7 !important;
        color: #166534 !important;
        font-weight: 800 !important;
        text-align: right;
    }
    td.num { text-align: right; }
    td.txt { text-align: left; }

    table.excel-grid th.sticky-c0,
    table.excel-grid td.sticky-c0 {
        position: sticky;
        left: 0;
        z-index: 4;
        min-width: 175px;
        max-width: 200px;
        border-right: 2px solid #64748b !important;
        box-shadow: 2px 0 4px rgba(0,0,0,0.06);
    }
    table.excel-grid thead th.sticky-c0 {
        z-index: 12;
        background: #1e5631 !important;
    }

    table.excel-grid.has-farm th.sticky-c0,
    table.excel-grid.has-farm td.sticky-c0 {
        min-width: 95px;
        max-width: 105px;
        left: 0;
    }
    table.excel-grid.has-farm th.sticky-c1,
    table.excel-grid.has-farm td.sticky-c1 {
        position: sticky;
        left: 105px;
        z-index: 4;
        min-width: 195px;
        max-width: 220px;
        border-right: 2.5px solid #64748b !important;
        box-shadow: 2px 0 5px rgba(0,0,0,0.08);
    }
    table.excel-grid.has-farm thead th.sticky-c1 {
        z-index: 12;
        background: #1e5631 !important;
    }

    table.excel-grid tbody td.sticky-c0,
    table.excel-grid tbody td.sticky-c1 {
        background-color: #ffffff;
    }
    table.excel-grid tbody tr:nth-child(even) td.sticky-c0,
    table.excel-grid tbody tr:nth-child(even) td.sticky-c1 {
        background-color: #f8fafc;
    }
    table.excel-grid tbody tr:hover td.sticky-c0,
    table.excel-grid tbody tr:hover td.sticky-c1 {
        background-color: #eef6f0 !important;
    }
    table.excel-grid tbody tr.row-total td.sticky-c0,
    table.excel-grid tbody tr.row-total td.sticky-c1 {
        background-color: #c8e6c9 !important;
    }
    table.excel-grid tbody tr.row-cat td.sticky-c0,
    table.excel-grid tbody tr.row-cat td.sticky-c1 {
        background-color: #e8f5e9 !important;
    }

    .scroll-hint {
        font-size: 0.8rem;
        color: #475569;
        margin: -6px 0 8px 2px;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================
# KEYBOARD SCROLL
# ============================================================
def enable_keyboard_scroll():
    js = """
    <script>
    (function() {
        const parentWin = window.parent;
        const doc = parentWin.document;
        if (parentWin.__excelKeyScrollBound) return;
        parentWin.__excelKeyScrollBound = true;
        let hoveredTable = null;
        doc.addEventListener('mouseover', function(e) {
            const tbl = e.target.closest('.excel-scroll');
            if (tbl) hoveredTable = tbl;
        });
        doc.addEventListener('click', function(e) {
            const tbl = e.target.closest('.excel-scroll');
            if (tbl) {
                tbl.setAttribute('tabindex', '0');
                tbl.focus({preventScroll: true});
                hoveredTable = tbl;
            }
        });
        doc.addEventListener('keydown', function(e) {
            const tag = (e.target && e.target.tagName ? e.target.tagName.toLowerCase() : '');
            if (['input', 'textarea', 'select'].includes(tag)) return;
            const active = doc.activeElement;
            const tbl = (active && active.classList && active.classList.contains('excel-scroll'))
                        ? active : hoveredTable;
            if (!tbl) return;
            let handled = true;
            if (e.key === 'ArrowDown') tbl.scrollTop += 65;
            else if (e.key === 'ArrowUp') tbl.scrollTop -= 65;
            else if (e.key === 'ArrowRight') tbl.scrollLeft += 80;
            else if (e.key === 'ArrowLeft') tbl.scrollLeft -= 80;
            else if (e.key === 'PageDown') tbl.scrollTop += tbl.clientHeight * 0.85;
            else if (e.key === 'PageUp') tbl.scrollTop -= tbl.clientHeight * 0.85;
            else if (e.key === 'Home') { tbl.scrollTop = 0; tbl.scrollLeft = 0; }
            else if (e.key === 'End') { tbl.scrollTop = tbl.scrollHeight; tbl.scrollLeft = tbl.scrollWidth; }
            else handled = false;
            if (handled) e.preventDefault();
        }, false);
    })();
    </script>
    """
    st_components.html(js, height=0)

enable_keyboard_scroll()

# ============================================================
# HELPERS
# ============================================================
def to_excel_bytes(df: pd.DataFrame, sheet_name: str = "Report") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buf.getvalue()

SECTION_START_COLS = {
    "PURCHASE COST KG",
    "PURCHASE AMT",
    "Process loss %",
    "PURCHASE/kg",
    "Purchase Amt",
}

SUMMARY_LABELS = {
    "TOTAL", "GRAND TOTAL", "MONTHLY",
    "PINE(WET)", "PINE(DRY)", "REG", "PINE",
    "PLY CHILKA", "RICE HUSK"
}

def format_cell_value(val, col_name, fmt_dict):
    if pd.isna(val):
        return ""
    if col_name in fmt_dict:
        fmt = fmt_dict[col_name]
        try:
            if fmt == "{}":
                return str(val)
            return fmt.format(val)
        except Exception:
            return str(val)
    if isinstance(val, (float, np.floating)):
        return f"{val:,.2f}"
    return html.escape(str(val))

def render_excel_table(df: pd.DataFrame, fmt_dict: dict, is_supplier_sheet: bool = False):
    cols = list(df.columns)
    has_farm = "FARM" in cols
    table_cls = "excel-grid has-farm" if has_farm else "excel-grid"

    ths = []
    for idx, c in enumerate(cols):
        classes = []
        if c in SECTION_START_COLS:
            classes.append("sec-div")
        if has_farm:
            if idx == 0: classes.append("sticky-c0")
            elif idx == 1: classes.append("sticky-c1")
        else:
            if idx == 0: classes.append("sticky-c0")
        ths.append(f'<th class="{" ".join(classes).strip()}">{html.escape(str(c))}</th>')
    thead = f"<thead><tr>{''.join(ths)}</tr></thead>"

    body_rows = []
    for _, row in df.iterrows():
        first_val = str(row.iloc[0]).strip().upper() if len(row) > 0 else ""
        sup_val = str(row.get("SUPPLIER", "")).strip().upper()
        row_label = sup_val if sup_val else first_val

        is_total = row_label in {"TOTAL", "GRAND TOTAL", "MONTHLY"} or "GRAND TOTAL" in first_val
        is_cat = (not is_total) and (
            row_label in SUMMARY_LABELS
            or any(row_label.startswith(x) for x in ["PINE", "REG", "PLY"])
        )
        tr_cls = "row-total" if is_total else ("row-cat" if is_cat else "")

        tds = []
        for idx, c in enumerate(cols):
            val = row[c]
            txt = format_cell_value(val, c, fmt_dict)
            classes = []
            if c in SECTION_START_COLS: classes.append("sec-div")
            if has_farm:
                if idx == 0: classes.append("sticky-c0")
                elif idx == 1: classes.append("sticky-c1")
            else:
                if idx == 0: classes.append("sticky-c0")
            is_text_col = c in {"EMPLOYEE", "SUPPLIER", "TYPE", "FARM", "Category"}
            classes.append("txt" if is_text_col else "num")
            if is_supplier_sheet and c == "Total Cost (₹/kg)":
                classes.append("col-totalcost")
            if c == "Var vs Target" and pd.notna(val):
                try:
                    v = float(val)
                    classes.append("var-bad" if v > 0 else "var-ok")
                except Exception:
                    pass
            tds.append(f'<td class="{" ".join(classes).strip()}">{txt}</td>')
        body_rows.append(f'<tr class="{tr_cls}">{"".join(tds)}</tr>')

    tbody = f"<tbody>{''.join(body_rows)}</tbody>"
    st.markdown('<div class="scroll-hint">💡 Click inside table & use <b>↑ ↓ ← →</b> / <b>PageUp</b> / <b>PageDown</b> to scroll. Header & Name columns are frozen.</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="excel-scroll" tabindex="0"><table class="{table_cls}">{thead}{tbody}</table></div>', unsafe_allow_html=True)

def classify_type(item_name, moisture_val=0, party_name=""):
    s = str(item_name).upper()
    p = str(party_name).upper()
    if "CHILKA" in s or "CHILKHA" in s: return "Ply chilka"
    if "RICE HUSK" in s or "HUSK" in s: return "RICE HUSK"
    if "PINE" in s or "PINE" in p:
        if "WET" in s or "-W" in p: return "PIne(Wet)"
        if "DRY" in s or "-D" in p: return "PIne(DRY)"
        return "PIne(Wet)" if float(moisture_val or 0) >= 30 else "PIne(DRY)"
    return "REG"

def safe_float(val, default=0.0):
    try:
        if val is None or str(val).strip() == "": return default
        return float(val)
    except Exception:
        return default

# ============================================================
# LOGIN
# ============================================================
if "user" not in st.session_state:
    st.session_state["user"] = None

if st.session_state["user"] is None:
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        st.write("")
        try:
            st.image("logo.png", use_container_width=True)
        except Exception:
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
# HEADER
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
with qa4: st.page_link("pages/2_Item_Master.py", label="📦 Item Master (Cost Params)", icon="⚙️")
with qa5: st.page_link("pages/1_Party_Master.py", label="🤝 Parties", icon="👥")

# ============================================================
# LOAD DATA
# ============================================================
@st.cache_data(ttl=300, show_spinner="Loading database…")
def load_dashboard_data():
    purchases = sheets_db.list_all("purchases")
    purchase_items = sheets_db.list_all("purchase_items")
    item_master = sheets_db.list_all("item_master")
    return purchases, purchase_items, item_master

try:
    purchases, purchase_items, item_master = load_dashboard_data()
except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

if not purchases:
    st.info("No purchases recorded yet.")
    st.stop()

df = pd.DataFrame(purchases)
items_df = pd.DataFrame(purchase_items) if purchase_items else pd.DataFrame(columns=["Purchase ID", "Item", "Qty", "Moisture %", "Amount"])
im_df = pd.DataFrame(item_master) if item_master else pd.DataFrame()

# Clean purchases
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
df["Transporter Name"] = df.get("Transporter Name", "").fillna("").astype(str).str.strip()

# Build Item Master parameter map
item_param_map = {}
if not im_df.empty:
    for _, r in im_df.iterrows():
        nm = str(r.get("Item Name", "") or "").strip().upper()
        if not nm: continue
        item_param_map[nm] = {
            "category": str(r.get("Cost Category", "") or "").strip(),
            "target": safe_float(r.get("Target (₹/kg)"), 0.0),
            "loss": safe_float(r.get("Process Loss %"), 0.0),
            "drying": safe_float(r.get("Drying Cost (₹/kg)"), 0.0),
            "overhead": safe_float(r.get("Other Overhead (₹/kg)"), 0.0),
        }

def get_item_params(item_name, moisture_val=0, party_name=""):
    nm = str(item_name or "").strip().upper()
    p = item_param_map.get(nm)
    if p:
        cat = p["category"] or classify_type(item_name, moisture_val, party_name)
        return {
            "category": cat,
            "target": p["target"],
            "loss": p["loss"],
            "drying": p["drying"],
            "overhead": p["overhead"],
        }
    cat = classify_type(item_name, moisture_val, party_name)
    return {
        "category": cat,
        "target": 11.0 if cat == "REG" else 14.0,
        "loss": 0.03 if cat in ("REG", "Ply chilka") else 0.01,
        "drying": 0.85 if cat in ("PIne(Wet)", "REG", "Ply chilka") else 0.15,
        "overhead": 3.5,
    }

# ============================================================
# FIXED: Effective Freight Calculation
# ============================================================
def get_effective_freight(row):
    """
    Priority:
      1. If Transportation Amount > 0, use it as-is.
      2. If Transport Type explicitly says Self Pickup / Own Pick-up => 1000.
      3. If Transport Type explicitly says Own Truck => 8000.
      4. Legacy 'By Vehicle' ONLY gets 1000 if Transporter Name actually contains 'own'
         (NOT blank/None — because blank transporter means no freight info).
      5. Otherwise 0.
    """
    amt = safe_float(row.get("Transportation Amount"), 0.0)
    if amt > 0:
        return amt

    tt = str(row.get("Transport Type", "") or "").strip().lower()
    tr = str(row.get("Transporter Name", "") or "").strip().lower()

    # New dropdown values
    if "self pickup" in tt or "own pick-up" in tt or "own pickup" in tt:
        return 1000.0
    if "own truck" in tt:
        return 8000.0

    # Legacy "By Vehicle" — only if transporter explicitly says own
    if tt == "by vehicle" and ("own vehicle" in tr or tr == "own"):
        return 1000.0

    # Blank / None transporter => no auto freight
    return 0.0

df["Total Freight"] = df.apply(get_effective_freight, axis=1)
df["Landed Amount"] = df["Amount"] + df["Total Freight"] + df["Other Charges"]

# ============================================================
# GLOBAL FILTERS
# ============================================================
st.markdown("### 🎯 Report Filters")
f1, f2, f3 = st.columns([2, 1.5, 1.5])
farm_vals = sorted([v for v in df["Farm Name"].dropna().unique().tolist() if v not in ("", "None")])
with f1: selected_farm = st.selectbox("🏞️ Farm", ["All Farms"] + farm_vals, index=0)
year_vals = sorted([int(y) for y in df["Year"].dropna().unique().tolist()], reverse=True)
with f2: selected_year = st.selectbox("📅 Year", ["All"] + year_vals, index=0)
month_names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
with f3: selected_month = st.selectbox("🗓️ Month", ["All"] + month_names, index=0)

mask = pd.Series(True, index=df.index)
if selected_farm != "All Farms": mask &= df["Farm Name"] == selected_farm
if selected_year != "All": mask &= df["Year"] == selected_year
if selected_month != "All": mask &= df["Month"].str.lower() == selected_month.lower()
fdf = df.loc[mask].copy()
if fdf.empty:
    st.warning("No records match the selected Farm / Year / Month filter.")
    st.stop()

st.caption(f"Showing **{len(fdf):,}** purchases | Farm: **{selected_farm}** | Period: **{selected_month} {selected_year}**")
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
    total_landed = fdf["Landed Amount"].sum()
    total_pur = fdf["Amount"].sum()
    total_frt = fdf["Total Freight"].sum()
    total_oth = fdf["Other Charges"].sum()
    avg_moisture = (fdf["Moisture %"] * fdf["Qty"]).sum() / total_qty if total_qty > 0 else 0
    dry_qty = total_qty * (1 - (avg_moisture / 100))
    avg_dry_cost = total_landed / dry_qty if dry_qty > 0 else 0

    k1, k2, k3, k4, k5 = st.columns(5)
    with k1: st.metric("📦 Total Qty (MT)", f"{total_qty/1000:,.2f}")
    with k2: st.metric("🌿 Dry Qty (MT)", f"{dry_qty/1000:,.2f}")
    with k3: st.metric("💰 Total Landed (₹)", f"₹{total_landed/100000:,.2f} L")
    with k4: st.metric("💧 Avg Moisture", f"{avg_moisture:.2f}%")
    with k5: st.metric("🎯 Effective Dry Cost/kg", f"₹{avg_dry_cost:,.2f}")

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2 = st.columns([7, 5])
    with c1:
        st.markdown("#### Procurement Trend")
        trend_df = fdf.dropna(subset=["Date"]).copy()
        if not trend_df.empty:
            trend_df["Month_Year"] = trend_df["Date"].dt.strftime("%b %Y")
            tg = trend_df.groupby("Month_Year").agg(Cost=("Landed Amount", "sum")).reset_index()
            fig = px.area(tg, x="Month_Year", y="Cost", title="Spend by Month", markers=True, color_discrete_sequence=["#2e7d32"])
            fig.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", xaxis_title="", yaxis_title="Amount (₹)", margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.markdown("#### Farm Distribution")
        farm_df = fdf.groupby("Farm Name").agg(Qty=("Qty", "sum"), Amount=("Landed Amount", "sum")).reset_index()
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
        t_amt = grp["Landed Amount"].sum()
        dry_q = q * (1 - m / 100)
        farm_rows.append({
            "Farm": farm, "Purchases": len(grp),
            "Qty (MT)": q / 1000, "Dry Qty (MT)": dry_q / 1000, "Moisture %": m / 100.0,
            "Purchase Amt": p_amt, "Freight Amt": f_amt, "Other Charges": o_amt,
            "Total Landed Amt": t_amt, "Avg Cost/kg": t_amt / q,
            "Dry Cost/kg": t_amt / dry_q if dry_q > 0 else 0
        })
    if farm_rows:
        fdf_sum = pd.DataFrame(farm_rows).sort_values("Qty (MT)", ascending=False)
        g_dry = total_qty * (1 - avg_moisture / 100)
        grand_total = {
            "Farm": "GRAND TOTAL", "Purchases": len(fdf),
            "Qty (MT)": total_qty / 1000, "Dry Qty (MT)": g_dry / 1000, "Moisture %": avg_moisture / 100.0,
            "Purchase Amt": total_pur, "Freight Amt": total_frt, "Other Charges": total_oth,
            "Total Landed Amt": total_landed, "Avg Cost/kg": total_landed / total_qty if total_qty > 0 else 0,
            "Dry Cost/kg": total_landed / g_dry if g_dry > 0 else 0
        }
        fdf_sum = pd.concat([fdf_sum, pd.DataFrame([grand_total])], ignore_index=True)
        fmt1 = {
            "Purchases": "{:,.0f}", "Qty (MT)": "{:,.2f}", "Dry Qty (MT)": "{:,.2f}", "Moisture %": "{:.2%}",
            "Purchase Amt": "₹{:,.2f}", "Freight Amt": "₹{:,.2f}", "Other Charges": "₹{:,.2f}",
            "Total Landed Amt": "₹{:,.2f}", "Avg Cost/kg": "₹{:.2f}", "Dry Cost/kg": "₹{:.2f}"
        }
        render_excel_table(fdf_sum, fmt1)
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
        avg_cost_kg = pur_amt / qty if qty > 0 else 0
        frt_per_kg = frt_amt / qty if qty > 0 else 0
        total_cost_kg = avg_cost_kg + frt_per_kg
        dry_cost_kg = total_cost_kg / (1 - moist_pct) if moist_pct < 1 else 0
        emp_rows.append({
            "EMPLOYEE": emp,
            "Saw Dust Qty(Tonne)": qty / 1000.0,
            "Moisture Qty": moist_qty / 1000.0,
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
            "EMPLOYEE": "TOTAL", "Saw Dust Qty(Tonne)": tq / 1000, "Moisture Qty": tm_qty / 1000,
            "Moist %": tm_pct, "AVG COST KG": t_avg, "FRT PER KG": t_frt_kg,
            "TOTAL COST PER KG": t_tot, "TOTAL COST / KG W/O MOISTURE": t_dry
        }
        emp_df = pd.concat([emp_df, pd.DataFrame([total_row])], ignore_index=True)
        fmt2 = {
            "Saw Dust Qty(Tonne)": "{:,.2f}", "Moisture Qty": "{:,.2f}", "Moist %": "{:.2%}",
            "AVG COST KG": "₹{:.2f}", "FRT PER KG": "₹{:.2f}",
            "TOTAL COST PER KG": "₹{:.2f}", "TOTAL COST / KG W/O MOISTURE": "₹{:.2f}"
        }
        render_excel_table(emp_df, fmt2)
        st.download_button("⬇️ Download Employee Cost Sheet Excel", data=to_excel_bytes(emp_df, "Employee Cost"), file_name="employee_cost_sheet.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    else:
        st.info("No employee data for this filter.")

# ------------------------------------------------------------
# TAB 3: SUPPLIER LANDED & PRODUCTION COST SHEET
# ------------------------------------------------------------
with tab3:
    st.markdown("#### 🏢 Supplier Landed Cost & Production Cost Sheet")
    st.caption("Parameters (Target, Process Loss %, Drying Cost, Other Overhead) are pulled live from 📦 Item Master. Consumables are excluded from Biomass Cost Sheet.")

    items_df_clean = items_df.copy()
    if "Purchase ID" not in items_df_clean.columns: items_df_clean["Purchase ID"] = ""
    items_df_clean["Purchase ID"] = items_df_clean["Purchase ID"].astype(str).str.strip()
    linked_ids = set(items_df_clean.loc[items_df_clean["Purchase ID"] != "", "Purchase ID"].unique())

    exploded_rows = []
    consumable_rows = []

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
            if sub_qty <= 0: sub_qty = header_qty if header_qty > 0 else 1.0
            for _, li in sub.iterrows():
                lqty = float(pd.to_numeric(li.get("Qty"), errors="coerce") or 0)
                if lqty <= 0: continue
                share = lqty / sub_qty
                l_item = str(li.get("Item", "")).strip()
                l_moist = float(pd.to_numeric(li.get("Moisture %"), errors="coerce") or 0)
                l_amt = float(pd.to_numeric(li.get("Amount"), errors="coerce") or 0)
                l_moist_qty = lqty * l_moist / 100.0
                cfg = get_item_params(l_item, l_moist, party)

                if cfg["category"].strip().lower() == "consumable":
                    consumable_rows.append({
                        "FARM": farm, "SUPPLIER": party, "Item": l_item,
                        "Cost Category": cfg["category"], "Qty": lqty,
                        "Moisture %": l_moist, "Amount": l_amt,
                        "Freight Amt": header_frt * share, "Other Amt": header_oth * share
                    })
                    continue

                exploded_rows.append({
                    "FARM": farm, "SUPPLIER": party, "TYPE": cfg["category"],
                    "Qty": lqty, "Moisture Qty": l_moist_qty, "Moist %": l_moist,
                    "Purchase Amt": l_amt, "Freight Amt": header_frt * share, "Other Amt": header_oth * share,
                    "Target": cfg["target"], "Loss %": cfg["loss"], "Drying": cfg["drying"], "Overhead": cfg["overhead"]
                })
        else:
            if header_qty <= 0: continue
            l_moist_qty = float(p["Moisture Qty"] or (header_qty * header_moist_pct / 100.0))
            cfg = get_item_params(header_item, header_moist_pct, party)
            if cfg["category"].strip().lower() == "consumable":
                consumable_rows.append({
                    "FARM": farm, "SUPPLIER": party, "Item": header_item,
                    "Cost Category": cfg["category"], "Qty": header_qty,
                    "Moisture %": header_moist_pct, "Amount": float(p["Amount"] or 0),
                    "Freight Amt": header_frt, "Other Amt": header_oth
                })
                continue
            exploded_rows.append({
                "FARM": farm, "SUPPLIER": party, "TYPE": cfg["category"],
                "Qty": header_qty, "Moisture Qty": l_moist_qty, "Moist %": header_moist_pct,
                "Purchase Amt": float(p["Amount"] or 0), "Freight Amt": header_frt, "Other Amt": header_oth,
                "Target": cfg["target"], "Loss %": cfg["loss"], "Drying": cfg["drying"], "Overhead": cfg["overhead"]
            })

    exp_df = pd.DataFrame(exploded_rows)
    if exp_df.empty:
        st.info("No biomass item data for this filter (or only Consumables found).")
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

            pur_kg = pur_amt / qty
            frt_kg = frt_amt / qty
            oth_kg = oth_amt / qty
            tot_kg = pur_kg + frt_kg + oth_kg
            eff_dry = tot_kg / (1 - moist) if moist < 1 else 0

            w_loss = (group["Loss %"] * group["Qty"]).sum() / qty
            w_drying = (group["Drying"] * group["Qty"]).sum() / qty
            w_overhead = (group["Overhead"] * group["Qty"]).sum() / qty
            w_target = (group["Target"] * group["Qty"]).sum() / qty

            process_loss = eff_dry * w_loss
            total_cost = eff_dry + w_drying + process_loss + w_overhead
            variance = total_cost - w_target

            row_dict = {
                "SUPPLIER": party, "TYPE": typ,
                "Saw Dust Qty(Tonne)": qty / 1000.0,
                "Moisture Qty": m_qty / 1000.0, "Moist %": moist,
                "PURCHASE COST KG": pur_kg, "FRT PER KG": frt_kg, "OTHER PER KG": oth_kg,
                "TOTAL COST PER KG": tot_kg, "EFFECTIVE COST DRY MATERIAL": eff_dry,
                "PURCHASE AMT": pur_amt, "FRT AMT": frt_amt, "OTHER EXP": oth_amt,
                "Process loss %": w_loss, "Drying Cost": w_drying, "Process Loss": process_loss,
                "Other Overhead": w_overhead, "TARGET": w_target,
                "Total Cost (₹/kg)": total_cost, "Var vs Target": variance
            }
            if selected_farm == "All Farms":
                row_dict = {"FARM": farm_k, **row_dict}
            supp_rows.append(row_dict)

        supp_base = pd.DataFrame(supp_rows).sort_values(["SUPPLIER", "TYPE"])

        def make_summary_row(sub_df, label):
            if sub_df.empty: return None
            q_tonne = sub_df["Saw Dust Qty(Tonne)"].sum()
            if q_tonne <= 0: return None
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
            w_overhead = (sub_df["Other Overhead"] * sub_df["Saw Dust Qty(Tonne)"]).sum() / q_tonne
            w_target = (sub_df["TARGET"] * sub_df["Saw Dust Qty(Tonne)"]).sum() / q_tonne

            proc_loss = eff * w_loss
            tot_cost = eff + w_drying + proc_loss + w_overhead
            var = tot_cost - w_target

            base = {
                "SUPPLIER": label, "TYPE": "",
                "Saw Dust Qty(Tonne)": q_tonne, "Moisture Qty": mq_tonne, "Moist %": m_pct,
                "PURCHASE COST KG": p_kg, "FRT PER KG": f_kg, "OTHER PER KG": o_kg,
                "TOTAL COST PER KG": t_kg, "EFFECTIVE COST DRY MATERIAL": eff,
                "PURCHASE AMT": p_amt, "FRT AMT": f_amt, "OTHER EXP": o_amt,
                "Process loss %": w_loss, "Drying Cost": w_drying, "Process Loss": proc_loss,
                "Other Overhead": w_overhead, "TARGET": w_target,
                "Total Cost (₹/kg)": tot_cost, "Var vs Target": var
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
            ("PINE", supp_base["TYPE"].isin(["PIne(Wet)", "PIne(DRY)"]))
        ]:
            sub = supp_base.loc[cond]
            if not sub.empty:
                r = make_summary_row(sub, cat_label)
                if r: summary_frames.append(r)

        supp_display = pd.concat([supp_base, pd.DataFrame(summary_frames)], ignore_index=True) if summary_frames else supp_base.copy()
        fmt3 = {
            "Saw Dust Qty(Tonne)": "{:,.2f}", "Moisture Qty": "{:,.2f}", "Moist %": "{:.2%}",
            "PURCHASE COST KG": "₹{:.2f}", "FRT PER KG": "₹{:.2f}", "OTHER PER KG": "₹{:.2f}",
            "TOTAL COST PER KG": "₹{:.2f}", "EFFECTIVE COST DRY MATERIAL": "₹{:.2f}",
            "PURCHASE AMT": "₹{:,.2f}", "FRT AMT": "₹{:,.2f}", "OTHER EXP": "₹{:,.2f}",
            "Process loss %": "{:.2%}", "Drying Cost": "₹{:.2f}", "Process Loss": "₹{:.2f}",
            "Other Overhead": "₹{:.2f}", "TARGET": "₹{:.2f}",
            "Total Cost (₹/kg)": "₹{:.2f}", "Var vs Target": "₹{:+.2f}"
        }
        if selected_farm == "All Farms": fmt3["FARM"] = "{}"
        render_excel_table(supp_display, fmt3, is_supplier_sheet=True)
        st.download_button("⬇️ Download Supplier Cost Sheet Excel", data=to_excel_bytes(supp_display, "Supplier Cost"), file_name="supplier_cost_sheet.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

    if consumable_rows:
        st.markdown("---")
        st.markdown("#### 🚫 Excluded Consumables (Not part of Biomass Cost Sheet)")
        st.caption("These items are marked as 'Consumable' in Item Master and are excluded from Biomass Supplier Cost Sheet.")
        cdf = pd.DataFrame(consumable_rows).sort_values(["SUPPLIER", "Item"])
        fmt_c = {
            "Qty": "{:,.2f}", "Moisture %": "{:.2%}",
            "Amount": "₹{:,.2f}", "Freight Amt": "₹{:,.2f}", "Other Amt": "₹{:,.2f}"
        }
        render_excel_table(cdf, fmt_c)

# ------------------------------------------------------------
# TAB 4: MONTHLY P&L BREAKDOWN
# ------------------------------------------------------------
with tab4:
    st.markdown("### 📅 Monthly P&L Breakdown")
    st.caption("Summary by Supplier with bottom-line totals and consistent landed cost (Purchase + Freight + Other).")
    supp_rows = []
    for (farm, party), group in fdf.groupby(["Farm Name", "Party name"]):
        if not party or party in ("None", "Unknown"): continue
        qty = group["Qty"].sum()
        if qty == 0: continue
        amt = group["Amount"].sum()
        frt = group["Total Freight"].sum()
        oth = group["Other Charges"].sum()
        landed_amt = amt + frt + oth
        moist = (group["Moisture %"] * group["Qty"]).sum() / qty
        pur_c = amt / qty
        frt_c = frt / qty
        oth_c = oth / qty
        tot_c = pur_c + frt_c + oth_c
        dry_c = tot_c / (1 - moist / 100) if moist < 100 else 0
        dry_wt = qty * (1 - moist / 100) / 1000
        row_dict = {
            "SUPPLIER": party, "Qty(Tonne)": qty / 1000, "Moist %": moist / 100.0,
            "PURCHASE/kg": pur_c, "FRT/kg": frt_c, "OTHER/kg": oth_c,
            "TOTAL COST/kg": tot_c, "EFFECTIVE COST": dry_c,
            "PURCHASE AMT": amt, "FRT AMT": frt, "OTHER AMT": oth,
            "TOTAL LANDED AMT": landed_amt, "Dry Wt (Tonne)": dry_wt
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
        tot_landed = tot_pur + tot_frt + tot_oth
        tot_dry_wt = tot_qty * (1 - tot_moist_raw / 100) / 1000
        tot_pur_kg = tot_pur / tot_qty if tot_qty > 0 else 0
        tot_frt_kg = tot_frt / tot_qty if tot_qty > 0 else 0
        tot_oth_kg = tot_oth / tot_qty if tot_qty > 0 else 0
        tot_all_kg = tot_pur_kg + tot_frt_kg + tot_oth_kg
        tot_eff = tot_all_kg / (1 - tot_moist_raw / 100) if tot_moist_raw < 100 else 0
        total_row = {
            "SUPPLIER": "TOTAL", "Qty(Tonne)": tot_qty / 1000, "Moist %": tot_moist_raw / 100.0,
            "PURCHASE/kg": tot_pur_kg, "FRT/kg": tot_frt_kg, "OTHER/kg": tot_oth_kg,
            "TOTAL COST/kg": tot_all_kg, "EFFECTIVE COST": tot_eff,
            "PURCHASE AMT": tot_pur, "FRT AMT": tot_frt, "OTHER AMT": tot_oth,
            "TOTAL LANDED AMT": tot_landed, "Dry Wt (Tonne)": tot_dry_wt
        }
        if selected_farm == "All Farms":
            total_row = {"FARM": "", **total_row}
        mdf_display = pd.concat([mdf_display, pd.DataFrame([total_row])], ignore_index=True)
        fmt4 = {
            "Qty(Tonne)": "{:,.2f}", "Moist %": "{:.2%}", "PURCHASE/kg": "₹{:.2f}",
            "FRT/kg": "₹{:.2f}", "OTHER/kg": "₹{:.2f}", "TOTAL COST/kg": "₹{:.2f}",
            "EFFECTIVE COST": "₹{:.2f}", "PURCHASE AMT": "₹{:,.2f}", "FRT AMT": "₹{:,.2f}",
            "OTHER AMT": "₹{:,.2f}", "TOTAL LANDED AMT": "₹{:,.2f}", "Dry Wt (Tonne)": "{:,.2f}"
        }
        if selected_farm == "All Farms": fmt4["FARM"] = "{}"
        render_excel_table(mdf_display, fmt4)
        st.download_button("⬇️ Download Monthly P&L Excel", data=to_excel_bytes(mdf_display, "Monthly P&L"), file_name=f"monthly_pl_{selected_month}_{selected_year}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    else:
        st.info("No detailed breakdown available for this filter.")
