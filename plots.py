import streamlit as st
import sqlite3
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- Load data ---
@st.cache_data
def load_temp_data(selected_day , DB_PATH):
    data_table = "d" + selected_day.strftime("%d_%m_%Y")
    conn = sqlite3.connect(DB_PATH)
    query = f"""
        SELECT profile, depth, temperature, day, month, year
        FROM {data_table}
    """
    try:
        df = pd.read_sql_query(query, conn)
        # Factorize profile into numeric profile_num
        df['profile_num'] = pd.factorize(df['profile'])[0] + 1
    except Exception as e:
        df = None
    finally:
        conn.close()

    return df

@st.cache_data
def load_salinity_data(selected_day , DB_PATH):
    data_table = "d" + selected_day.strftime("%d_%m_%Y")
    conn = sqlite3.connect(DB_PATH)
    query = f"""
        SELECT profile, depth, salinity, day, month, year
        FROM {data_table}
    """
    try:
        df = pd.read_sql_query(query, conn)
        # Factorize profile into numeric profile_num
        df['profile_num'] = pd.factorize(df['profile'])[0] + 1
    except Exception as e:
        df = None
    finally:
        conn.close()

    return df

def temp_plot(DB_PATH):
    df = load_temp_data(st.session_state.selected_day , DB_PATH)
    if df is None:
        st.warning("No data found for this filter.")
    elif df.empty:
        st.warning("No data found for this filter.")
    else:
        # Common depth grid for interpolation
        common_depths = np.linspace(df['depth'].min(), df['depth'].max(), 200)
        profiles = sorted(df['profile_num'].unique())
        z_values = []

        # Build Z matrix: rows = profiles, columns = depth
        for p in profiles:
            prof_df = df[df['profile_num'] == p].sort_values('depth')
            temp_interp = np.interp(common_depths, prof_df['depth'], prof_df['temperature'])
            z_values.append(temp_interp)
        z_values = np.array(z_values)

        # --- Smooth custom colorscale (light blue → dark red) ---
        # Define key colors
        colorscale = [
            [0.0, '#5DADE2'],   # muted light blue
            [0.25, '#48C9B0'],  # soft cyan/teal
            [0.5, '#F4D03F'],   # warm yellow (not neon)
            [0.75, '#E67E22'],  # rich orange
            [1.0, '#C0392B']    # deep red
        ]
        # --- Contour plot ---
        fig = go.Figure(go.Contour(
            z=z_values,
            x=common_depths,
            y=profiles,
            colorscale=colorscale,
            colorbar=dict(title='Temp (°C)'),
            contours=dict(showlabels=True, labelfont=dict(size=10, color='white'))
        ))
        fig.update_layout(
            template="plotly_white",   # clean background
            margin=dict(l=40, r=40, t=60, b=40),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter, sans-serif", size=14, color="#333"),
            title=dict(
                text=f"ARGO Temperature Plot for {st.session_state.selected_day.strftime("%d %B %Y")}",
                x=0.5, xanchor="center",
                font=dict(size=20, color="black")
            ),
            xaxis=dict(
                showgrid=True, gridcolor="#ffffff",
                zeroline=False
            ),
            yaxis=dict(
                showgrid=True, gridcolor="#ffffff",
                zeroline=False
            ),
            height=600
        )
        st.plotly_chart(fig, use_container_width=False)

def salinity_plot(DB_PATH):
    df = load_salinity_data(st.session_state.selected_day, DB_PATH)
    if df is None or df.empty:
        st.warning("No data found for this filter.")
    else:
        # Common depth grid for interpolation
        common_depths = np.linspace(df['depth'].min(), df['depth'].max(), 200)
        profiles = sorted(df['profile_num'].unique())
        z_values = []

        # Build Z matrix: rows = profiles, columns = depth
        for p in profiles:
            prof_df = df[df['profile_num'] == p].sort_values('depth')
            sal_interp = np.interp(common_depths, prof_df['depth'], prof_df['salinity'])
            z_values.append(sal_interp)
        z_values = np.array(z_values)

        # --- Ocean-like colorscale for salinity (light to deep blue) ---
        colorscale = [
            [0.0, '#E6F2FF'],   # very light blue
            [0.25, '#99CCFF'],  # soft blue
            [0.5, '#3399FF'],   # medium blue
            [0.75, '#0066CC'],  # dark blue
            [1.0, '#003366']    # navy / deep ocean
        ]

        # --- Contour plot ---
        fig = go.Figure(go.Contour(
            z=z_values,
            x=common_depths,
            y=profiles,
            colorscale=colorscale,
            colorbar=dict(title='Salinity (PSU)'),   # <-- changed
            contours=dict(showlabels=True, labelfont=dict(size=10, color='black'))
        ))

        fig.update_layout(
            template="plotly_white",
            margin=dict(l=40, r=40, t=60, b=40),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter, sans-serif", size=14, color="#333"),
            title=dict(
                text=f"ARGO Salinity Plot for {st.session_state.selected_day.strftime('%d %B %Y')}",
                x=0.5, xanchor="center",
                font=dict(size=20, color="darkblue")
            ),
            xaxis=dict(
                title="Depth (m)",   # <-- added clarity
                showgrid=True, gridcolor="#ffffff",
                zeroline=False
            ),
            yaxis=dict(
                title="Profile Number",   # <-- clearer label
                showgrid=True, gridcolor="#ffffff",
                zeroline=False
            ),
            height=600
        )

        st.plotly_chart(fig, use_container_width=False)