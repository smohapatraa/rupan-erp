import streamlit as st
import pandas as pd
from core import auth
from core import sheets_db

auth.require_login()
user = auth.current_user()

st.title("🏢 Party Master")

# Load existing parties
with st.spinner("Loading parties..."):
    parties = sheets_db.list_all("party_master")

# Create tabs
tab_view, tab_add = st.tabs(["View Parties", "Add New Party"])

# ==========================================
# TAB 1: VIEW PARTIES
# ==========================================
with tab_view:
    if not parties:
        st.info("No parties found. Please add a new party.")
    else:
        df = pd.DataFrame(parties)
        # Clean up display
        display_cols = ["Party ID", "Party Name", "Contact", "GSTIN", "Active", "Created At"]
        valid_cols = [c for c in display_cols if c in df.columns]
        
        st.dataframe(
            df[valid_cols],
            use_container_width=True,
            hide_index=True
        )

# ==========================================
# TAB 2: ADD NEW PARTY
# ==========================================
with tab_add:
    st.subheader("Add a New Party")
    
    with st.form("add_party_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            new_party_name = st.text_input("Party Name *", placeholder="e.g. ABC Traders")
            new_contact = st.text_input("Contact Number", placeholder="e.g. 9876543210")
        with c2:
            new_address = st.text_area("Address", placeholder="Full address")
            new_gstin = st.text_input("GSTIN", placeholder="e.g. 18AAAAA0000A1Z5")
            
        submitted = st.form_submit_button("💾 Save Party", use_container_width=True, type="primary")
        
        if submitted:
            if not new_party_name.strip():
                st.error("Party Name is required.")
            else:
                # --- THE DUPLICATE CHECK LOGIC ---
                # Create a clean list of existing names (lowercase, stripped)
                existing_names = [
                    str(p.get("Party Name", "")).strip().lower() 
                    for p in parties if p.get("Party Name")
                ]
                
                # Check if the new name exists
                if new_party_name.strip().lower() in existing_names:
                    st.error(f"❌ Party '{new_party_name.strip()}' already exists in the system. Please use a different name or edit the existing record.")
                else:
                    # Proceed to save
                    with st.spinner("Saving party..."):
                        party_data = {
                            "Party Name": new_party_name.strip(),
                            "Contact": new_contact.strip(),
                            "Address": new_address.strip(),
                            "GSTIN": new_gstin.strip().upper(),
                            "Active": "True"
                        }
                        
                        try:
                            sheets_db.insert_row("party_master", party_data, user_id=user["User ID"])
                            st.success(f"✅ Party '{new_party_name.strip()}' added successfully!")
                            st.cache_data.clear()
                            st.rerun() # Refresh to show in the View tab
                        except Exception as e:
                            st.error(f"Error saving party: {e}")
