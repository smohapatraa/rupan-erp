import streamlit as st
import pandas as pd
import io
from core import sheets_db
from core import auth

auth.require_login()
user = auth.current_user()

st.title("💰 Payment & Balance Log")

# ==========================================================
# Helpers
# ==========================================================
def safe_float(val, default=0.0):
    try:
        if val is None or str(val).strip() == "":
            return default
        return float(str(val).replace(",", ""))
    except Exception:
        return default

def get_effective_freight(row):
    """Same logic as Dashboard Cost Sheet so Payment matches Cost Sheet."""
    amt = safe_float(row.get("Transportation Amount"), 0.0)
    if amt > 0:
        return amt
    tt = str(row.get("Transport Type", "") or "").strip().lower()
    tr = str(row.get("Transporter Name", "") or "").strip().lower()
    if "self pickup" in tt or "own pick-up" in tt or "own pickup" in tt:
        return 1000.0
    if "own truck" in tt:
        return 8000.0
    if tt == "by vehicle" and ("own vehicle" in tr or tr == "own"):
        return 1000.0
    return 0.0

def to_excel_bytes(df: pd.DataFrame, sheet_name="Payment Log") -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buf.getvalue()

# ==========================================================
# Load purchases
# ==========================================================
@st.cache_data(ttl=300, show_spinner="Loading payment data…")
def load_purchases():
    return sheets_db.list_all("purchases")

try:
    purchases = load_purchases()
except Exception as e:
    st.error(f"Failed to load purchases: {e}")
    st.stop()

if not purchases:
    st.info("No purchases recorded yet.")
    st.stop()

df = pd.DataFrame(purchases)

# Clean numeric columns
num_cols = [
    "Amount", "CGST", "SGST", "IGST", "GST",
    "Saw Dust Payment", "Transportation Amount", "Transport Payment", "Other Charges"
]
for c in num_cols:
    if c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    else:
        df[c] = 0.0

for c in ["Transport Type", "Transporter Name", "Farm Name", "Party name", "Invoice no", "Payment Remarks"]:
    if c not in df.columns:
        df[c] = ""
    df[c] = df[c].fillna("").astype(str).str.strip()

df["Date"] = pd.to_datetime(df.get("Date"), errors="coerce")
df["Month"] = df.get("Month", "").astype(str).str.strip()
df["Year"] = pd.to_numeric(df.get("Year"), errors="coerce")

# ==========================================================
# Derived Payment / Balance columns
# ==========================================================
# GST used: manual GST column if > 0 else sum of CGST+SGST+IGST
df["GST_Used"] = df.apply(
    lambda r: r["GST"] if r["GST"] > 0 else (r["CGST"] + r["SGST"] + r["IGST"]),
    axis=1
)
df["Material Payable"] = df["Amount"] + df["GST_Used"]
df["Material Balance"] = df["Material Payable"] - df["Saw Dust Payment"]

df["Transport Payable"] = df.apply(get_effective_freight, axis=1)
df["Transport Balance"] = df["Transport Payable"] - df["Transport Payment"]

df["Total Outstanding"] = df["Material Balance"] + df["Transport Balance"]

# ==========================================================
# Global Filters
# ==========================================================
st.markdown("### 🎯 Filters")
f1, f2, f3, f4 = st.columns([2, 1.5, 1.5, 2])

farm_vals = sorted([v for v in df["Farm Name"].dropna().unique().tolist() if v not in ("", "None")])
with f1:
    selected_farm = st.selectbox("🏞️ Farm", ["All Farms"] + farm_vals, index=0)

year_vals = sorted([int(y) for y in df["Year"].dropna().unique().tolist()], reverse=True)
with f2:
    selected_year = st.selectbox("📅 Year", ["All"] + year_vals, index=0)

month_names = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]
with f3:
    selected_month = st.selectbox("🗓️ Month", ["All"] + month_names, index=0)

with f4:
    search_party = st.text_input("🔍 Search Party / Invoice", "")

pay_filter = st.selectbox(
    "Payment Status Filter",
    ["All", "Material Outstanding", "Material Fully Paid", "Transport Outstanding", "Transport Fully Paid", "Fully Settled"],
    index=0
)

