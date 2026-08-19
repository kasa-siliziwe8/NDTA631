"""
NDTA 631 - Group Assignment: Data Analysis and Visualisation
Part 2: Numerical Analysis (NumPy)

This script performs the numerical/array-based analysis required by the
rubric: NumPy calculations, array reshaping, and vectorised operations,
each with an explanation of what the numbers mean.

Two NumPy structures are built from the cleaned data (data/processed/):

  A. A 2D time-series array: 12 peer countries x 15 years (2007-2022) of the
     ITU "Regulatory Overall Score" -> used for growth-rate, trend and
     volatility calculations, plus reshaping demonstrations.

  B. A 2D snapshot array: 12 peer countries x 12 latest-year indicators
     (10 ITU governance indicators + 2 PCH infrastructure indicators) ->
     used for normalisation (z-scores), a composite index via matrix
     algebra, and a NumPy correlation matrix linking governance to
     infrastructure -- the core of the "do the two datasets tell one
     story" argument.

Run after scripts/01_data_preparation.py has produced the processed CSVs.
"""

import os
import sys
import numpy as np
import pandas as pd

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
OUT_DIR = PROCESSED_DIR  # numeric outputs are saved alongside the cleaned data


def load_processed(name: str) -> pd.DataFrame:
    path = os.path.join(PROCESSED_DIR, name)
    if not os.path.exists(path):
        sys.exit(f"ERROR: {path} not found. Run scripts/01_data_preparation.py first.")
    return pd.read_csv(path)


# ---------------------------------------------------------------------------
# A. TIME-SERIES ARRAY: countries x years, Regulatory Overall Score
# ---------------------------------------------------------------------------

def build_time_series_array(itu_long: pd.DataFrame):
    """
    Build a countries x years 2D NumPy array for one indicator
    (ITU_ICT_REG_OVRL_SCR), plus the row/column labels needed to read it.
    """
    reg = itu_long[itu_long["INDICATOR"] == "ITU_ICT_REG_OVRL_SCR"]
    pivot = reg.pivot_table(index="REF_AREA", columns="TIME_PERIOD", values="OBS_VALUE")
    pivot = pivot.sort_index()  # alphabetical by REF_AREA for a stable row order

    countries = pivot.index.to_numpy()
    years = pivot.columns.to_numpy()
    arr = pivot.to_numpy(dtype=np.float64)  # shape: (12 countries, 15 years)

    return arr, countries, years


