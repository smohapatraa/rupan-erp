import streamlit as st
import pandas as pd
from datetime import date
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

def to_excel_bytes(df, sheet_name="Payment Log"):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buf.getvalue()

# ==========================================================
# Load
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

num_cols = ["Amount", "CGST", "SGST", "IGST", "GST",
            "Saw Dust Payment", "Transportation Amount", "Transport Payment", "Other Charges"]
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

# Derived payment fields
df["GST_Used"] = df.apply(lambda r: r["GST"] if r["GST"] > 0 else (r["CGST"] + r["SGST"] + r["IGST"]), axis=1)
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
with f1: selected_farm = st.selectbox("🏞️ Farm", ["All Farms"] + farm_vals, index=0)

year_vals = sorted([int(y) for y in df["Year"].dropna().unique().tolist()], reverse=True)
with f2: selected_year = st.selectbox("📅 Year", ["All"] + year_vals, index=0)

month_names = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]
with f3: selected_month = st.selectbox("🗓️ Month", ["All"] + month_names, index=0)
with f4: search_party = st.text_input("🔍 Search Party / Invoice", "")

pay_filter = st.selectbox(
    "Payment Status Filter",
    ["All", "Material Outstanding", "Material Fully Paid", "Transport Outstanding",
     "Transport Fully Paid", "Fully Settled"], index=0
)

mask = pd.Series(True, index=df.index)
if selected_farm != "All Farms": mask &= df["Farm Name"] == selected_farm
if selected_year != "All": mask &= df["Year"] == selected_year
if selected_month != "All": mask &= df["Month"].str.lower() == selected_month.lower()
if search_party.strip():
    q = search_party.strip().lower()
    mask &= (df["Party name"].str.lower().str.contains(q, na=False)
             | df["Invoice no"].str.lower().str.contains(q, na=False)
             | df["Purchase ID"].str.lower().str.contains(q, na=False))

fdf = df.loc[mask].copy()
if pay_filter == "Material Outstanding": fdf = fdf[fdf["Material Balance"] > 0.01]
elif pay_filter == "Material Fully Paid": fdf = fdf[fdf["Material Balance"] <= 0.01]
elif pay_filter == "Transport Outstanding": fdf = fdf[fdf["Transport Balance"] > 0.01]
elif pay_filter == "Transport Fully Paid": fdf = fdf[fdf["Transport Balance"] <= 0.01]
elif pay_filter == "Fully Settled": fdf = fdf[(fdf["Material Balance"] <= 0.01) & (fdf["Transport Balance"] <= 0.01)]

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
    "⚡ Quick Payment Entry"
])

