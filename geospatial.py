import pandas as pd
import streamlit as st
import leafmap.foliumap as leafmap # type: ignore
import sqlite3

@st.cache_data
def load_float_positions(selected_day , DB_PATH):
    data_table = "f" + selected_day.strftime("%d_%m_%Y")
    conn = sqlite3.connect(DB_PATH)
    try:
        query = f"SELECT platform_number AS platform, lat, lon FROM {data_table}"
        df = pd.read_sql_query(query, conn)
    except Exception as e:
        df = None
    finally:
        conn.close()
    return df

def geospatial_view(DB_PATH):
    data = load_float_positions(st.session_state.selected_day , DB_PATH)
    if data is None:
        st.warning("No float data found in the database.")
        return
    if data.empty:
        st.warning("No float data found in the database.")
        return
    # --- Initialize map centered on Indian Ocean ---
    m = leafmap.Map(
        center=[-20, 80],
        zoom=3,
        max_zoom=3,
        tiles="OpenStreetMap.BZH",   # basemap with NO place/city names
        zoom_control=False,
        draw_control=False,     # ❌ removes drawing tools
        measure_control=False,  # ❌ removes measuring tool
        fullscreen_control=False, # optional, removes fullscreen button
        attribution_control=True,
        toolbar_ctrl=False,
        icon_names=["star"] * len(data),
    )

    # --- Add points as marker cluster ---
    m.add_points_from_xy(
        data,
        x="lon",
        y="lat",
        popup=["platform", "lat", "lon"],
        spin=True,
        add_legend=True,
        cluster=False
    )
    # --- Render map in Streamlit ---
    m.to_streamlit(height=500)