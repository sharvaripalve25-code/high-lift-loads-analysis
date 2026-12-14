import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull


def is_inside_envelope(point, hull, tol=1e-9):
    """
    Checks if a 2D load point [Fx, Fz] lies inside the baseline ConvexHull.
    In SciPy/Qhull, each row of hull.equations is [nx, ny, offset], where
    points inside the hull satisfy: nx*Fx + ny*Fz + offset <= 0.
    """
    normals = hull.equations[:, :-1]
    offsets = hull.equations[:, -1]
    signed_distances = np.dot(normals, point) + offsets
    max_exceedance = float(np.max(signed_distances))
    return max_exceedance <= tol, round(max_exceedance, 2)


def run_envelope_analysis(csv_path="high_lift_loads_data.csv"):
    df = pd.read_csv(csv_path)

    # Split baseline certified aircraft vs. new growth variant
    df_base = df[df["Aircraft_Variant"] == "Baseline_Variant"].reset_index(drop=True)
    df_var = df[df["Aircraft_Variant"] == "Growth_Variant"].reset_index(drop=True)

    # 1. Build 2D Convex Hull Envelope (Chordwise Force Fx vs. Normal Force Fz)
    base_points = df_base[["Chordwise_Force_Fx_kN", "Normal_Force_Fz_kN"]].to_numpy()
    hull = ConvexHull(base_points)

    # Extract the critical corner load cases that define the outer envelope
    corner_cases = df_base.iloc[hull.vertices].copy()
    print("=== CRITICAL BASELINE SIZING CORNER CASES ===")
    print(
        corner_cases[
            ["Load_Case_ID", "Flap_Setting_deg", "Load_Type", "Chordwise_Force_Fx_kN", "Normal_Force_Fz_kN"]
        ].to_string(index=False)
    )

    # 2. Check Variant Validity Against the Certified Baseline Envelope
    statuses = []
    exceedances = []

    for _, row in df_var.iterrows():
        pt = np.array([row["Chordwise_Force_Fx_kN"], row["Normal_Force_Fz_kN"]])
        valid, dist = is_inside_envelope(pt, hull)
        statuses.append("Valid_Inside_Envelope" if valid else "Exceeds_Envelope")
        exceedances.append(max(0.0, dist))

    df_var["Envelope_Status"] = statuses
    df_var["Exceedance_Margin_kN"] = exceedances
    df_var.to_csv("variant_validity_report.csv", index=False)

    exceeded_cases = df_var[df_var["Envelope_Status"] == "Exceeds_Envelope"]
    print(f"\n=== VARIANT VALIDITY SUMMARY ({len(df_var)} Growth Variant Cases) ===")
    print(f"Covered by Baseline Envelope : {len(df_var) - len(exceeded_cases)}")
    print(f"Exceeds Baseline Envelope    : {len(exceeded_cases)}\n")

    if not exceeded_cases.empty:
        print("Flagged Cases Requiring Structural Re-Assessment:")
        print(
            exceeded_cases[
                [
                    "Load_Case_ID",
                    "Flap_Setting_deg",
                    "Load_Type",
                    "Chordwise_Force_Fx_kN",
                    "Normal_Force_Fz_kN",
                    "Exceedance_Margin_kN",
                ]
            ].to_string(index=False)
        )

    # 3. Generate Engineering Envelope Plot
    plt.figure(figsize=(10, 6.5))

    # Plot interior baseline points
    plt.scatter(
        df_base["Chordwise_Force_Fx_kN"],
        df_base["Normal_Force_Fz_kN"],
        color="#64748b",
        alpha=0.55,
        label="Baseline Aircraft (Interior Cases)",
    )

    # Plot closed Convex Hull boundary
    hull_loop = np.append(hull.vertices, hull.vertices[0])
    plt.plot(
        base_points[hull_loop, 0],
        base_points[hull_loop, 1],
        color="#1e3a8a",
        linewidth=2.2,
        label="Certified Baseline Loads Envelope",
    )
    plt.fill(
        base_points[hull.vertices, 0],
        base_points[hull.vertices, 1],
        color="#93c5fd",
        alpha=0.20,
    )

    # Highlight baseline sizing corners
    plt.scatter(
        corner_cases["Chordwise_Force_Fx_kN"],
        corner_cases["Normal_Force_Fz_kN"],
        color="#1e3a8a",
        s=75,
        zorder=5,
        label="Baseline Sizing Corner Points",
    )
    for _, row in corner_cases.iterrows():
        plt.annotate(
            row["Load_Case_ID"],
            (row["Chordwise_Force_Fx_kN"], row["Normal_Force_Fz_kN"]),
            textcoords="offset points",
            xytext=(6, 5),
            fontsize=8,
            color="#1e3a8a",
            fontweight="bold",
        )

    # Plot Growth Variant valid vs. exceeded points
    valid_var = df_var[df_var["Envelope_Status"] == "Valid_Inside_Envelope"]
    plt.scatter(
        valid_var["Chordwise_Force_Fx_kN"],
        valid_var["Normal_Force_Fz_kN"],
        color="#16a34a",
        marker="^",
        s=65,
        label="Growth Variant (Valid - Covered)",
    )

    plt.scatter(
        exceeded_cases["Chordwise_Force_Fx_kN"],
        exceeded_cases["Normal_Force_Fz_kN"],
        color="#dc2626",
        marker="X",
        s=95,
        zorder=6,
        label="Growth Variant (Exceeds Envelope)",
    )
    for _, row in exceeded_cases.iterrows():
        plt.annotate(
            f"{row['Load_Case_ID']} (+{row['Exceedance_Margin_kN']} kN)",
            (row["Chordwise_Force_Fx_kN"], row["Normal_Force_Fz_kN"]),
            textcoords="offset points",
            xytext=(6, -10),
            fontsize=8,
            color="#dc2626",
            fontweight="bold",
        )

    plt.title("High-Lift Loads Envelope & Variant Validity Check — Flap Track 2", fontsize=12, fontweight="bold")
    plt.xlabel("Chordwise Force Fx [kN]", fontsize=10.5)
    plt.ylabel("Normal Force Fz [kN]", fontsize=10.5)
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend(loc="upper left", fontsize=8.5, frameon=True)
    plt.tight_layout()
    plt.savefig("loads_envelope_plot.png", dpi=300)
    print("\nSaved plot to 'loads_envelope_plot.png' and report to 'variant_validity_report.csv'.")
    plt.show()


if __name__ == "__main__":
    run_envelope_analysis()