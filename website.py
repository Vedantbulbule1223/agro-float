import streamlit as st

# local imports 
from chat import float_chat
from float_plot import float_view
from geospatial import geospatial_view
from plots import salinity_plot, temp_plot
from sidebar import sidebar

# -- Database path --
DB_PATH = "ARGO_DOWNSAMPLED.db"

# settings 
st.set_page_config(
    page_title="Float Chat", 
    page_icon="🌊", 
    layout="wide"
)

def main():
    # sidebar 
    sidebar()

    # main page
    col1, col2 = st.columns([2, 1])
    with col1:
        param = st.session_state.get("parameter", "Temperature").capitalize()
        st.subheader("Visualization workspace")
        tab1, tab2, tab3 = st.tabs([
    "Geospatial Map", 
    f"Average {param} Contour", 
    f"Single Float {param}"
])
        with tab1:
            geospatial_view(DB_PATH)

        with tab2:
            parameter = st.session_state.get('parameter')
            if parameter == "temperature": 
                temp_plot(DB_PATH)
            elif parameter == "salinity":
                salinity_plot(DB_PATH)
            else:
                temp_plot(DB_PATH)
        with tab3:
            float_view(DB_PATH)


    with col2:
        float_chat()

if __name__ == "__main__":
    main()
