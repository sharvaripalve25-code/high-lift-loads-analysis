import argparse
import os
import sqlite3
import pandas as pd


DB_NAME = "high_lift_loads.db"


def build_database():
    """Loads CSV outputs into a structured SQLite database for fast retrieval."""
    if not os.path.exists("high_lift_loads_data.csv"):
        raise FileNotFoundError("Run 'generate_loads_data.py' first to create high_lift_loads_data.csv.")

    df_all = pd.read_csv("high_lift_loads_data.csv")

    # Merge envelope validity results if Step 2 has been run
    if os.path.exists("variant_validity_report.csv"):
        df_status = pd.read_csv("variant_validity_report.csv")[
            ["Load_Case_ID", "Envelope_Status", "Exceedance_Margin_kN"]
        ]
        df_merged = df_all.merge(df_status, on="Load_Case_ID", how="left")
        df_merged["Envelope_Status"] = df_merged["Envelope_Status"].fillna("Baseline_Reference")
        df_merged["Exceedance_Margin_kN"] = df_merged["Exceedance_Margin_kN"].fillna(0.0)
    else:
        df_merged = df_all.copy()
        df_merged["Envelope_Status"] = "Not_Evaluated"
        df_merged["Exceedance_Margin_kN"] = 0.0

    with sqlite3.connect(DB_NAME) as conn:
        df_merged.to_sql("component_loads", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_variant ON component_loads(Aircraft_Variant);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_flap ON component_loads(Flap_Setting_deg);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON component_loads(Envelope_Status);")


def query_loads(variant=None, flap_deg=None, load_type=None, exceeded_only=False):
    """Queries the SQLite database using dynamic engineering filters."""
    query = "SELECT * FROM component_loads WHERE 1=1"
    params = []

    if variant:
        query += " AND Aircraft_Variant = ?"
        params.append(variant)
    if flap_deg is not None:
        query += " AND Flap_Setting_deg = ?"
        params.append(flap_deg)
    if load_type:
        query += " AND Load_Type = ?"
        params.append(load_type)
    if exceeded_only:
        query += " AND Envelope_Status = 'Exceeds_Envelope'"

    query += " ORDER BY Normal_Force_Fz_kN DESC"

    with sqlite3.connect(DB_NAME) as conn:
        return pd.read_sql_query(query, conn, params=params)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Query the High-Lift Component Loads Database.")
    parser.add_argument("--variant", type=str, help="e.g., Baseline_Variant or Growth_Variant")
    parser.add_argument("--flap", type=int, help="Flap setting in degrees (10, 20, or 35)")
    parser.add_argument("--type", type=str, help="Static, Fatigue, or Dynamic")
    parser.add_argument("--exceeded-only", action="store_true", help="Show only cases exceeding baseline envelope")
    args = parser.parse_args()

    build_database()

    # If no flags are passed, run two helpful default queries for quick inspection
    if not any([args.variant, args.flap, args.type, args.exceeded_only]):
        print("Database 'high_lift_loads.db' built and indexed successfully.\n")
        print("--- Demo Query 1: All Growth Variant Cases Exceeding Certified Envelope ---")
        print(query_loads(exceeded_only=True).to_string(index=False))

        print("\n--- Demo Query 2: Top 5 Static Load Cases at 35 deg Flap Deflection ---")
        print(query_loads(flap_deg=35, load_type="Static").head(5).to_string(index=False))
    else:
        results = query_loads(
            variant=args.variant,
            flap_deg=args.flap,
            load_type=args.type,
            exceeded_only=args.exceeded_only,
        )
        print(f"Found {len(results)} matching load cases:\n")
        print(results.to_string(index=False))