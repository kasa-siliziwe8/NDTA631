"""
NDTA 631 - Group Assignment: Data Analysis and Visualisation
Part 3: Visualisation

Builds six labelled, coloured charts from the outputs of Parts 1 & 2
(data/processed/*.csv), covering all the chart types the rubric asks for
(bar, scatter, box, histogram) plus a line chart and grouped bar for the
time-series and infrastructure comparisons. Each chart is followed by a
short printed explanation of the trend/pattern it shows.

Figures are saved as PNG files to outputs/figures/ for direct use in the
Word/PDF report (Part 6).
"""

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
FIG_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# Consistent visual style across all charts
sns.set_theme(style="whitegrid", context="notebook")
SA_COLOR = "#E4572E"       # highlight colour for South Africa bars/points
PEER_COLOR = "#4C6EAF"     # neutral colour for peer countries
PALETTE = "crest"

COUNTRY_NAMES = {
    "ZAF": "South Africa", "BWA": "Botswana", "EGY": "Egypt", "GHA": "Ghana",
    "KEN": "Kenya", "LSO": "Lesotho", "MOZ": "Mozambique", "MUS": "Mauritius",
    "NAM": "Namibia", "NGA": "Nigeria", "ZMB": "Zambia", "ZWE": "Zimbabwe",
}


def load_processed(name: str, index_col=None) -> pd.DataFrame:
    path = os.path.join(PROCESSED_DIR, name)
    if not os.path.exists(path):
        sys.exit(f"ERROR: {path} not found. Run scripts 01 and 02 first.")
    return pd.read_csv(path, index_col=index_col)


def savefig(fig, name):
    path = os.path.join(FIG_DIR, name)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path}")


# ---------------------------------------------------------------------------
# 1. BAR CHART - Regulatory Overall Score, ranked, South Africa highlighted
# ---------------------------------------------------------------------------

def plot_regulatory_bar(merged: pd.DataFrame):
    df = merged[["REF_AREA", "reg_tracker_overall_score"]].copy()
    df["country"] = df["REF_AREA"].map(COUNTRY_NAMES)
    df = df.sort_values("reg_tracker_overall_score", ascending=True)
    colors = [SA_COLOR if a == "ZAF" else PEER_COLOR for a in df["REF_AREA"]]

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(df["country"], df["reg_tracker_overall_score"], color=colors)
    ax.set_xlabel("ICT Regulatory Tracker - Overall Score (0-100)")
    ax.set_ylabel("Country")
    ax.set_title("ICT Regulatory Readiness: South Africa vs African Peer Group\n"
                  "(latest available year per country)", fontsize=12, fontweight="bold")
    ax.axvline(df["reg_tracker_overall_score"].mean(), color="grey", linestyle="--",
               linewidth=1, label=f"Peer group mean = {df['reg_tracker_overall_score'].mean():.1f}")
    ax.legend(loc="lower right")
    for i, v in enumerate(df["reg_tracker_overall_score"]):
        ax.text(v + 0.5, i, f"{v:.1f}", va="center", fontsize=9)

    savefig(fig, "01_bar_regulatory_score.png")
    print("Explanation: South Africa (86.0, highlighted orange) sits above the peer mean "
          "(78.8) but ranks 4th of 12 -- Kenya and Nigeria (both 92.0) lead the group. "
          "This bar chart makes the earlier NumPy finding visible at a glance: SA is "
          "strong, not dominant, on regulatory readiness.")


# ---------------------------------------------------------------------------
# 2. GROUPED BAR CHART - IXP infrastructure (count + participants), log scale
# ---------------------------------------------------------------------------

