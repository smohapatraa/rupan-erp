import streamlit as st

def apply_theme():
    st.markdown("""
    <style>
        /* 1. HIDE THE GITHUB/SHARE ICONS ON ALL PAGES */
        header { display: none !important; }
        
        /* 2. HIDE THE MAIN MENU AND FOOTER */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}

        /* 3. SIDEBAR STYLING (Mobile Friendly) */
        [data-testid="stSidebar"] {
            background-color: #ffffff;
            border-right: 1px solid #e2e8f0;
            box-shadow: 4px 0 15px rgba(0,0,0,0.03);
            z-index: 999 !important;
        }

        /* 4. KPI CARDS */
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
        
        /* 5. LOGIN BOX */
        .login-container {
            background-color: #ffffff;
            padding: 2.5rem;
            border-radius: 16px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.1);
            border-top: 6px solid #2e7d32;
        }
    </style>
    """, unsafe_allow_html=True)
