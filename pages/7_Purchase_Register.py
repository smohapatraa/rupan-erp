import streamlit as st
import pandas as pd
from datetime import date
from core import sheets_db
from core import auth

auth.require_login()
user = auth.current_user()

st.title("📋 Purchase Register")

# 1. Load Data
with st.spinner("Loading purchases..."):
    purchases = sheets_db.list_all("purchases")
    purchase_items = sheets_db.list_all("purchase_items")
    parties = {p["Party Name"]: p for p in sheets_db.list_all("party_master", only_active=True)}
    farms = {f["Farm Name"]: f for f in sheets_db.list_all("farm_master", only_active=True)}
    employees = {e["Name"]: e for e in sheets_db.list_all("employee_master", only_active=True)}
    transporters = {t["Name"]: t for t in sheets_db.list_all("transporter_master", only_active=True)}
    items_master = {i["Item Name"]: i for i in sheets_db.list_all("item_master", only_active=True)}

if not purchases:
    st.info("No purchases recorded yet.")
    st.stop()

df = pd.DataFrame(purchases)

# 2. Filters
st.subheader("Filters")
c1, c2, c3 = st.columns(3)
with c1:
    search_inv = st.text_input("Search Invoice No", "")
with c2:
    search_party = st.text_input("Search Party Name", "")
with c3:
    search_month = st.selectbox(
        "Month",
        ["All", "January", "February", "March", "April", "May", "June",
         "July", "August", "September", "October", "November", "December"]
    )

filtered_df = df.copy()
if search_inv:
    filtered_df = filtered_df[filtered_df["Invoice no"].astype(str).str.contains(search_inv, case=False, na=False)]
if search_party:
    filtered_df = filtered_df[filtered_df["Party name"].astype(str).str.contains(search_party, case=False, na=False)]
if search_month != "All":
    filtered_df = filtered_df[filtered_df["Month"] == search_month]

# 3. Display Table
st.write(f"Showing {len(filtered_df)} records")
display_cols = ["Purchase ID", "Date", "Invoice no", "Party name", "Farm Name", "Item", "Qty", "Transportation Amount", "Total amount"]
valid_cols = [c for c in display_cols if c in filtered_df.columns]
st.dataframe(filtered_df[valid_cols], use_container_width=True, hide_index=True)

st.divider()

# 4. View & Edit Invoice
st.subheader("View / Edit Invoice")
selected_inv = st.selectbox("Select Purchase ID", [""] + filtered_df["Purchase ID"].tolist())