def plot_ixp_grouped_bar(merged: pd.DataFrame):
    df = merged[["REF_AREA", "num_ixps", "ixp_median_participants"]].copy()
    df["country"] = df["REF_AREA"].map(COUNTRY_NAMES)
    df = df.sort_values("num_ixps", ascending=False)

    x = np.arange(len(df))
    width = 0.38

    fig, ax1 = plt.subplots(figsize=(10, 6))
    bars1 = ax1.bar(x - width / 2, df["num_ixps"], width, color=PEER_COLOR,
                     label="Number of IXPs")
    ax1.set_ylabel("Number of Internet Exchange Points", color=PEER_COLOR)
    ax1.tick_params(axis="y", labelcolor=PEER_COLOR)
    ax1.set_xticks(x)
    ax1.set_xticklabels(df["country"], rotation=40, ha="right")

    ax2 = ax1.twinx()
    bars2 = ax2.bar(x + width / 2, df["ixp_median_participants"], width, color="#F2A541",
                     label="Median IXP participants")
    ax2.set_ylabel("Median IXP participants (count)", color="#B5720B")
    ax2.tick_params(axis="y", labelcolor="#B5720B")
    ax2.grid(False)

    # Highlight South Africa's bars with a dark outline
    za_pos = df.index.get_loc(df[df["REF_AREA"] == "ZAF"].index[0])
    bars1[za_pos].set_edgecolor("black"); bars1[za_pos].set_linewidth(2)
    bars2[za_pos].set_edgecolor("black"); bars2[za_pos].set_linewidth(2)

    ax1.set_title("Internet Exchange Point Infrastructure, 2024\n"
                   "(South Africa outlined in black)", fontsize=12, fontweight="bold")
    fig.legend(loc="upper right", bbox_to_anchor=(0.9, 0.88))

    savefig(fig, "02_grouped_bar_ixp_infrastructure.png")
    print("Explanation: South Africa's IXP count (7) and median participants (140) both "
          "dwarf every peer country -- confirming the Part 2 finding that infrastructure "
          "scale is a far bigger outlier (z=+2.80 and +3.18) than regulatory score "
          "(z=+0.81). Most peers cluster at 1-2 IXPs and under 20 participants.")


# ---------------------------------------------------------------------------
# 3. SCATTER PLOT - Regulatory score vs number of IXPs, with trend line
# ---------------------------------------------------------------------------

def plot_scatter_governance_vs_infra(merged: pd.DataFrame):
    df = merged.copy()
    df["country"] = df["REF_AREA"].map(COUNTRY_NAMES)

    fig, ax = plt.subplots(figsize=(8, 6.5))
    colors = [SA_COLOR if a == "ZAF" else PEER_COLOR for a in df["REF_AREA"]]
    sizes = [220 if a == "ZAF" else 90 for a in df["REF_AREA"]]
    ax.scatter(df["reg_tracker_overall_score"], df["num_ixps"], c=colors, s=sizes,
               edgecolor="black", linewidth=0.8, zorder=3)

    for _, row in df.iterrows():
        offset = (2, 0.15) if row["REF_AREA"] != "ZAF" else (2, -0.35)
        # Nudge overlapping labels apart for the cluster of low-score/1-IXP countries
        if row["REF_AREA"] == "LSO":
            offset = (2, 8)
        elif row["REF_AREA"] == "ZWE":
            offset = (2, -14)
        elif row["REF_AREA"] == "MOZ":
            offset = (-45, 4)
        ax.annotate(row["country"], (row["reg_tracker_overall_score"], row["num_ixps"]),
                    textcoords="offset points", xytext=offset, fontsize=8.5)

    # Linear trend line (least-squares fit) using NumPy, consistent with Part 2
    m, b = np.polyfit(df["reg_tracker_overall_score"], df["num_ixps"], 1)
    x_line = np.linspace(df["reg_tracker_overall_score"].min() - 3,
                          df["reg_tracker_overall_score"].max() + 3, 50)
    ax.plot(x_line, m * x_line + b, color="grey", linestyle="--", linewidth=1.5, zorder=2,
            label=f"Trend line (r = {df['reg_tracker_overall_score'].corr(df['num_ixps']):.2f})")

    ax.set_xlabel("ICT Regulatory Tracker - Overall Score")
    ax.set_ylabel("Number of Internet Exchange Points (2024)")
    ax.set_title("Governance vs Infrastructure: Regulatory Score vs IXP Count",
                  fontsize=12, fontweight="bold")
    ax.legend(loc="upper left")

    savefig(fig, "03_scatter_governance_vs_infrastructure.png")
    print("Explanation: the positive but moderate slope (r=0.64) shows regulatory "
          "readiness and IXP count are associated but not tightly coupled. South Africa "
          "(red) is a clear positive outlier above the trend line -- it has far more IXPs "
          "than its regulatory score alone would predict, echoing the Part 2 conclusion "
          "that other factors (market size, financial-hub status) are also driving its "
          "infrastructure lead.")


