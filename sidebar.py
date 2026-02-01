from datetime import date
import streamlit as st

def sidebar():
    today = date.today()
    st.sidebar.header("Filters")

    # --- Date picker (controlled by session_state) ---
    st.sidebar.date_input(
        "Select a date",
        value=st.session_state.get("selected_day", today),  # default if not set
        min_value=date(2025, 1, 1),
        max_value=date(2025, 12, 31),
        key="selected_day"
    )

    # --- Region (disabled but still in state) ---
    st.sidebar.selectbox(
        "Region",
        ["Indian Ocean"],
        index=0,
        key="region",
        disabled=True
    )

    # --- Parameter radio ---
    st.sidebar.radio(
        "Parameter",
        ["temperature", "salinity", "BCG"],
        index=["temperature", "salinity", "BCG"].index(
            st.session_state.get("parameter", "temperature")
        ),
        key="parameter"
    )