def analyse_time_series(arr: np.ndarray, countries: np.ndarray, years: np.ndarray):
    print("\n" + "=" * 70)
    print("A. TIME-SERIES ARRAY ANALYSIS: Regulatory Overall Score, 2007-2022")
    print("=" * 70)
    print(f"Array shape: {arr.shape}  (rows=countries, cols=years)")
    print(f"Years covered: {years.min()}-{years.max()} ({arr.shape[1]} data points per country)")

    za_idx = np.where(countries == "ZAF")[0][0]

    # --- Vectorised summary stats along axis=1 (across years, per country) ---
    row_mean = arr.mean(axis=1)
    row_std = arr.std(axis=1)
    row_min = arr.min(axis=1)
    row_max = arr.max(axis=1)

    print("\nPer-country summary (NumPy .mean/.std/.min/.max along axis=1):")
    for i, c in enumerate(countries):
        marker = "  <-- SOUTH AFRICA" if c == "ZAF" else ""
        print(f"  {c}: mean={row_mean[i]:6.2f}  std={row_std[i]:5.2f}  "
              f"min={row_min[i]:6.2f}  max={row_max[i]:6.2f}{marker}")

    # --- Year-over-year growth using np.diff (vectorised, no loops) ---
    yoy_change = np.diff(arr, axis=1)  # shape (12, 14): change between consecutive years
    za_yoy = yoy_change[za_idx]
    total_growth = arr[:, -1] - arr[:, 0]          # 2022 score minus 2007 score, all countries
    pct_growth = (total_growth / arr[:, 0]) * 100   # percentage growth, vectorised division

    print(f"\nSouth Africa year-over-year changes (np.diff, {years[0]}->{years[-1]}):")
    print(f"  {np.round(za_yoy, 2)}")
    print(f"  Largest single-year jump: +{za_yoy.max():.2f} "
          f"(between {years[np.argmax(za_yoy)]} and {years[np.argmax(za_yoy)+1]})")

    print(f"\nTotal growth {years[0]}->{years[-1]} across peer group "
          f"(np.round(total_growth, 2)):")
    for i, c in enumerate(countries):
        print(f"  {c}: +{total_growth[i]:5.2f} points ({pct_growth[i]:+6.1f}%)")

    fastest_idx = int(np.argmax(pct_growth))
    print(f"\nFastest-improving country by % growth: {countries[fastest_idx]} "
          f"({pct_growth[fastest_idx]:+.1f}%)")
    print(f"South Africa's % growth: {pct_growth[za_idx]:+.1f}% "
          f"(rank {int(np.sum(pct_growth > pct_growth[za_idx])) + 1} of {len(countries)} "
          f"by growth rate)")

    # --- np.corrcoef: is South Africa's trajectory correlated with the peer-group average? ---
    peer_mean_trend = arr.mean(axis=0)  # average score per year across all 12 countries
    corr = np.corrcoef(arr[za_idx], peer_mean_trend)[0, 1]
    print(f"\nCorrelation (np.corrcoef) between South Africa's yearly trend and the "
          f"peer-group average yearly trend: r={corr:.3f}")
    print("  Interpretation: South Africa's regulatory score has moved in the same "
          "general direction as the rest of the peer group over time (both rising), "
          "but starting from a much lower base in 2007 and closing the gap.")

    # --- Reshaping demonstration ---
    # Reshape the (12, 15) array into 3 blocks of 5 years each -> (12, 3, 5)
    # This groups the 15 years into three ~5-year "policy eras" for comparison,
    # trimming the final partial year so the reshape divides evenly.
    n_years = arr.shape[1]
    usable_years = (n_years // 3) * 3          # largest multiple of 3 <= n_years
    trimmed = arr[:, :usable_years]              # drop trailing column(s) if any
    reshaped = trimmed.reshape(arr.shape[0], 3, usable_years // 3)
    era_means = reshaped.mean(axis=2)             # mean score per country per era

    print(f"\nReshape demonstration: {arr.shape} -> trimmed to "
          f"{trimmed.shape} -> reshaped to {reshaped.shape} "
          f"(12 countries x 3 eras x {usable_years // 3} years/era)")
    print("Mean Regulatory Score per country per era (era 1 = earliest years, "
          "era 3 = most recent):")
    era_labels = ["Era 1 (early)", "Era 2 (mid)", "Era 3 (recent)"]
    era_df = pd.DataFrame(era_means, index=countries, columns=era_labels).round(2)
    print(era_df)
    print(f"\nSouth Africa's biggest jump was between {era_labels[0]} and "
          f"{era_labels[2]}: +{era_means[za_idx, 2] - era_means[za_idx, 0]:.2f} points, "
          f"the {'largest' if (era_means[:, 2]-era_means[:, 0]).argmax() == za_idx else 'not the largest'} "
          f"improvement in the peer group across policy eras.")

    era_df.to_csv(os.path.join(OUT_DIR, "regulatory_score_by_era.csv"))
    return {
        "row_mean": row_mean, "pct_growth": pct_growth, "corr_with_peer_trend": corr,
        "era_means": era_means, "countries": countries,
    }


# ---------------------------------------------------------------------------
# B. SNAPSHOT ARRAY: countries x indicators (governance + infrastructure)
# ---------------------------------------------------------------------------

def build_snapshot_array(merged: pd.DataFrame):
    """Build a countries x indicators 2D array from the merged latest-year table."""
    indicator_cols = [c for c in merged.columns if c not in ("REF_AREA", "REF_AREA_LABEL")]
    merged_sorted = merged.sort_values("REF_AREA").reset_index(drop=True)
    countries = merged_sorted["REF_AREA"].to_numpy()
    arr = merged_sorted[indicator_cols].to_numpy(dtype=np.float64)
    return arr, countries, np.array(indicator_cols)


def analyse_snapshot(arr: np.ndarray, countries: np.ndarray, indicators: np.ndarray):
    print("\n" + "=" * 70)
    print("B. SNAPSHOT ARRAY ANALYSIS: 12 countries x 12 latest-year indicators")
    print("=" * 70)
    print(f"Array shape: {arr.shape}  (rows=countries, cols=indicators)")

    za_idx = int(np.where(countries == "ZAF")[0][0])

    # --- Z-score normalisation (vectorised): puts governance scores (0-100)
    # and infrastructure counts (1-140) on the same scale so they can be
    # combined and compared fairly -- this is the key numerical step that
    # makes "one clear story" out of two datasets with very different units.
    col_mean = arr.mean(axis=0)
    col_std = arr.std(axis=0)
    z = (arr - col_mean) / col_std   # broadcasting: (12,12) - (12,) / (12,)

    print("\nZ-score normalisation (per-indicator mean=0, std=1 via broadcasting):")
    print(f"  arr shape {arr.shape}, col_mean shape {col_mean.shape}, "
          f"broadcast result shape {z.shape}")
    print("South Africa's z-scores (positive = above peer average):")
    for name, val in zip(indicators, z[za_idx]):
        flag = "  <-- outlier (|z|>2)" if abs(val) > 2 else ""
        print(f"  {name:35s}: {val:+.2f}{flag}")

    # --- Composite index via matrix multiplication (np.dot) ---
    # Equal-weighted composite across ALL 12 indicators, computed as a
    # matrix-vector product: composite = Z . w, where w is a weight vector.
    weights = np.ones(arr.shape[1]) / arr.shape[1]   # equal weights, sum to 1
    composite = z.dot(weights)                        # shape (12,)

    print(f"\nComposite index (matrix multiplication z @ weights, "
          f"weights shape {weights.shape}):")
    order = np.argsort(-composite)  # descending
    for rank, idx in enumerate(order, start=1):
        marker = "  <-- SOUTH AFRICA" if countries[idx] == "ZAF" else ""
        print(f"  #{rank:2d} {countries[idx]}: composite={composite[idx]:+.3f}{marker}")

    za_rank = int(np.where(order == za_idx)[0][0]) + 1
    print(f"\nSouth Africa's overall composite rank: #{za_rank} of {len(countries)}")

    # --- Correlation matrix (np.corrcoef) across ALL indicator pairs ---
    corr_matrix = np.corrcoef(arr, rowvar=False)  # shape (12, 12): indicator x indicator
    corr_df = pd.DataFrame(corr_matrix, index=indicators, columns=indicators).round(2)
    corr_df.to_csv(os.path.join(OUT_DIR, "indicator_correlation_matrix.csv"))

    # The specific correlation the whole assignment story rests on:
    # regulatory score (governance) vs number of IXPs (infrastructure)
    reg_i = int(np.where(indicators == "reg_tracker_overall_score")[0][0])
    ixp_i = int(np.where(indicators == "num_ixps")[0][0])
    part_i = int(np.where(indicators == "ixp_median_participants")[0][0])

    r_reg_ixp = corr_matrix[reg_i, ixp_i]
    r_reg_part = corr_matrix[reg_i, part_i]

    print(f"\nKey correlation (governance <-> infrastructure), "
          f"np.corrcoef on the full 12x12 array:")
    print(f"  reg_tracker_overall_score vs num_ixps:              r={r_reg_ixp:+.3f}")
    print(f"  reg_tracker_overall_score vs ixp_median_participants: r={r_reg_part:+.3f}")

    if abs(r_reg_ixp) < 0.3:
        interp = ("weak/negligible -- regulatory score alone does not strongly "
                   "predict how many IXPs a country has")
    elif abs(r_reg_ixp) < 0.7:
        interp = "moderate -- some positive association, but far from the whole story"
    else:
        interp = "strong -- regulatory readiness and IXP count move closely together"
    print(f"  Interpretation: {interp}. This matters for the report's narrative: "
          f"South Africa's infrastructure lead (num_ixps z={z[za_idx, ixp_i]:+.2f}) "
          f"is far more extreme than its governance lead "
          f"(reg score z={z[za_idx, reg_i]:+.2f}), so infrastructure scale looks "
          f"driven by more than regulation alone (e.g. market size, legacy "
          f"telecom infrastructure, being the continent's financial hub).")

    return {
        "z": z, "composite": composite, "corr_matrix": corr_matrix,
        "r_reg_ixp": r_reg_ixp, "r_reg_part": r_reg_part,
    }


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    itu_long = load_processed("itu_ict_clean_long.csv")
    merged = load_processed("merged_south_africa_peers.csv")

    # A. Time-series array + analysis
    ts_arr, ts_countries, years = build_time_series_array(itu_long)
    ts_results = analyse_time_series(ts_arr, ts_countries, years)

    # B. Snapshot array + analysis
    snap_arr, snap_countries, indicators = build_snapshot_array(merged)
    snap_results = analyse_snapshot(snap_arr, snap_countries, indicators)

    # Save composite index + z-scores as a readable table for the report/viz stage
    z_df = pd.DataFrame(snap_results["z"], index=snap_countries, columns=indicators).round(2)
    z_df["composite_index"] = snap_results["composite"].round(3)
    z_df = z_df.sort_values("composite_index", ascending=False)
    z_df.to_csv(os.path.join(OUT_DIR, "zscores_and_composite_index.csv"))

    print("\n" + "=" * 70)
    print("Saved for later parts: regulatory_score_by_era.csv, "
          "indicator_correlation_matrix.csv, zscores_and_composite_index.csv")
    print("=" * 70)


if __name__ == "__main__":
    main()