# ---------------------------------------------------------------------------
# 4. LINE CHART - Regulatory score trend over time, South Africa vs peers
# ---------------------------------------------------------------------------

def plot_trend_line(itu_long: pd.DataFrame):
    reg = itu_long[itu_long["INDICATOR"] == "ITU_ICT_REG_OVRL_SCR"]
    pivot = reg.pivot_table(index="TIME_PERIOD", columns="REF_AREA", values="OBS_VALUE")

    fig, ax = plt.subplots(figsize=(10, 6))
    for col in pivot.columns:
        if col == "ZAF":
            continue
        ax.plot(pivot.index, pivot[col], color=PEER_COLOR, alpha=0.35, linewidth=1.2)
    ax.plot(pivot.index, pivot["ZAF"], color=SA_COLOR, linewidth=3, marker="o",
            markersize=4, label="South Africa", zorder=5)
    peer_mean = pivot.drop(columns="ZAF").mean(axis=1)
    ax.plot(pivot.index, peer_mean, color="black", linewidth=1.8, linestyle="--",
            label="Peer group mean")

    ax.set_xlabel("Year")
    ax.set_ylabel("ICT Regulatory Tracker - Overall Score")
    ax.set_title("Regulatory Score Trend, 2007-2022: South Africa vs Peer Group",
                  fontsize=12, fontweight="bold")
    ax.legend(loc="lower right")

    savefig(fig, "04_line_regulatory_trend.png")
    print("Explanation: South Africa (red) started 2007 well below the peer average "
          "(41.3 vs a higher group mean) but overtook it by the early 2020s, matching "
          "the Part 2 finding of +108% growth (2nd fastest in the group) and the largest "
          "gain of any country between the earliest and most recent 'policy eras'.")


# ---------------------------------------------------------------------------
# 5. BOX PLOT - Distribution of all 10 ITU indicators (latest year), outliers
# ---------------------------------------------------------------------------

def plot_boxplot_indicators(merged: pd.DataFrame):
    itu_cols = ["digital_development_score", "digital_economy_policy_score",
                "national_collab_governance_score", "g5_overall_score",
                "policy_design_score", "reg_authority_score",
                "reg_competition_framework_score", "reg_mandate_score",
                "reg_tracker_overall_score", "reg_regime_score"]
    melted = merged.melt(id_vars=["REF_AREA"], value_vars=itu_cols,
                          var_name="indicator", value_name="score")
    melted["indicator"] = melted["indicator"].str.replace("_", " ").str.title()

    fig, ax = plt.subplots(figsize=(12, 6.5))
    sns.boxplot(data=melted, x="indicator", y="score", ax=ax, color="#B8C9E8",
                fliersize=0)
    sns.stripplot(data=melted, x="indicator", y="score", ax=ax, color="grey",
                  size=4, alpha=0.5, jitter=0.15)

    # Overlay South Africa's values as a highlighted marker on each indicator
    za = merged[merged["REF_AREA"] == "ZAF"][itu_cols].iloc[0]
    for i, col in enumerate(itu_cols):
        ax.scatter(i, za[col], color=SA_COLOR, s=90, zorder=5, edgecolor="black",
                   label="South Africa" if i == 0 else None)

    ax.set_xlabel("")
    ax.set_ylabel("Score (0-100 scale)")
    ax.set_title("Distribution of ITU Governance Indicators Across the Peer Group\n"
                  "(South Africa marked in red)", fontsize=12, fontweight="bold")
    ax.set_xticks(range(len(itu_cols)))
    ax.set_xticklabels(ax.get_xticklabels(), rotation=35, ha="right")
    ax.legend(loc="upper right")

    savefig(fig, "05_boxplot_governance_indicators.png")
    print("Explanation: South Africa sits above the median box on most indicators, and "
          "is a clear outlier on Policy Design Score (matching the Part 2 z-score of "
          "+2.16) -- its widest gap over the peer group among the governance measures. "
          "The boxes show the peer group's spread is wide for indicators like Digital "
          "Development Score and narrow for Regulatory Authority Score.")


