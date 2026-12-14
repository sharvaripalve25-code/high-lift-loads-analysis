# High-Lift Component Loads Envelope & Variant Validator

A Python prototype demonstrating automated loads envelope generation, aircraft variant validity checking, and indexed SQLite load-case retrieval for a high-lift flap track component.

![High-Lift Loads Envelope](loads_envelope_plot.png)

## Workflow
1. `generate_loads_data.py`: Generates structured multi-variant load cases (`Static`, `Fatigue`, `Dynamic`) across flap deflection settings (10, 20, and 35 degrees).
2. `analyze_loads_envelope.py`: Computes the 2D Convex Hull envelope (`Fx` vs. `Fz`) for the baseline aircraft using `scipy.spatial.ConvexHull`, identifies critical sizing corner cases, and flags growth-variant points exceeding the certified boundary.
3. `query_loads.py`: Indexes load cases and envelope validity margins into a local SQLite database (`high_lift_loads.db`) with a command-line filter interface for rapid retrieval.

## How to Run
```bash
pip install pandas numpy scipy matplotlib
python generate_loads_data.py
python analyze_loads_envelope.py
python query_loads.py --exceeded-only
```