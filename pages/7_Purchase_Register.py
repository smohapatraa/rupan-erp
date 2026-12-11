import streamlit as st
import pandas as pd
from datetime import date
from core import sheets_db
from core import auth

auth.require_login()
user = auth.current_user()

st.title("📊 Purchase Register")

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
with c1: search_inv = st.text_input("Search Invoice No", "")
with c2: search_party = st.text_input("Search Party Name", "")
with c3: search_month = st.selectbox("Month", ["All", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"])

# Apply filters
filtered_df = df.copy()
if search_inv: filtered_df = filtered_df[filtered_df["Invoice no"].str.contains(search_inv, case=False, na=False)]
if search_party: filtered_df = filtered_df[filtered_df["Party name"].str.contains(search_party, case=False, na=False)]
if search_month != "All": filtered_df = filtered_df[filtered_df["Month"] == search_month]

# 3. Display Table
st.write(f"Showing {len(filtered_df)} records")
display_cols = ["Purchase ID", "Date", "Invoice no", "Party name", "Item", "Qty", "Total amount"]
st.dataframe(filtered_df[display_cols], use_container_width=True, hide_index=True)

st.divider()

# 4. View & Edit Invoice
st.subheader("Manage Invoice")
selected_inv = st.selectbox("Select Purchase ID", [""] + filtered_df["Purchase ID"].tolist())

if selected_inv:
    row = next((p for p in purchases if p["Purchase ID"] == selected_inv), None)
    existing_items = [i for i in purchase_items if str(i.get("Purchase ID")) == str(selected_inv)]
    
    tab_view, tab_edit = st.tabs(["📄 View Details", "✏️ Edit Invoice"])

    # ==========================================
    # TAB 1: VIEW DETAILS
    # ==========================================
    with tab_view:
        col1, col2 = st.columns([2, 1])
        with col1:
            st.write(f"**Invoice No:** {row.get('Invoice no')}")
            st.write(f"**Date:** {row.get('Date')}")
            st.write(f"**Party:** {row.get('Party name')}")
            st.write(f"**Farm:** {row.get('Farm Name')}")
            st.write(f"**Employee:** {row.get('Employee Name')}")
            st.write(f"**Total Amount:** ₹ {float(row.get('Total amount', 0) or 0):,.2f}")
            if row.get("Invoice Link"):
                st.markdown(f"[📄 View Invoice Document]({row['Invoice Link']})")
            
            st.write("**Line Items:**")
            if existing_items:
                df_items = pd.DataFrame(existing_items)
                possible_cols = ["Item", "Qty", "Unit", "price", "Moisture %", "Actual Qty", "Total amount"]
                display_cols = [c for c in possible_cols if c in df_items.columns]
                st.dataframe(df_items[display_cols], hide_index=True, use_container_width=True)
            else:
                st.warning("No line items found.")
                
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
                st.success("Invoice deleted!")
                st.cache_data.clear()
                st.rerun()

    # ==========================================
    # TAB 2: EDIT INVOICE (Header + Items)
    # ==========================================
    with tab_edit:
        with st.form("edit_entire_invoice"):
            st.markdown("### 1. Header Details")
            hc1, hc2, hc3, hc4 = st.columns(4)
            
            try: existing_date = pd.to_datetime(row.get("Date")).date()
            except: existing_date = date.today()

            with hc1: edit_date = st.date_input("Date", value=existing_date)
            with hc2: edit_inv_no = st.text_input("Invoice No", value=row.get("Invoice no", ""))
            with hc3: 
                party_list = list(parties.keys())
                default_party = party_list.index(row.get("Party name")) if row.get("Party name") in party_list else 0
                edit_party = st.selectbox("Party Name", party_list, index=default_party)
            with hc4:
                farm_list = ["None"] + list(farms.keys())
                default_farm = farm_list.index(row.get("Farm Name")) if row.get("Farm Name") in farm_list else 0
                edit_farm = st.selectbox("Farm Name", farm_list, index=default_farm)

            hc5, hc6, hc7, hc8 = st.columns(4)
            with hc5:
                emp_list = list(employees.keys())
                default_emp = emp_list.index(row.get("Employee Name")) if row.get("Employee Name") in emp_list else 0
                edit_emp = st.selectbox("Employee Name", emp_list, index=default_emp)
            with hc6: edit_vehicle = st.text_input("Vehicle No", value=row.get("Vehicle No", ""))
            with hc7:
                trans_list = ["None"] + list(transporters.keys())
                default_trans = trans_list.index(row.get("Transporter Name")) if row.get("Transporter Name") in trans_list else 0
                edit_trans = st.selectbox("Transporter Name", trans_list, index=default_trans)
            with hc8: edit_other_chg = st.number_input("Other Charges (₹)", value=float(row.get("Other Charges", 0) or 0), step=1.0)

            st.markdown("### 2. Line Items")
            st.write("Edit the table below. You can add/remove rows or change Qty/Price.")
            
            # Prepare items for editor
            if existing_items:
                edit_items_df = pd.DataFrame(existing_items)
                # Rename columns for display
                edit_items_df = edit_items_df.rename(columns={
                    "Item": "Item", "Qty": "Qty", "Moisture %": "Moisture %",
                    "price": "Price (₹)", "Amount": "Amount (₹)", "CGST": "CGST (₹)", 
                    "SGST": "SGST (₹)", "IGST": "IGST (₹)", "Total amount": "Line Total (₹)"
                })
                # Add Calc Basis (default to By Price for existing)
                edit_items_df["Calc Basis"] = "By Price"
            else:
                edit_items_df = pd.DataFrame([{
                    "Calc Basis": "By Price", "Item": list(items_master.keys())[0], "Qty": 1.0, 
                    "Moisture %": 0.0, "Price (₹)": 0.0, "Amount (₹)": 0.0, 
                    "CGST (₹)": 0.0, "SGST (₹)": 0.0, "IGST (₹)": 0.0, "Line Total (₹)": 0.0
                }])

            edited_items = st.data_editor(
                edit_items_df,
                num_rows="dynamic",
                use_container_width=True,
                column_config={
                    "Calc Basis": st.column_config.SelectboxColumn("Calc Basis", options=["By Price", "By Amount"], required=True),
                    "Item": st.column_config.SelectboxColumn("Item", options=list(items_master.keys()), required=True),
                    "Qty": st.column_config.NumberColumn("Qty", min_value=0.1, step=1.0, format="%.2f", required=True),
                    "Moisture %": st.column_config.NumberColumn("Moisture %", min_value=0.0, max_value=100.0, step=0.1, format="%.2f"),
                    "Price (₹)": st.column_config.NumberColumn("Price (₹)", min_value=0.0, step=0.01, format="%.2f"),
                    "Amount (₹)": st.column_config.NumberColumn("Amount (₹)", min_value=0.0, step=1.0, format="%.2f"),
                    "CGST (₹)": st.column_config.NumberColumn("CGST (₹)", min_value=0.0, step=0.1, format="%.2f"),
                    "SGST (₹)": st.column_config.NumberColumn("SGST (₹)", min_value=0.0, step=0.1, format="%.2f"),
                    "IGST (₹)": st.column_config.NumberColumn("IGST (₹)", min_value=0.0, step=0.1, format="%.2f"),
                    "Line Total (₹)": st.column_config.NumberColumn("Line Total (₹)", disabled=True, format="%.2f"),
                }
            )

            st.write("")
            save_changes = st.form_submit_button("💾 Recalculate & Save Entire Invoice", use_container_width=True, type="primary")

            if save_changes:
                if edited_items.empty:
                    st.error("Invoice must have at least one item.")
                else:
                    with st.spinner("Recalculating and Saving..."):
                        # 1. Recalculate Line Items
                        total_base_amt = 0.0; total_cgst_amt = 0.0; total_sgst_amt = 0.0; total_igst_amt = 0.0
                        total_qty = 0.0; total_moisture_qty = 0.0; total_actual_qty = 0.0; weighted_moisture = 0.0
                        new_items_to_save = []
                        
                        for _, r in edited_items.iterrows():
                            item_name = r["Item"]; qty = float(r["Qty"])
                            moist = float(r["Moisture %"]) if pd.notna(r["Moisture %"]) else 0.0
                            
                            cgst_pct = float(r["CGST (₹)"]) if pd.notna(r["CGST (₹)"]) else 0.0
                            sgst_pct = float(r["SGST (₹)"]) if pd.notna(r["SGST (₹)"]) else 0.0
                            igst_pct = float(r["IGST (₹)"]) if pd.notna(r["IGST (₹)"]) else 0.0
                            
                            # Determine price/amount based on basis
                            calc_basis = r.get("Calc Basis", "By Price")
                            price_val = float(r["Price (₹)"]) if pd.notna(r["Price (₹)"]) else 0.0
                            amount_val = float(r["Amount (₹)"]) if pd.notna(r["Amount (₹)"]) else 0.0

                            if calc_basis == "By Amount":
                                amount = amount_val
                                price = (amount / qty) if qty > 0 else 0.0
                            else:
                                price = price_val
                                amount = qty * price

                            moisture_qty = qty * (moist / 100.0)
                            actual_qty = qty - moisture_qty
                            
                            # Note: Assuming CGST/SGST here are entered as actual amounts in this edit view for simplicity,
                            # OR we treat them as percentages. Let's treat them as amounts in this edit view to match the column header.
                            # Actually, in entry page they were percentages. Let's recalculate as percentages to be safe.
                            
                            # Recalculate Tax Amounts based on Amount
                            cgst_amt = amount * (cgst_pct / 100.0) if cgst_pct < 100 else cgst_pct
                            sgst_amt = amount * (sgst_pct / 100.0) if sgst_pct < 100 else sgst_pct
                            igst_amt = amount * (igst_pct / 100.0) if igst_pct < 100 else igst_pct
                            
                            line_total = amount + cgst_amt + sgst_amt + igst_amt
                            
                            total_base_amt += amount; total_cgst_amt += cgst_amt; total_sgst_amt += sgst_amt; total_igst_amt += igst_amt
                            total_qty += qty; total_moisture_qty += moisture_qty; total_actual_qty += actual_qty; weighted_moisture += (moist * qty)
                            
                            new_items_to_save.append({
                                "Item ID": items_master[item_name]["Item ID"], "Item": item_name, "Qty": qty,
                                "Unit": items_master[item_name].get("Unit", "Kg"), "price": round(price, 4),
                                "Amount": amount, "Moisture %": moist, "Moisture Qty": moisture_qty, "Actual Qty": actual_qty,
                                "CGST": cgst_amt, "SGST": sgst_amt, "IGST": igst_amt, "Total amount": line_total
                            })

                        # 2. Calculate Header Totals
                        transport_amt = float(row.get("Transportation Amount", 0) or 0)
                        gross_total = total_base_amt + total_cgst_amt + total_sgst_amt + total_igst_amt + transport_amt + edit_other_chg
                        rounded_total = round(gross_total)
                        round_off = rounded_total - gross_total
                        
                        avg_moisture = (weighted_moisture / total_qty) if total_qty > 0 else 0.0
                        avg_price = (total_base_amt / total_qty) if total_qty > 0 else 0.0

                        # 3. Update Header
                        header_patch = {
                            "Date": edit_date.strftime("%Y-%m-%d"), "Month": edit_date.strftime("%B"), "Year": edit_date.strftime("%Y"),
                            "Invoice no": edit_inv_no, "Party ID": parties[edit_party]["Party ID"] if edit_party in parties else "", "Party name": edit_party,
                            "Farm ID": farms[edit_farm]["Farm ID"] if edit_farm != "None" and edit_farm in farms else "", "Farm Name": edit_farm if edit_farm != "None" else "",
                            "Employee ID": employees[edit_emp]["Employee ID"] if edit_emp in employees else "", "Employee Name": edit_emp,
                            "Vehicle No": edit_vehicle, "Transporter ID": transporters[edit_trans]["Transporter ID"] if edit_trans != "None" and edit_trans in transporters else "", "Transporter Name": edit_trans if edit_trans != "None" else "",
                            "Item": new_items_to_save[0]["Item"] if len(new_items_to_save) == 1 else "Multiple Items",
                            "Item ID": new_items_to_save[0]["Item ID"] if len(new_items_to_save) == 1 else "",
                            "Qty": total_qty, "Amount": total_base_amt, "CGST": total_cgst_amt, "SGST": total_sgst_amt, "IGST": total_igst_amt,
                            "ROUND OFF": round_off, "Total amount": rounded_total, "Moisture %": avg_moisture, "price": avg_price,
                            "Moisture Qty": total_moisture_qty, "Actual Qty": total_actual_qty, "Other Charges": edit_other_chg
                        }
                        sheets_db.update_row("purchases", selected_inv, header_patch, user_id=user["User ID"])

                        # 4. Delete Old Items & Insert New Items
                        for old_i in existing_items:
                            if "Line ID" in old_i:
                                sheets_db.delete_row("purchase_items", old_i["Line ID"], user_id=user["User ID"], hard=True)
                                
                        for new_i in new_items_to_save:
                            new_i["Purchase ID"] = selected_inv
                            sheets_db.insert_row("purchase_items", new_i, user_id=user["User ID"])

                        st.cache_data.clear()
                        st.success("✅ Entire Invoice Updated Successfully!")
                        st.rerun()