mask = pd.Series(True, index=df.index)
if selected_farm != "All Farms":
    mask &= df["Farm Name"] == selected_farm
if selected_year != "All":
    mask &= df["Year"] == selected_year
if selected_month != "All":
    mask &= df["Month"].str.lower() == selected_month.lower()
if search_party.strip():
    q = search_party.strip().lower()
    mask &= (
        df["Party name"].str.lower().str.contains(q, na=False)
        | df["Invoice no"].str.lower().str.contains(q, na=False)
        | df["Purchase ID"].str.lower().str.contains(q, na=False)
    )

fdf = df.loc[mask].copy()

if pay_filter == "Material Outstanding":
    fdf = fdf[fdf["Material Balance"] > 0.01]
elif pay_filter == "Material Fully Paid":
    fdf = fdf[fdf["Material Balance"] <= 0.01]
elif pay_filter == "Transport Outstanding":
    fdf = fdf[fdf["Transport Balance"] > 0.01]
elif pay_filter == "Transport Fully Paid":
    fdf = fdf[fdf["Transport Balance"] <= 0.01]
elif pay_filter == "Fully Settled":
    fdf = fdf[(fdf["Material Balance"] <= 0.01) & (fdf["Transport Balance"] <= 0.01)]

if fdf.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ==========================================================
# KPI Summary
# ==========================================================
st.markdown("---")
k1, k2, k3, k4, k5, k6 = st.columns(6)

tot_mat_payable = fdf["Material Payable"].sum()
tot_mat_paid = fdf["Saw Dust Payment"].sum()
tot_mat_bal = fdf["Material Balance"].sum()
tot_frt_payable = fdf["Transport Payable"].sum()
tot_frt_paid = fdf["Transport Payment"].sum()
tot_frt_bal = fdf["Transport Balance"].sum()

with k1: st.metric("🧾 Material Payable", f"₹{tot_mat_payable/100000:,.2f} L")
with k2: st.metric("✅ Material Paid", f"₹{tot_mat_paid/100000:,.2f} L")
with k3: st.metric("⏳ Material Balance", f"₹{tot_mat_bal/100000:,.2f} L")
with k4: st.metric("🚚 Freight Payable", f"₹{tot_frt_payable/100000:,.2f} L")
with k5: st.metric("💵 Freight Paid", f"₹{tot_frt_paid/100000:,.2f} L")
with k6: st.metric("⚠️ Freight Balance", f"₹{tot_frt_bal/100000:,.2f} L")

st.caption(f"Showing **{len(fdf):,}** invoices | Farm: **{selected_farm}** | Period: **{selected_month} {selected_year}**")
st.markdown("---")

# ==========================================================
# Tabs
# ==========================================================
tab1, tab2, tab3 = st.tabs([
    "🏢 Supplier Outstanding Summary",
    "🧾 Invoice-wise Payment Table",
    "✏️ Update Payment"
])