# ---------------------------------------------------------------------------
# 6. HISTOGRAM - Distribution of the composite index across all 12 countries
# ---------------------------------------------------------------------------

def plot_histogram_composite(itu_long: pd.DataFrame, zscores: pd.DataFrame):
    # Use the FULL country-year panel (180 observations: 12 countries x 15 years)
    # rather than just the 12 latest-year composite scores -- this gives a
    # genuinely informative distribution shape rather than a 12-bar histogram.
    reg = itu_long[itu_long["INDICATOR"] == "ITU_ICT_REG_OVRL_SCR"]
    values = reg["OBS_VALUE"].to_numpy()

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.hist(values, bins=15, color=PEER_COLOR, edgecolor="black", alpha=0.85)

    za_latest = reg[(reg["REF_AREA"] == "ZAF") & (reg["TIME_PERIOD"] == reg["TIME_PERIOD"].max())]
    za_val = za_latest["OBS_VALUE"].iloc[0]
    ax.axvline(za_val, color=SA_COLOR, linewidth=2.5,
               label=f"South Africa 2022 = {za_val:.1f}")
    ax.axvline(values.mean(), color="grey", linestyle="--", linewidth=1,
               label=f"All country-years mean = {values.mean():.1f}")

    ax.set_xlabel("ICT Regulatory Tracker - Overall Score")
    ax.set_ylabel("Number of country-year observations")
    ax.set_title("Distribution of Regulatory Overall Scores\n"
                 "(all 12 peer countries, 2007-2022, n=180 observations)",
                 fontsize=12, fontweight="bold")
    ax.legend(loc="upper left")

    savefig(fig, "06_histogram_composite_index.png")
    print(f"Explanation: pooling all 180 country-year observations (2007-2022) shows the "
          f"regulatory score distribution is left-skewed -- most scores cluster in the "
          f"60-90 range, with a thinner tail down toward the 20s-40s from early-year, "
          f"lower-scoring observations (mean={values.mean():.1f}, median={np.median(values):.1f}). "
          f"South Africa's 2022 score (86.0, red line) sits in the upper part of the "
          f"distribution, well above the all-years mean -- but the histogram also shows "
          f"that scores in the 80s-90s are common by the later years, so SA's current "
          f"score is high but not off the historical scale for this peer group.")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    merged = load_processed("merged_south_africa_peers.csv")
    itu_long = load_processed("itu_ict_clean_long.csv")
    zscores = pd.read_csv(os.path.join(PROCESSED_DIR, "zscores_and_composite_index.csv"),
                           index_col=0)

    print("=" * 70)
    print("PART 3: VISUALISATION")
    print("=" * 70)

    print("\n[1/6] Bar chart - Regulatory score ranking")
    plot_regulatory_bar(merged)

    print("\n[2/6] Grouped bar chart - IXP infrastructure")
    plot_ixp_grouped_bar(merged)

    print("\n[3/6] Scatter plot - Governance vs infrastructure")
    plot_scatter_governance_vs_infra(merged)

    print("\n[4/6] Line chart - Regulatory score trend over time")
    plot_trend_line(itu_long)

    print("\n[5/6] Box plot - Governance indicator distributions")
    plot_boxplot_indicators(merged)

    print("\n[6/6] Histogram - Regulatory score distribution (all country-years)")
    plot_histogram_composite(itu_long, zscores)

    print(f"\nAll 6 figures saved to: {FIG_DIR}")


if __name__ == "__main__":
    main()
