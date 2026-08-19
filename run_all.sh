#!/usr/bin/env bash
# Runs the full NDTA 631 analysis pipeline end to end, in order.
# Each script depends on the outputs of the ones before it.
set -e  # stop immediately if any step fails

echo "=== Step 1/5: Data Preparation ==="
python3 scripts/01_data_preparation.py

echo -e "\n=== Step 2/5: Numerical Analysis (NumPy) ==="
python3 scripts/02_numerical_analysis.py

echo -e "\n=== Step 3/5: Visualisation ==="
python3 scripts/03_visualisation.py

echo -e "\n=== Step 4/5: Database Integration ==="
python3 scripts/04_database_integration.py

echo -e "\n=== Step 5/5: Excel Analysis ==="
python3 scripts/05_excel_analysis.py

echo -e "\n=== Bonus: Building Word/PDF report ==="
node scripts/06_build_report.js

echo -e "\nAll steps complete. Outputs are in outputs/, database/, and data/processed/."
