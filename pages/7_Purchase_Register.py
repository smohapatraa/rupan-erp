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
    # Load master data for the Edit form
    parties = {p["Party Name"]: p for p in sheets_db.list_all("party_master", only_active=True)}
    farms = {f["Farm Name"]: f for f in sheets_db.list_all("farm_master", only_active=True)}
    employees = {e["Name"]: e for e in sheets_db.list_all("employee_master", only_active=True)}
    transporters = {t["Name"]: t for t in sheets_db.list_all("transporter_master", only_active=True)}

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
    search_month = st.selectbox("Month", ["All", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"])

# Apply filters
filtered_df = df.copy()
if search_inv:
    filtered_df = filtered_df[filtered_df["Invoice no"].str.contains(search_inv, case=False, na=False)]
if search_party:
    filtered_df = filtered_df[filtered_df["Party name"].str.contains(search_party, case=False, na=False)]
if search_month != "All":
    filtered_df = filtered_df[filtered_df["Month"] == search_month]

# 3. Display Table
st.write(f"Showing {len(filtered_df)} records")

display_cols = ["Purchase ID", "Date", "Invoice no", "Party name", "Item", "Qty", "Total amount"]
st.dataframe(
    filtered_df[display_cols], 
    use_container_width=True,
    hide_index=True
)

st.divider()

# 4. View Invoice Details & Edit
st.subheader("View Invoice Details")
selected_inv = st.selectbox("Select Purchase ID", [""] + filtered_df["Purchase ID"].tolist())

if selected_inv:
    # Find the header and line items
    row = next((p for p in purchases if p["Purchase ID"] == selected_inv), None)
    items = [i for i in purchase_items if str(i.get("Purchase ID")) == str(selected_inv)]
    
    col1, col2 = st.columns([2, 1])
    
    # --- COLUMN 1: VIEW DETAILS ---
    with col1:
        st.write(f"**Invoice No:** {row.get('Invoice no')}")
        st.write(f"**Date:** {row.get('Date')}")
        st.write(f"**Party:** {row.get('Party name')}")
        st.write(f"**Employee:** {row.get('Employee Name')}")
        st.write(f"**Vehicle:** {row.get('Vehicle No')} | **Transporter:** {row.get('Transporter Name')}")
        st.write(f"**Total Amount:** ₹ {float(row.get('Total amount', 0) or 0):,.2f}")
        
        if row.get("Invoice Link"):
            st.markdown(f"[📄 View Invoice Document]({row['Invoice Link']})")
        else:
            st.write("No invoice attached.")
        
        st.write("**Line Items:**")
        if items:
            df_items = pd.DataFrame(items)
            possible_cols = ["Purchase ID", "Line ID", "Item", "Qty", "Unit", "price", "Moisture %", "Actual Qty", "Total amount"]
            display_cols = [c for c in possible_cols if c in df_items.columns]
            st.dataframe(df_items[display_cols], hide_index=True, use_container_width=True)
        else:
            st.warning("No line items found for this Purchase ID.")
            
    # --- COLUMN 2: EDIT & DELETE ---
    with col2:
        # EDIT SECTION
        with st.expander("✏️ Edit Invoice Details", expanded=False):
            with st.form("edit_purchase_form"):
                st.write("Update Header Info:")
                
                # Parse existing date safely
                try:
                    existing_date = pd.to_datetime(row.get("Date")).date()
                except:
                    existing_date = date.today()

                edit_date = st.date_input("Date", value=existing_date)
                edit_inv_no = st.text_input("Invoice No", value=row.get("Invoice no", ""))
                
                # Party Dropdown
                party_list = list(parties.keys())
                default_party_idx = party_list.index(row.get("Party name")) if row.get("Party name") in party_list else 0
                edit_party = st.selectbox("Party Name", party_list, index=default_party_idx)
                
                # Farm Dropdown
                farm_list = ["None"] + list(farms.keys())
                default_farm_idx = farm_list.index(row.get("Farm Name")) if row.get("Farm Name") in farm_list else 0
                edit_farm = st.selectbox("Farm Name", farm_list, index=default_farm_idx)
                
                # Employee Dropdown
                emp_list = list(employees.keys())
                default_emp_idx = emp_list.index(row.get("Employee Name")) if row.get("Employee Name") in emp_list else 0
                edit_emp = st.selectbox("Employee Name", emp_list, index=default_emp_idx)

                edit_vehicle = st.text_input("Vehicle No", value=row.get("Vehicle No", ""))
                
                # Transporter Dropdown
                trans_list = ["None"] + list(transporters.keys())
                default_trans_idx = trans_list.index(row.get("Transporter Name")) if row.get("Transporter Name") in trans_list else 0
                edit_trans = st.selectbox("Transporter Name", trans_list, index=default_trans_idx)

                edit_other_chg = st.number_input("Other Charges (₹)", value=float(row.get("Other Charges", 0) or 0), step=1.0)
                edit_link = st.text_input("Invoice Link", value=row.get("Invoice Link", ""))
                
                save_edit = st.form_submit_button("💾 Update Invoice", use_container_width=True, type="primary")
                
                if save_edit:
                    with st.spinner("Updating..."):
                        # Recalculate totals if other charges changed
                        old_other = float(row.get("Other Charges", 0) or 0)
                        base_amount = float(row.get("Amount", 0) or 0)
                        cgst = float(row.get("CGST", 0) or 0)
                        sgst = float(row.get("SGST", 0) or 0)
                        igst = float(row.get("IGST", 0) or 0)
                        transport = float(row.get("Transportation Amount", 0) or 0)
                        
                        gross_total = base_amount + cgst + sgst + igst + transport + edit_other_chg
                        rounded_total = round(gross_total)
                        round_off_diff = rounded_total - gross_total

                        patch = {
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
                            "Vehicle No": edit_vehicle,
                            "Transporter ID": transporters[edit_trans]["Transporter ID"] if edit_trans != "None" and edit_trans in transporters else "",
                            "Transporter Name": edit_trans if edit_trans != "None" else "",
                            "Other Charges": edit_other_chg,
                            "Total amount": rounded_total,
                            "ROUND OFF": round_off_diff,
                            "Invoice Link": edit_link
                        }
                        
                        try:
                            sheets_db.update_row("purchases", selected_inv, patch, user_id=user["User ID"])
                            st.cache_data.clear()
                            st.success("Invoice updated successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to update: {e}")

        # DELETE SECTION
        st.warning("⚠️ Danger Zone")
        st.write("Deleting a purchase will also delete its line items.")
        
        confirm = st.checkbox("Yes, I want to delete this invoice.")
        if st.button("🗑️ Delete Invoice", type="primary", disabled=not confirm, use_container_width=True):
            with st.spinner("Deleting..."):
                # 1. Hard delete the header
                sheets_db.delete_row("purchases", selected_inv, user_id=user["User ID"], hard=True)
                
                # 2. Hard delete the line items
                for i in items:
                    if "Line ID" in i:
                        sheets_db.delete_row("purchase_items", i["Line ID"], user_id=user["User ID"], hard=True)
                    
            st.success("Invoice deleted successfully!")
            st.rerun()
