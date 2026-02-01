# float_view.py
import pandas as pd
import streamlit as st
import sqlite3
import plotly.graph_objects as go

# --- Load data function (generic for parameter) ---
@st.cache_data
def load_parameter_data(selected_day, DB_PATH):
    """
    Load parameter data (temperature, salinity, etc.) for the selected day.
    """
    data_table = "d" + selected_day.strftime("%d_%m_%Y")
    conn = sqlite3.connect(DB_PATH)
    query = f"""
        SELECT platform_number, depth, temperature, salinity, day, month, year
        FROM {data_table}
    """
    try:
        df = pd.read_sql_query(query, conn)
    except Exception:
        df = None
    finally:
        conn.close()
    return df

# --- Float view component ---
def float_view(DB_PATH):
    """Render a clean parameter plot for a selected float/platform number."""
    selected_day = st.session_state.get("selected_day")
    parameter = st.session_state.get("parameter", "temperature").lower()

    if selected_day is None:
        st.warning("Please select a date first.")
        return

    # --- Load data ---
    df = load_parameter_data(selected_day, DB_PATH)
    if df is None or df.empty:
        st.warning("No data found for this day.")
        return

    # --- Platform selection ---
    float_list = df['platform_number'].unique().tolist()
    platform_id = st.selectbox("Select a float/platform to visualize", float_list)

    # --- Filter for selected platform ---
    df_float = df[df['platform_number'] == platform_id].sort_values('depth')

    if df_float.empty:
        st.warning(f"No data found for float {platform_id}.")
        return

    # --- Validate parameter ---
    if parameter not in ['temperature', 'salinity']:
        st.warning(f"Parameter {parameter} not available. Showing temperature by default.")
        parameter = "temperature"

    # --- Standard line + markers plot with optional shaded area ---
    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=df_float[parameter],
        y=df_float['depth'],
        mode='lines+markers',
        line=dict(color='royalblue', width=2),
        marker=dict(size=6, color='royalblue'),
        name=parameter.capitalize(),
        hovertemplate=f"{parameter.capitalize()}: %{{x}}<br>Depth: %{{y}} m<extra></extra>"
    ))

    # Shaded area under curve
    fig.add_trace(go.Scatter(
        x=df_float[parameter],
        y=df_float['depth'],
        fill='tozeroy',
        mode='none',
        fillcolor='rgba(65,105,225,0.2)',
        showlegend=False
    ))

    # --- Layout: no grid lines ---
    fig.update_yaxes(
        autorange="reversed",
        title="Depth (m)",
        showgrid=False,
        zeroline=False
    )
    fig.update_xaxes(
        title=f"{parameter.capitalize()}",
        showgrid=False,
        zeroline=False
    )

    fig.update_layout(
        title=f"{parameter.capitalize()} profile for float {platform_id} on {selected_day.strftime('%d %B %Y')}",
        template="plotly_white",
        height=500
    )

    st.plotly_chart(fig, use_container_width=True)