# ==========================================================
# TAB 1: Supplier Outstanding Summary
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
        if not party or party == "None": continue
        row = {
            "SUPPLIER": party, "Invoices": len(grp),
            "Material Payable": grp["Material Payable"].sum(),
            "GST": grp["GST_Used"].sum(),
            "Material Paid": grp["Saw Dust Payment"].sum(),
            "Material Balance": grp["Material Balance"].sum(),
            "Freight Payable": grp["Transport Payable"].sum(),
            "Freight Paid": grp["Transport Payment"].sum(),
            "Freight Balance": grp["Transport Balance"].sum(),
            "Total Outstanding": grp["Total Outstanding"].sum()
        }
        if selected_farm == "All Farms":
            row = {"FARM": farm_k, **row}
        supp_rows.append(row)

    if supp_rows:
        supp_df = pd.DataFrame(supp_rows).sort_values("Total Outstanding", ascending=False)
        total_row = {
            "SUPPLIER": "TOTAL", "Invoices": len(fdf),
            "Material Payable": tot_mat_payable, "GST": fdf["GST_Used"].sum(),
            "Material Paid": tot_mat_paid, "Material Balance": tot_mat_bal,
            "Freight Payable": tot_frt_payable, "Freight Paid": tot_frt_paid,
            "Freight Balance": tot_frt_bal, "Total Outstanding": fdf["Total Outstanding"].sum()
        }
        if selected_farm == "All Farms":
            total_row = {"FARM": "", **total_row}
        supp_df = pd.concat([supp_df, pd.DataFrame([total_row])], ignore_index=True)

        def hl_total(row):
            fv = f"{row.iloc[0]} {row.iloc[1] if len(row) > 1 else ''}".upper()
            if "TOTAL" in fv:
                return ["font-weight: 800; background-color: #c8e6c9; color: #064e3b; "
                        "border-top: 3px solid #065f46; border-bottom: 3px solid #065f46;"] * len(row)
            return [""] * len(row)

        fmt_s = {
            "Invoices": "{:,.0f}",
            "Material Payable": "₹{:,.2f}", "GST": "₹{:,.2f}",
            "Material Paid": "₹{:,.2f}", "Material Balance": "₹{:,.2f}",
            "Freight Payable": "₹{:,.2f}", "Freight Paid": "₹{:,.2f}",
            "Freight Balance": "₹{:,.2f}", "Total Outstanding": "₹{:,.2f}"
        }
        if selected_farm == "All Farms": fmt_s["FARM"] = "{}"
        st.dataframe(supp_df.style.format(fmt_s, na_rep="").apply(hl_total, axis=1),
                     use_container_width=True, hide_index=True, height=420)
        st.download_button("⬇️ Download Supplier Outstanding Excel",
                           data=to_excel_bytes(supp_df, "Supplier Outstanding"),
                           file_name=f"supplier_outstanding_{selected_month}_{selected_year}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           use_container_width=True)

# ==========================================================
# TAB 2: Invoice-wise Payment Table
# ==========================================================
with tab2:
    st.markdown("#### 🧾 Invoice-wise Payment & Balance Table")
    inv_cols = ["Purchase ID", "Date", "Invoice no", "Party name", "Farm Name",
                "Amount", "GST_Used", "Material Payable", "Saw Dust Payment", "Material Balance",
                "Transportation Amount", "Transport Payable", "Transport Payment", "Transport Balance",
                "Total Outstanding", "Payment Remarks"]
    inv_df = fdf[[c for c in inv_cols if c in fdf.columns]].copy().rename(columns={
        "GST_Used": "GST Used", "Saw Dust Payment": "Material Paid", "Transport Payment": "Freight Paid"
    })
    fmt_inv = {
        "Amount": "₹{:,.2f}", "GST Used": "₹{:,.2f}", "Material Payable": "₹{:,.2f}",
        "Material Paid": "₹{:,.2f}", "Material Balance": "₹{:,.2f}",
        "Transportation Amount": "₹{:,.2f}", "Transport Payable": "₹{:,.2f}",
        "Freight Paid": "₹{:,.2f}", "Transport Balance": "₹{:,.2f}", "Total Outstanding": "₹{:,.2f}"
    }
    st.dataframe(inv_df.style.format(fmt_inv, na_rep=""), use_container_width=True, hide_index=True, height=460)
    st.download_button("⬇️ Download Invoice Payment Excel",
                       data=to_excel_bytes(inv_df, "Invoice Payments"),
                       file_name=f"invoice_payments_{selected_month}_{selected_year}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       use_container_width=True)

# ==========================================================
# TAB 3: Friendly Quick Payment Entry
# ==========================================================
with tab3:
    st.markdown("#### ⚡ Quick Payment Entry")
    st.caption("Filter → pick an invoice → tap a quick-fill button or type the amount → Save. Payment date & mode are saved in the Payment Remarks field.")

    # Local search + filter
    qf1, qf2, qf3, qf4 = st.columns([2, 1.5, 1.5, 1.5])
    with qf1:
        quick_search = st.text_input("🔍 Search party / invoice / PUR ID", key="pe_search")
    with qf2:
        pe_farm_opts = ["All Farms"] + sorted([v for v in df["Farm Name"].dropna().unique().tolist() if v not in ("", "None")])
        pe_farm = st.selectbox("🏞️ Farm", pe_farm_opts, key="pe_farm")
    with qf3:
        pe_month = st.selectbox("🗓️ Month", ["All"] + month_names, key="pe_month")
    with qf4:
        only_out = st.checkbox("Show only outstanding", value=True, key="pe_only_out")

    qmask = pd.Series(True, index=df.index)
    if pe_farm != "All Farms": qmask &= df["Farm Name"] == pe_farm
    if pe_month != "All": qmask &= df["Month"].str.lower() == pe_month.lower()
    if quick_search.strip():
        qs = quick_search.strip().lower()
        qmask &= (df["Party name"].str.lower().str.contains(qs, na=False)
                  | df["Invoice no"].str.lower().str.contains(qs, na=False)
                  | df["Purchase ID"].str.lower().str.contains(qs, na=False))
    if only_out:
        qmask &= df["Total Outstanding"] > 0.01

    qdf = df.loc[qmask].copy()

    if qdf.empty:
        st.success("🎉 No outstanding invoices match your filters.")
    else:
        st.markdown(f"**{len(qdf)} candidate invoice(s)** match your filters.")

        # Mini preview table (top 8 by outstanding)
        preview = qdf.sort_values("Total Outstanding", ascending=False).head(8)[
            ["Purchase ID", "Date", "Invoice no", "Party name", "Farm Name",
             "Material Balance", "Transport Balance", "Total Outstanding"]
        ].copy()
        preview["Date"] = pd.to_datetime(preview["Date"], errors="coerce").dt.strftime("%d-%b-%Y")
        st.dataframe(preview.style.format({
            "Material Balance": "₹{:,.2f}", "Transport Balance": "₹{:,.2f}", "Total Outstanding": "₹{:,.2f}"
        }, na_rep=""), use_container_width=True, hide_index=True)

        # Short invoice selector
        qdf_sorted = qdf.sort_values("Total Outstanding", ascending=False)
        sel_options = [f"{r['Purchase ID']} — {r.get('Party name','')} — ₹{r['Total Outstanding']:,.0f}"
                       for _, r in qdf_sorted.iterrows()]
        sel_label = st.selectbox("Select Invoice to Pay", sel_options, key="pe_sel")

        sel_id = sel_label.split(" — ")[0].strip() if sel_label else ""
        row = next((p for p in purchases if str(p.get("Purchase ID", "")).strip() == sel_id), None)

        if row:
            # Reset add amounts when invoice changes
            if st.session_state.get("pe_current_inv") != sel_id:
                st.session_state["pe_current_inv"] = sel_id
                st.session_state["add_mat_pay"] = 0.0
                st.session_state["add_frt_pay"] = 0.0

            # Current numbers
            cur_amt = safe_float(row.get("Amount"), 0.0)
            cur_cgst = safe_float(row.get("CGST"), 0.0)
            cur_sgst = safe_float(row.get("SGST"), 0.0)
            cur_igst = safe_float(row.get("IGST"), 0.0)
            cur_gst_manual = safe_float(row.get("GST"), 0.0)
            cur_mat_paid = safe_float(row.get("Saw Dust Payment"), 0.0)
            cur_frt_paid = safe_float(row.get("Transport Payment"), 0.0)
            cur_remarks = str(row.get("Payment Remarks", "") or "").strip()

            gst_used = cur_gst_manual if cur_gst_manual > 0 else (cur_cgst + cur_sgst + cur_igst)
            cur_mat_payable = cur_amt + gst_used
            cur_mat_bal = cur_mat_payable - cur_mat_paid
            cur_frt_payable = get_effective_freight(row)
            cur_frt_bal = cur_frt_payable - cur_frt_paid

            # ---- Invoice Card ----
            st.markdown("---")
            st.markdown(
                f"### 🧾 {row.get('Invoice no','')} — {row.get('Party name','')}"
                f"\n📅 {row.get('Date','')} | 🏞️ {row.get('Farm Name','')} | 🆔 {row.get('Purchase ID','')}"
            )

            st.markdown("##### 💰 Material")
            mc1, mc2, mc3, mc4, mc5 = st.columns(5)
            with mc1: st.metric("Purchase Amt", f"₹{cur_amt:,.0f}")
            with mc2: st.metric("GST", f"₹{gst_used:,.0f}")
            with mc3: st.metric("Payable", f"₹{cur_mat_payable:,.0f}")
            with mc4: st.metric("Already Paid", f"₹{cur_mat_paid:,.0f}")
            with mc5: st.metric("Balance", f"₹{cur_mat_bal:,.0f}")

            st.markdown("##### 🚚 Freight")
            fc1, fc2, fc3, fc4 = st.columns(4)
            with fc1: st.metric("Freight Payable", f"₹{cur_frt_payable:,.0f}")
            with fc2: st.metric("Freight Paid", f"₹{cur_frt_paid:,.0f}")
            with fc3: st.metric("Freight Balance", f"₹{cur_frt_bal:,.0f}")
            with fc4: st.metric("Total Outstanding", f"₹{cur_mat_bal + cur_frt_bal:,.0f}")

            # ---- Quick-Fill Buttons ----
            st.markdown("##### ⚡ Quick Fill Amount")
            qb1, qb2, qb3, qb4 = st.columns(4)
            with qb1:
                if st.button(f"▶ Pay Full Material (₹{cur_mat_bal:,.0f})",
                             disabled=cur_mat_bal <= 0.01, use_container_width=True):
                    st.session_state["add_mat_pay"] = float(max(0.0, cur_mat_bal))
                    st.rerun()
            with qb2:
                if st.button(f"▶ Pay Full Freight (₹{cur_frt_bal:,.0f})",
                             disabled=cur_frt_bal <= 0.01, use_container_width=True):
                    st.session_state["add_frt_pay"] = float(max(0.0, cur_frt_bal))
                    st.rerun()
            with qb3:
                if st.button(f"▶ Pay All (₹{cur_mat_bal + cur_frt_bal:,.0f})",
                             disabled=(cur_mat_bal + cur_frt_bal) <= 0.01, use_container_width=True):
                    st.session_state["add_mat_pay"] = float(max(0.0, cur_mat_bal))
                    st.session_state["add_frt_pay"] = float(max(0.0, cur_frt_bal))
                    st.rerun()
            with qb4:
                if st.button("✕ Clear Inputs", use_container_width=True):
                    st.session_state["add_mat_pay"] = 0.0
                    st.session_state["add_frt_pay"] = 0.0
                    st.rerun()

            # ---- Payment Details ----
            st.markdown("##### 💵 Payment Details")
            p1, p2, p3, p4 = st.columns([1, 1, 1.5, 1.5])
            with p1:
                pay_date = st.date_input("Payment Date", value=date.today(), key="pe_date")
            with p2:
                pay_mode = st.selectbox("Payment Mode",
                                        ["UPI", "NEFT", "RTGS", "Cheque", "Cash", "Adjustment"],
                                        key="pe_mode")
            with p3:
                add_mat_pay = st.number_input("Add Material Payment (₹)",
                                              min_value=0.0, step=100.0, format="%.2f",
                                              key="add_mat_pay")
            with p4:
                add_frt_pay = st.number_input("Add Freight Payment (₹)",
                                              min_value=0.0, step=100.0, format="%.2f",
                                              key="add_frt_pay")

            remarks = st.text_input("Remarks (optional)", value="",
                                    placeholder="e.g. UTR / Cheque No / Partial note", key="pe_remarks")
            overwrite = st.checkbox("Overwrite total paid (not add) — use only to correct mistakes",
                                    value=False, key="pe_overwrite")

            # New totals
            if overwrite:
                new_mat_paid = add_mat_pay
                new_frt_paid = add_frt_pay
            else:
                new_mat_paid = cur_mat_paid + add_mat_pay
                new_frt_paid = cur_frt_paid + add_frt_pay

            new_mat_bal = cur_mat_payable - new_mat_paid
            new_frt_bal = cur_frt_payable - new_frt_paid

            # Live preview
            st.markdown("---")
            pv1, pv2, pv3 = st.columns(3)
            with pv1:
                st.markdown(f"**After save → Material**  \nPaid: ₹{new_mat_paid:,.2f}  \nBalance: ₹{new_mat_bal:,.2f}")
            with pv2:
                st.markdown(f"**After save → Freight**  \nPaid: ₹{new_frt_paid:,.2f}  \nBalance: ₹{new_frt_bal:,.2f}")
            with pv3:
                st.markdown(f"**After save → Total Outstanding**  \n₹{new_mat_bal + new_frt_bal:,.2f}")

            save = st.button("💾 Save Payment", type="primary", use_container_width=True)

            if save:
                if add_mat_pay <= 0 and add_frt_pay <= 0 and not overwrite:
                    st.error("Please enter a payment amount or use a quick-fill button.")
                else:
                    remarks_line = f"{pay_date.strftime('%d-%b-%Y')} [{pay_mode}]"
                    if remarks.strip():
                        remarks_line += f" — {remarks.strip()}"
                    new_remarks = remarks_line
                    if cur_remarks and cur_remarks.lower() not in ("approved",):
                        new_remarks = f"{remarks_line} | Previous: {cur_remarks}"
                    new_remarks = new_remarks[:500]

                    patch = {
                        "Saw Dust Payment": round(new_mat_paid, 2),
                        "Transport Payment": round(new_frt_paid, 2),
                        "Payment Remarks": new_remarks
                    }
                    try:
                        sheets_db.update_row("purchases", sel_id, patch, user_id=user["User ID"])
                        st.cache_data.clear()
                        st.session_state["add_mat_pay"] = 0.0
                        st.session_state["add_frt_pay"] = 0.0
                        st.success(f"✅ Payment saved for {sel_id}. "
                                   f"Material Balance: ₹{new_mat_bal:,.2f}, "
                                   f"Freight Balance: ₹{new_frt_bal:,.2f}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error saving payment: {e}")
