import numpy as np
import pandas as pd

# Fixed seed so your results stay reproducible for your GitHub repo and interview
np.random.seed(42)

def generate_high_lift_loads(num_baseline=80, num_variant=40):
    records = []
    case_counter = 1

    # Baseline certified aircraft vs. a heavier/stretched growth variant (+12% load scaling)
    variants = [
        ("Baseline_Variant", num_baseline, 1.00),
        ("Growth_Variant", num_variant, 1.12),
    ]

    flap_settings = [10, 20, 35]  # Flap angles in degrees (Takeoff -> Approach -> Landing)
    load_types = ["Static", "Fatigue", "Dynamic"]

    for variant, count, variant_scale in variants:
        for _ in range(count):
            flap_deg = np.random.choice(flap_settings, p=[0.30, 0.35, 0.35])
            load_type = np.random.choice(load_types, p=[0.40, 0.40, 0.20])

            # Base aerodynamic forces increase with flap deflection angle
            base_fz = 18.0 + 0.85 * flap_deg   # Normal (lift) force in kN
            base_fx = -4.0 + 0.35 * flap_deg   # Chordwise (drag/suction) force in kN

            # Different load regimes create different force intensities
            if load_type == "Fatigue":
                regime_mult = np.random.uniform(0.65, 0.95)   # Repeated operational cycles
            elif load_type == "Static":
                regime_mult = np.random.uniform(0.95, 1.30)   # Extreme gust / maneuver limits
            else:  # Dynamic
                regime_mult = np.random.uniform(0.85, 1.35)   # Transient deployment / buffeting

            # Compute forces and bending moment with realistic aerodynamic scatter
            fz = round(base_fz * regime_mult * variant_scale + np.random.normal(0, 3.0), 2)
            fx = round(base_fx * regime_mult * variant_scale + np.random.normal(0, 1.8), 2)
            my = round(0.42 * fz + np.random.normal(0, 1.5), 2)  # Root bending moment in kNm

            records.append({
                "Load_Case_ID": f"LC_{case_counter:03d}",
                "Aircraft_Variant": variant,
                "Component": "Flap_Track_2",
                "Flap_Setting_deg": int(flap_deg),
                "Load_Type": load_type,
                "Normal_Force_Fz_kN": fz,
                "Chordwise_Force_Fx_kN": fx,
                "Bending_Moment_My_kNm": my,
            })
            case_counter += 1

    return pd.DataFrame(records)

if __name__ == "__main__":
    df = generate_high_lift_loads()
    df.to_csv("high_lift_loads_data.csv", index=False)

    print("Created 'high_lift_loads_data.csv' with", len(df), "load cases.\n")
    print("First 8 rows:")
    print(df.head(8).to_string(index=False))

    print("\nPeak Normal Force (Fz) & Chordwise Force (Fx) by Variant and Load Type:")
    print(df.groupby(["Aircraft_Variant", "Load_Type"])[["Normal_Force_Fz_kN", "Chordwise_Force_Fx_kN"]].max())