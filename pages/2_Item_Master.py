import streamlit as st
import pandas as pd
from core import auth
from core import sheets_db

auth.require_login()
user = auth.current_user()

st.title("📦 Item Master")

# Load existing items
with st.spinner("Loading items..."):
    items = sheets_db.list_all("item_master")

CATEGORY_OPTIONS = ["REG", "PIne(Wet)", "PIne(DRY)", "Ply chilka", "Consumable"]

# ==========================================================
# Helper: safe float conversion
# ==========================================================
def safe_float(val, default=0.0):
    try:
        if val is None or str(val).strip() == "":
            return default
        return float(val)
    except Exception:
        return default

# ==========================================================
# Tabs
# ==========================================================
tab_view, tab_edit, tab_add = st.tabs([
    "📋 View Items",
    "✏️ Edit Item & Cost Parameters",
    "➕ Add New Item"
])

# ==========================================================
# TAB 1: VIEW ITEMS
# ==========================================================
with tab_view:
    if not items:
        st.info("No items found. Please add a new item.")
    else:
        df = pd.DataFrame(items)

        # Show readable Process Loss as %
        if "Process Loss %" in df.columns:
            df["Process Loss %"] = pd.to_numeric(df["Process Loss %"], errors="coerce").fillna(0) * 100

        display_cols = [
            "Item ID", "Item Name", "Unit", "Default Price", "Active",
            "Cost Category", "Target (₹/kg)", "Process Loss %",
            "Drying Cost (₹/kg)", "Other Overhead (₹/kg)"
        ]
        valid_cols = [c for c in display_cols if c in df.columns]

        st.dataframe(
            df[valid_cols],
            use_container_width=True,
            hide_index=True
        )
        st.caption("ℹ️ Process Loss % is displayed as percentage (e.g. 3 = 3%).")

# ==========================================================
# TAB 2: EDIT ITEM & COST PARAMETERS
# ==========================================================
with tab_edit:
    if not items:
        st.warning("No items to edit.")
    else:
        item_options = {
            f"{it.get('Item Name','')} ({it.get('Item ID','')})": it
            for it in items
        }
        selected_label = st.selectbox("Select Item to Edit", list(item_options.keys()))
        selected = item_options[selected_label]
        item_id = selected.get("Item ID", "")

        with st.form("edit_item_form"):
            st.markdown("#### Basic Details")
            c1, c2, c3 = st.columns(3)
            with c1:
                edit_name = st.text_input("Item Name", value=str(selected.get("Item Name", "") or ""))
            with c2:
                edit_unit = st.text_input("Unit", value=str(selected.get("Unit", "KG") or "KG"))
            with c3:
                edit_price = st.number_input(
                    "Default Price (₹)",
                    value=safe_float(selected.get("Default Price"), 0.0),
                    min_value=0.0, step=0.1, format="%.2f"
                )

            st.markdown("#### Cost Sheet Parameters")
            p1, p2, p3, p4, p5 = st.columns(5)

            cur_cat = str(selected.get("Cost Category", "REG") or "REG").strip()
            cat_idx = CATEGORY_OPTIONS.index(cur_cat) if cur_cat in CATEGORY_OPTIONS else 0

            with p1:
                edit_cat = st.selectbox("Cost Category", CATEGORY_OPTIONS, index=cat_idx)
            with p2:
                edit_target = st.number_input(
                    "Target (₹/kg)",
                    value=safe_float(selected.get("Target (₹/kg)"), 0.0),
                    min_value=0.0, step=0.5, format="%.2f"
                )
            with p3:
                cur_loss_pct = safe_float(selected.get("Process Loss %"), 0.0) * 100.0
                edit_loss_pct = st.number_input(
                    "Process Loss (%)",
                    value=round(cur_loss_pct, 2),
                    min_value=0.0, max_value=100.0, step=0.1, format="%.2f"
                )
            with p4:
                edit_drying = st.number_input(
                    "Drying Cost (₹/kg)",
                    value=safe_float(selected.get("Drying Cost (₹/kg)"), 0.0),
                    min_value=0.0, step=0.05, format="%.2f"
                )
            with p5:
                edit_overhead = st.number_input(
                    "Other Overhead (₹/kg)",
                    value=safe_float(selected.get("Other Overhead (₹/kg)"), 3.5),
                    min_value=0.0, step=0.1, format="%.2f"
                )

            c4, c5 = st.columns([1, 3])
            with c4:
                cur_active = str(selected.get("Active", "True")).strip().upper() != "FALSE"
                edit_active = st.checkbox("Active", value=cur_active)

            st.write("")
            save_edit = st.form_submit_button("💾 Save Changes", use_container_width=True, type="primary")

            if save_edit:
                if not edit_name.strip():
                    st.error("Item Name cannot be empty.")
                else:
                    patch = {
                        "Item Name": edit_name.strip(),
                        "Unit": edit_unit.strip() or "KG",
                        "Default Price": edit_price,
                        "Cost Category": edit_cat,
                        "Target (₹/kg)": edit_target,
                        "Process Loss %": round(edit_loss_pct / 100.0, 4),
                        "Drying Cost (₹/kg)": edit_drying,
                        "Other Overhead (₹/kg)": edit_overhead,
                        "Active": "True" if edit_active else "False"
                    }
                    try:
                        sheets_db.update_row("item_master", item_id, patch, user_id=user["User ID"])
                        st.success(f"✅ Item '{edit_name.strip()}' updated successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error updating item: {e}")