if selected_inv:
    row = next((p for p in purchases if p["Purchase ID"] == selected_inv), None)
    existing_items = [i for i in purchase_items if str(i.get("Purchase ID")) == str(selected_inv)]

    tab_view, tab_edit = st.tabs(["📄 View Details", "✏️ Edit Invoice (With Transport & KMS)"])

    # ==========================================
    # TAB 1: VIEW DETAILS
    # ==========================================
    with tab_view:
        col1, col2 = st.columns([2, 1])
        with col1:
            st.write(f"**Invoice No:** {row.get('Invoice no')}")
            st.write(f"**Date:** {row.get('Date')} | **Month:** {row.get('Month')} {row.get('Year')}")
            st.write(f"**Party:** {row.get('Party name')} | **Farm:** {row.get('Farm Name')}")
            st.write(f"**Employee:** {row.get('Employee Name')}")
            st.write(f"**Transport Type:** {row.get('Transport Type')} | **Vehicle No:** {row.get('Vehicle No')}")
            st.write(f"**Transporter:** {row.get('Transporter Name')}")
            st.write(f"**Starting Km:** {row.get('Starting Km')} | **End Km:** {row.get('End Km')} | **Km Covered:** {row.get('Km covered')}")
            st.write(f"**Places Visited:** {row.get('Places Visited')}")
            st.write(f"**Transportation Amount:** ₹ {float(row.get('Transportation Amount', 0) or 0):,.2f}")
            st.write(f"**Other Charges:** ₹ {float(row.get('Other Charges', 0) or 0):,.2f}")
            st.write(f"**Total Amount:** ₹ {float(row.get('Total amount', 0) or 0):,.2f}")
            if row.get("Invoice Link"):
                st.markdown(f"[📄 View Invoice Document]({row['Invoice Link']})")
            else:
                st.write("No invoice attached.")

            st.write("**Line Items:**")
            if existing_items:
                df_items = pd.DataFrame(existing_items)
                possible_cols = ["Item", "Qty", "Unit", "price", "Moisture %", "Moisture Qty", "Actual Qty", "Amount", "CGST", "SGST", "IGST", "Total amount"]
                display_cols = [c for c in possible_cols if c in df_items.columns]
                st.dataframe(df_items[display_cols], hide_index=True, use_container_width=True)
            else:
                st.warning("No line items found for this Purchase ID.")

        with col2:
            st.warning("⚠️ Danger Zone")
            st.write("Deleting a purchase will also delete its line items.")
            confirm = st.checkbox("Yes, I want to delete this invoice.")
            if st.button("🗑️ Delete Invoice", type="primary", disabled=not confirm, use_container_width=True):
                with st.spinner("Deleting..."):
                    sheets_db.delete_row("purchases", selected_inv, user_id=user["User ID"], hard=True)
                    for i in existing_items:
                        if "Line ID" in i:
                            sheets_db.delete_row("purchase_items", i["Line ID"], user_id=user["User ID"], hard=True)
                st.cache_data.clear()
                st.success("Invoice deleted successfully!")
                st.rerun()

    # ==========================================
    # TAB 2: EDIT INVOICE
    # ==========================================
    with tab_edit:
        st.info("✏️ You can edit all invoice details below, including **Transportation Amount**, **Transport Type**, **Km**, **Other Charges**, and **Line Items**.")

        with st.form("edit_entire_invoice"):
            st.markdown("### 1. Header Details")

            # Row 1: Date, Invoice No, Party, Farm
            hc1, hc2, hc3, hc4 = st.columns(4)
            try:
                existing_date = pd.to_datetime(row.get("Date")).date()
            except Exception:
                existing_date = date.today()

            with hc1:
                edit_date = st.date_input("Date", value=existing_date)
            with hc2:
                edit_inv_no = st.text_input("Invoice No", value=str(row.get("Invoice no", "") or ""))
            with hc3:
                party_list = list(parties.keys())
                cur_party = str(row.get("Party name", "") or "").strip()
                default_party = party_list.index(cur_party) if cur_party in party_list else 0
                edit_party = st.selectbox("Party Name", party_list, index=default_party) if party_list else st.text_input("Party Name", value=cur_party)
            with hc4:
                farm_list = ["None"] + list(farms.keys())
                cur_farm = str(row.get("Farm Name", "") or "").strip()
                default_farm = farm_list.index(cur_farm) if cur_farm in farm_list else 0
                edit_farm = st.selectbox("Farm Name", farm_list, index=default_farm)

            # Row 2: Employee, Transport Type, Vehicle No, Transporter
            hc5, hc6, hc7, hc8 = st.columns(4)
            with hc5:
                emp_list = list(employees.keys()) or ["N/A"]
                cur_emp = str(row.get("Employee Name", "") or "").strip()
                default_emp = emp_list.index(cur_emp) if cur_emp in emp_list else 0
                edit_emp = st.selectbox("Employee Name", emp_list, index=default_emp)

            with hc6:
                transport_types = ["By Transporter", "Own Truck (₹8,000)", "Self Pickup (₹1,000)"]
                cur_tt = str(row.get("Transport Type", "") or "").strip()
                # Legacy mapping for old "By Vehicle" rows
                if cur_tt == "By Vehicle":
                    cur_trans_l = str(row.get("Transporter Name", "") or "").strip().lower()
                    cur_tt = "Self Pickup (₹1,000)" if ("own" in cur_trans_l or cur_trans_l in ("", "none")) else "By Transporter"
                default_tt = transport_types.index(cur_tt) if cur_tt in transport_types else 0
                edit_transport_type = st.selectbox("Transport Type", transport_types, index=default_tt)

            with hc7:
                edit_vehicle = st.text_input("Vehicle No", value=str(row.get("Vehicle No", "") or ""))
            with hc8:
                trans_list = ["None"] + list(transporters.keys())
                cur_trans = str(row.get("Transporter Name", "") or "").strip()
                default_trans = trans_list.index(cur_trans) if cur_trans in trans_list else 0
                edit_trans = st.selectbox("Transporter Name", trans_list, index=default_trans)

            # Row 3: Starting Km, End Km, Km Covered, Places Visited
            hc9, hc10, hc11, hc12 = st.columns(4)
            with hc9:
                edit_start_km = st.number_input("Starting Km", value=float(row.get("Starting Km", 0) or 0), min_value=0.0, step=1.0)
            with hc10:
                edit_end_km = st.number_input("End Km", value=float(row.get("End Km", 0) or 0), min_value=0.0, step=1.0)
            with hc11:
                edit_km_covered = st.number_input("Km Covered", value=float(row.get("Km covered", 0) or 0), min_value=0.0, step=1.0)
            with hc12:
                edit_places = st.text_input("Places Visited", value=str(row.get("Places Visited", "") or ""))

            # Row 4: Transportation Amount, Other Charges, Invoice Link
            hc13, hc14, hc15 = st.columns([1, 1, 2])
            with hc13:
                edit_transport_amt = st.number_input(
                    "Transportation Amount (₹)",
                    value=float(row.get("Transportation Amount", 0) or 0),
                    min_value=0.0,
                    step=100.0,
                    help="Leave 0 to use default: Self Pickup = ₹1,000, Own Truck = ₹8,000."
                )
            with hc14:
                edit_other_chg = st.number_input(
                    "Other Charges (₹)",
                    value=float(row.get("Other Charges", 0) or 0),
                    min_value=0.0,
                    step=1.0
                )
            with hc15:
                edit_link = st.text_input("Invoice Link", value=str(row.get("Invoice Link", "") or ""))

            # ------------------------------------------------------------
            # 2. Line Items
            # ------------------------------------------------------------
            st.markdown("### 2. Line Items")
            st.write("Edit the table below. Use **Calc Basis** to enter by Price or by Amount.")

            if existing_items:
                edit_rows = []
                for li in existing_items:
                    amt_val = float(pd.to_numeric(li.get("Amount"), errors="coerce") or 0)
                    cgst_amt = float(pd.to_numeric(li.get("CGST"), errors="coerce") or 0)
                    sgst_amt = float(pd.to_numeric(li.get("SGST"), errors="coerce") or 0)
                    igst_amt = float(pd.to_numeric(li.get("IGST"), errors="coerce") or 0)

                    cgst_pct = (cgst_amt / amt_val * 100.0) if amt_val > 0 else 0.0
                    sgst_pct = (sgst_amt / amt_val * 100.0) if amt_val > 0 else 0.0
                    igst_pct = (igst_amt / amt_val * 100.0) if amt_val > 0 else 0.0

                    edit_rows.append({
                        "Calc Basis": "By Price",
                        "Item": str(li.get("Item", "") or "").strip(),
                        "Qty": float(pd.to_numeric(li.get("Qty"), errors="coerce") or 0),
                        "Unit": str(li.get("Unit", "") or "Kg"),
                        "Moisture %": float(pd.to_numeric(li.get("Moisture %"), errors="coerce") or 0),
                        "Price (₹)": float(pd.to_numeric(li.get("price"), errors="coerce") or 0),
                        "Amount (₹)": amt_val,
                        "CGST %": round(cgst_pct, 2),
                        "SGST %": round(sgst_pct, 2),
                        "IGST %": round(igst_pct, 2),
                    })
                edit_items_df = pd.DataFrame(edit_rows)
            else:
                first_item = list(items_master.keys())[0] if items_master else ""
                edit_items_df = pd.DataFrame([{
                    "Calc Basis": "By Price",
                    "Item": first_item,
                    "Qty": 1.0,
                    "Unit": items_master.get(first_item, {}).get("Unit", "Kg") if first_item else "Kg",
                    "Moisture %": 0.0,
                    "Price (₹)": 0.0,
                    "Amount (₹)": 0.0,
                    "CGST %": 0.0,
                    "SGST %": 0.0,
                    "IGST %": 0.0
                }])

            edited_items = st.data_editor(
                edit_items_df,
                num_rows="dynamic",
                use_container_width=True,
                column_config={
                    "Calc Basis": st.column_config.SelectboxColumn("Calc Basis", options=["By Price", "By Amount"], required=True),
                    "Item": st.column_config.SelectboxColumn("Item", options=list(items_master.keys()), required=True),
                    "Qty": st.column_config.NumberColumn("Qty", min_value=0.1, step=1.0, format="%.2f", required=True),
                    "Unit": st.column_config.TextColumn("Unit", disabled=True),
                    "Moisture %": st.column_config.NumberColumn("Moisture %", min_value=0.0, max_value=100.0, step=0.1, format="%.2f"),
                    "Price (₹)": st.column_config.NumberColumn("Price (₹)", min_value=0.0, step=0.01, format="%.2f"),
                    "Amount (₹)": st.column_config.NumberColumn("Amount (₹)", min_value=0.0, step=1.0, format="%.2f"),
                    "CGST %": st.column_config.NumberColumn("CGST %", min_value=0.0, step=0.1, format="%.2f"),
                    "SGST %": st.column_config.NumberColumn("SGST %", min_value=0.0, step=0.1, format="%.2f"),
                    "IGST %": st.column_config.NumberColumn("IGST %", min_value=0.0, step=0.1, format="%.2f"),
                }
            )

            st.write("")
            save_changes = st.form_submit_button("💾 Recalculate & Save Changes", use_container_width=True, type="primary")

            if save_changes:
                if edited_items.empty:
                    st.error("Invoice must have at least one item.")
                else:
                    with st.spinner("Recalculating and saving..."):
                        # Apply default transport amount if 0
                        final_transport_amt = float(edit_transport_amt)
                        if final_transport_amt == 0.0:
                            if edit_transport_type == "Self Pickup (₹1,000)":
                                final_transport_amt = 1000.0
                            elif edit_transport_type == "Own Truck (₹8,000)":
                                final_transport_amt = 8000.0

                        total_base_amt = 0.0
                        total_cgst_amt = 0.0
                        total_sgst_amt = 0.0
                        total_igst_amt = 0.0
                        total_qty = 0.0
                        total_moisture_qty = 0.0
                        total_actual_qty = 0.0
                        weighted_moisture = 0.0
                        new_items_to_save = []

                        for _, r in edited_items.iterrows():
                            item_name = str(r["Item"]).strip()
                            if not item_name or item_name not in items_master:
                                continue

                            qty = float(pd.to_numeric(r["Qty"], errors="coerce") or 0)
                            if qty <= 0:
                                continue

                            moist = float(pd.to_numeric(r["Moisture %"], errors="coerce") or 0)
                            cgst_pct = float(pd.to_numeric(r["CGST %"], errors="coerce") or 0)
                            sgst_pct = float(pd.to_numeric(r["SGST %"], errors="coerce") or 0)
                            igst_pct = float(pd.to_numeric(r["IGST %"], errors="coerce") or 0)

                            calc_basis = r.get("Calc Basis", "By Price")
                            price_val = float(pd.to_numeric(r["Price (₹)"], errors="coerce") or 0)
                            amount_val = float(pd.to_numeric(r["Amount (₹)"], errors="coerce") or 0)

                            if calc_basis == "By Amount":
                                amount = amount_val
                                price = (amount / qty) if qty > 0 else 0.0
                            else:
                                price = price_val
                                amount = qty * price

                            moisture_qty = qty * (moist / 100.0)
                            actual_qty = qty - moisture_qty

                            cgst_amt = amount * (cgst_pct / 100.0)
                            sgst_amt = amount * (sgst_pct / 100.0)
                            igst_amt = amount * (igst_pct / 100.0)
                            line_total = amount + cgst_amt + sgst_amt + igst_amt

                            total_base_amt += amount
                            total_cgst_amt += cgst_amt
                            total_sgst_amt += sgst_amt
                            total_igst_amt += igst_amt
                            total_qty += qty
                            total_moisture_qty += moisture_qty
                            total_actual_qty += actual_qty
                            weighted_moisture += (moist * qty)

                            unit = items_master[item_name].get("Unit", "Kg")
                            new_items_to_save.append({
                                "Item ID": items_master[item_name]["Item ID"],
                                "Item": item_name,
                                "Qty": qty,
                                "Unit": unit,
                                "price": round(price, 4),
                                "Amount": amount,
                                "Moisture %": moist,
                                "Moisture Qty": moisture_qty,
                                "Actual Qty": actual_qty,
                                "CGST": cgst_amt,
                                "SGST": sgst_amt,
                                "IGST": igst_amt,
                                "Total amount": line_total
                            })

                        if not new_items_to_save:
                            st.error("Please enter at least one valid item with Qty > 0.")
                        else:
                            gross_total = (
                                total_base_amt
                                + total_cgst_amt
                                + total_sgst_amt
                                + total_igst_amt
                                + final_transport_amt
                                + edit_other_chg
                            )
                            rounded_total = round(gross_total)
                            round_off = rounded_total - gross_total

                            avg_moisture = (weighted_moisture / total_qty) if total_qty > 0 else 0.0
                            avg_price = (total_base_amt / total_qty) if total_qty > 0 else 0.0

                            is_single = (len(new_items_to_save) == 1)
                            header_item = new_items_to_save[0]["Item"] if is_single else "Multiple Items"
                            header_item_id = new_items_to_save[0]["Item ID"] if is_single else ""
                            header_unit = new_items_to_save[0]["Unit"] if is_single else "Mixed"

                            header_patch = {
                                "Date": edit_date.strftime("%Y-%m-%d"),
                                "Month": edit_date.strftime("%B"),
                                "Year": edit_date.strftime("%Y"),
                                "Invoice no": edit_inv_no,
                                "Party ID": parties[edit_party]["Party ID"] if edit_party in parties else "",
                                "Party name": edit_party,
                                "Farm ID": farms[edit_farm]["Farm ID"] if edit_farm != "None" and edit_farm in farms else "",
                                "Farm Name": edit_farm if edit_farm != "None" else "",
                                "Employee ID": employees[edit_emp]["Employee ID"] if edit_emp in employees else "",
                                "Employee Name": edit_emp,
                                "Transport Type": edit_transport_type,
                                "Vehicle No": edit_vehicle,
                                "Transporter ID": transporters[edit_trans]["Transporter ID"] if edit_trans != "None" and edit_trans in transporters else "",
                                "Transporter Name": edit_trans if edit_trans != "None" else "",
                                "Starting Km": edit_start_km,
                                "End Km": edit_end_km,
                                "Km covered": edit_km_covered,
                                "Places Visited": edit_places,
                                "Transportation Amount": final_transport_amt,
                                "Other Charges": edit_other_chg,
                                "Invoice Link": edit_link,
                                "Item ID": header_item_id,
                                "Item": header_item,
                                "Unit": header_unit,
                                "Qty": total_qty,
                                "price": avg_price,
                                "Amount": total_base_amt,
                                "CGST": total_cgst_amt,
                                "SGST": total_sgst_amt,
                                "IGST": total_igst_amt,
                                "ROUND OFF": round_off,
                                "Total amount": rounded_total,
                                "Moisture %": avg_moisture,
                                "Moisture Qty": total_moisture_qty,
                                "Actual Qty": total_actual_qty,
                            }

                            sheets_db.update_row("purchases", selected_inv, header_patch, user_id=user["User ID"])

                            for old_i in existing_items:
                                if "Line ID" in old_i:
                                    sheets_db.delete_row("purchase_items", old_i["Line ID"], user_id=user["User ID"], hard=True)

                            for new_i in new_items_to_save:
                                new_i["Purchase ID"] = selected_inv
                                sheets_db.insert_row("purchase_items", new_i, user_id=user["User ID"])

                            st.cache_data.clear()
                            st.success("✅ Invoice updated successfully (including default Transportation Amount)!")
                            st.rerun()