# ==========================================================
# TAB 1: Supplier-wise Outstanding Summary
# ==========================================================
with tab1:
    st.markdown("#### 🏢 Supplier-wise Outstanding Summary")

    grp_cols = ["Farm Name", "Party name"] if selected_farm == "All Farms" else ["Party name"]

    supp_rows = []
    for key, grp in fdf.groupby(grp_cols):
        if selected_farm == "All Farms":
            farm_k, party = key
        else:
            farm_k = selected_farm
            party = key

        if not party or party == "None":
            continue

        mat_payable = grp["Material Payable"].sum()
        mat_paid = grp["Saw Dust Payment"].sum()
        mat_bal = grp["Material Balance"].sum()
        gst_used = grp["GST_Used"].sum()
        frt_payable = grp["Transport Payable"].sum()
        frt_paid = grp["Transport Payment"].sum()
        frt_bal = grp["Transport Balance"].sum()
        tot_bal = grp["Total Outstanding"].sum()

        row = {
            "SUPPLIER": party,
            "Invoices": len(grp),
            "Material Payable": mat_payable,
            "GST": gst_used,
            "Material Paid": mat_paid,
            "Material Balance": mat_bal,
            "Freight Payable": frt_payable,
            "Freight Paid": frt_paid,
            "Freight Balance": frt_bal,
            "Total Outstanding": tot_bal
        }
        if selected_farm == "All Farms":
            row = {"FARM": farm_k, **row}
        supp_rows.append(row)

    if supp_rows:
        supp_df = pd.DataFrame(supp_rows).sort_values("Total Outstanding", ascending=False)

        # TOTAL row
        total_row = {
            "SUPPLIER": "TOTAL",
            "Invoices": len(fdf),
            "Material Payable": tot_mat_payable,
            "GST": fdf["GST_Used"].sum(),
            "Material Paid": tot_mat_paid,
            "Material Balance": tot_mat_bal,
            "Freight Payable": tot_frt_payable,
            "Freight Paid": tot_frt_paid,
            "Freight Balance": tot_frt_bal,
            "Total Outstanding": fdf["Total Outstanding"].sum()
        }
        if selected_farm == "All Farms":
            total_row = {"FARM": "", **total_row}

        supp_df = pd.concat([supp_df, pd.DataFrame([total_row])], ignore_index=True)

        def highlight_total(row):
            first_vals = f"{row.iloc[0]} {row.iloc[1] if len(row) > 1 else ''}".upper()
            if "TOTAL" in first_vals:
                return [
                    "font-weight: 800; background-color: #c8e6c9; color: #064e3b; "
                    "border-top: 3px solid #065f46; border-bottom: 3px solid #065f46;"
                ] * len(row)
            return [""] * len(row)

        fmt_s = {
            "Invoices": "{:,.0f}",
            "Material Payable": "₹{:,.2f}",
            "GST": "₹{:,.2f}",
            "Material Paid": "₹{:,.2f}",
            "Material Balance": "₹{:,.2f}",
            "Freight Payable": "₹{:,.2f}",
            "Freight Paid": "₹{:,.2f}",
            "Freight Balance": "₹{:,.2f}",
            "Total Outstanding": "₹{:,.2f}"
        }
        if selected_farm == "All Farms":
            fmt_s["FARM"] = "{}"

        st.dataframe(
            supp_df.style.format(fmt_s, na_rep="").apply(highlight_total, axis=1),
            use_container_width=True, hide_index=True, height=420
        )

        st.download_button(
            "⬇️ Download Supplier Outstanding Excel",
            data=to_excel_bytes(supp_df, "Supplier Outstanding"),
            file_name=f"supplier_outstanding_{selected_month}_{selected_year}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    else:
        st.info("No supplier data.")

# ==========================================================
# TAB 2: Invoice-wise Payment Table
# ==========================================================
with tab2:
    st.markdown("#### 🧾 Invoice-wise Payment & Balance Table")

    inv_cols = [
        "Purchase ID", "Date", "Invoice no", "Party name", "Farm Name",
        "Amount", "GST_Used", "Material Payable", "Saw Dust Payment", "Material Balance",
        "Transportation Amount", "Transport Payable", "Transport Payment", "Transport Balance",
        "Total Outstanding", "Payment Remarks"
    ]
    inv_df = fdf[[c for c in inv_cols if c in fdf.columns]].copy()
    inv_df = inv_df.rename(columns={
        "GST_Used": "GST Used",
        "Saw Dust Payment": "Material Paid",
        "Transport Payment": "Freight Paid"
    })

    fmt_inv = {
        "Amount": "₹{:,.2f}",
        "GST Used": "₹{:,.2f}",
        "Material Payable": "₹{:,.2f}",
        "Material Paid": "₹{:,.2f}",
        "Material Balance": "₹{:,.2f}",
        "Transportation Amount": "₹{:,.2f}",
        "Transport Payable": "₹{:,.2f}",
        "Freight Paid": "₹{:,.2f}",
        "Transport Balance": "₹{:,.2f}",
        "Total Outstanding": "₹{:,.2f}"
    }

    st.dataframe(
        inv_df.style.format(fmt_inv, na_rep=""),
        use_container_width=True, hide_index=True, height=460
    )

    st.download_button(
        "⬇️ Download Invoice Payment Excel",
        data=to_excel_bytes(inv_df, "Invoice Payments"),
        file_name=f"invoice_payments_{selected_month}_{selected_year}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )

# ==========================================================
# TAB 3: Update Payment
# ==========================================================
with tab3:
    st.markdown("#### ✏️ Update Payment & Remarks")
    st.caption("Select an invoice below, update **Material Paid (Saw Dust Payment)**, **GST (optional override)**, **Freight Paid (Transport Payment)** and remarks, then save.")

    options = [""] + [
        f"{r['Purchase ID']} | {r.get('Invoice no','')} | {r.get('Party name','')} | ₹{r['Total Outstanding']:,.0f} bal"
        for _, r in fdf.sort_values(["Date", "Purchase ID"], ascending=[False, False]).iterrows()
    ]
    sel_label = st.selectbox("Select Invoice", options)

    if sel_label:
        sel_id = sel_label.split("|")[0].strip()
        row = next((p for p in purchases if str(p.get("Purchase ID", "")).strip() == sel_id), None)
        if not row:
            st.error("Purchase not found.")
        else:
            # Current values
            cur_amt = safe_float(row.get("Amount"), 0.0)
            cur_cgst = safe_float(row.get("CGST"), 0.0)
            cur_sgst = safe_float(row.get("SGST"), 0.0)
            cur_igst = safe_float(row.get("IGST"), 0.0)
            cur_gst_manual = safe_float(row.get("GST"), 0.0)
            cur_mat_paid = safe_float(row.get("Saw Dust Payment"), 0.0)
            cur_frt_payable = get_effective_freight(row)
            cur_frt_paid = safe_float(row.get("Transport Payment"), 0.0)
            cur_remarks = str(row.get("Payment Remarks", "") or "").strip()

            gst_used = cur_gst_manual if cur_gst_manual > 0 else (cur_cgst + cur_sgst + cur_igst)
            cur_mat_payable = cur_amt + gst_used
            cur_mat_bal = cur_mat_payable - cur_mat_paid
            cur_frt_bal = cur_frt_payable - cur_frt_paid

            st.markdown(f"**Invoice No:** {row.get('Invoice no')} | **Date:** {row.get('Date')} | **Party:** {row.get('Party name')} | **Farm:** {row.get('Farm Name')}")
            c1, c2, c3, c4 = st.columns(4)
            with c1: st.metric("Material Payable", f"₹{cur_mat_payable:,.2f}")
            with c2: st.metric("Material Balance", f"₹{cur_mat_bal:,.2f}")
            with c3: st.metric("Freight Payable", f"₹{cur_frt_payable:,.2f}")
            with c4: st.metric("Freight Balance", f"₹{cur_frt_bal:,.2f}")

            with st.form("update_payment_form"):
                p1, p2, p3 = st.columns(3)
                with p1:
                    new_mat_paid = st.number_input(
                        "Material Paid (Saw Dust Payment) ₹",
                        value=cur_mat_paid, min_value=0.0, step=100.0, format="%.2f"
                    )
                with p2:
                    new_gst = st.number_input(
                        "GST Override (₹) — leave 0 to auto use CGST+SGST+IGST",
                        value=cur_gst_manual, min_value=0.0, step=10.0, format="%.2f"
                    )
                with p3:
                    new_frt_paid = st.number_input(
                        "Freight Paid (Transport Payment) ₹",
                        value=cur_frt_paid, min_value=0.0, step=100.0, format="%.2f"
                    )

                new_remarks = st.text_input("Payment Remarks", value=cur_remarks, placeholder="e.g. UTR / Cheque No / Partial payment note")

                st.caption(f"Auto GST from invoice taxes (CGST+SGST+IGST) = ₹{cur_cgst + cur_sgst + cur_igst:,.2f}. "
                           f"Enter GST override only if you need to replace it.")

                save = st.form_submit_button("💾 Save Payment Update", use_container_width=True, type="primary")

                if save:
                    patch = {
                        "Saw Dust Payment": new_mat_paid,
                        "GST": new_gst,
                        "Transport Payment": new_frt_paid,
                        "Payment Remarks": new_remarks.strip()
                    }
                    try:
                        sheets_db.update_row("purchases", sel_id, patch, user_id=user["User ID"])
                        st.cache_data.clear()
                        st.success(f"✅ Payment updated for {sel_id}!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error updating payment: {e}")