# ==========================================================
# TAB 3: ADD NEW ITEM
# ==========================================================
with tab_add:
    st.subheader("Add a New Item")

    with st.form("add_item_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            new_name = st.text_input("Item Name *", placeholder="e.g. Dry Pine")
        with c2:
            new_unit = st.text_input("Unit *", value="KG")
        with c3:
            new_price = st.number_input("Default Price (₹)", min_value=0.0, step=0.1, format="%.2f")

        st.markdown("##### Cost Sheet Parameters")
        p1, p2, p3, p4, p5 = st.columns(5)
        with p1:
            new_cat = st.selectbox("Cost Category", CATEGORY_OPTIONS, index=0)
        with p2:
            new_target = st.number_input("Target (₹/kg)", value=11.0, min_value=0.0, step=0.5, format="%.2f")
        with p3:
            new_loss_pct = st.number_input("Process Loss (%)", value=3.0, min_value=0.0, max_value=100.0, step=0.1, format="%.2f")
        with p4:
            new_drying = st.number_input("Drying Cost (₹/kg)", value=0.85, min_value=0.0, step=0.05, format="%.2f")
        with p5:
            new_overhead = st.number_input("Other Overhead (₹/kg)", value=3.5, min_value=0.0, step=0.1, format="%.2f")

        submitted = st.form_submit_button("💾 Save Item", use_container_width=True, type="primary")

        if submitted:
            if not new_name.strip():
                st.error("Item Name is required.")
            else:
                existing_names = [
                    str(i.get("Item Name", "")).strip().lower()
                    for i in items if i.get("Item Name")
                ]
                if new_name.strip().lower() in existing_names:
                    st.error(f"❌ Item '{new_name.strip()}' already exists. Please use a unique name.")
                else:
                    item_data = {
                        "Item Name": new_name.strip(),
                        "Unit": new_unit.strip() or "KG",
                        "Default Price": new_price,
                        "Cost Category": new_cat,
                        "Target (₹/kg)": new_target,
                        "Process Loss %": round(new_loss_pct / 100.0, 4),
                        "Drying Cost (₹/kg)": new_drying,
                        "Other Overhead (₹/kg)": new_overhead,
                        "Active": "True"
                    }
                    try:
                        sheets_db.insert_row("item_master", item_data, user_id=user["User ID"])
                        st.success(f"✅ Item '{new_name.strip()}' added successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error saving item: {e}")
