import sqlite3
import pandas as pd
from scipy.spatial import cKDTree
import re

DB_PATH = "ARGO_DOWNSAMPLED.db"

# ---- CONNECT TO DATABASE ----
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# ---- GET ALL TABLES ----
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [t[0] for t in cursor.fetchall()]

# ---- FILTER PARAMETER TABLES ----
param_tables = [t for t in tables if re.match(r"d\d{2}_\d{2}_\d{4}", t)]
print(f"Found {len(param_tables)} parameter tables.")

# ---- PROCESS EACH TABLE ----
for param_table in param_tables:
    float_table = "f" + param_table[1:]  # corresponding float table
    if float_table not in tables:
        print(f"Skipping {param_table}: corresponding float table {float_table} not found.")
        continue

    print(f"Processing {param_table} ...")

    # Add platform_number column if not exists
    try:
        cursor.execute(f"ALTER TABLE {param_table} ADD COLUMN platform_number TEXT;")
        print("Added column 'platform_number'.")
    except sqlite3.OperationalError:
        print("Column 'platform_number' already exists, skipping add.")

    # Load tables
    df_param = pd.read_sql_query(f"SELECT lat, lon FROM {param_table}", conn)
    df_floats = pd.read_sql_query(f"SELECT platform_number, lat, lon FROM {float_table}", conn)

    if df_param.empty or df_floats.empty:
        print(f"Skipping {param_table}: parameter or float table is empty.")
        continue

    # Match nearest float by lat/lon
    tree = cKDTree(df_floats[['lat', 'lon']].values)
    _, idx = tree.query(df_param[['lat', 'lon']].values)
    df_param['platform_number'] = df_floats.iloc[idx]['platform_number'].values

    # Update table using lat/lon as key
    for _, row in df_param.iterrows():
        cursor.execute(f"""
            UPDATE {param_table}
            SET platform_number = ?
            WHERE lat = ? AND lon = ?
        """, (row['platform_number'], row['lat'], row['lon']))

    conn.commit()
    print(f"Updated {param_table} successfully.")

conn.close()
print("All tables processed.")

