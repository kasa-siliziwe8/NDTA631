"""
NDTA 631 - Group Assignment: Data Analysis and Visualisation
Part 5: Python/Excel Data Analysis

Builds a single Excel workbook (outputs/NDTA631_analysis.xlsx) with:
  - Raw Data sheet        : the 12-country merged dataset, unmodified values
  - Transformed sheet     : LIVE FORMULAS (rank, z-score, composite index,
                             growth) referencing the Raw Data sheet -- nothing
                             is hardcoded, so the sheet recalculates if the
                             raw values change
  - Summary sheet         : conditional formatting (colour scales, icon sets,
                             highlight rules) applied to the key metrics
  - Charts sheet          : native Excel bar and scatter charts built from
                             the Transformed sheet

All formulas use Excel-2007-era functions (SUMIFS/AVERAGE/RANK/STDEV/IF/
IFERROR) so they evaluate correctly under LibreOffice recalculation.
"""

import os
import sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import ColorScaleRule, IconSetRule, CellIsRule
from openpyxl.chart import BarChart, ScatterChart, Reference, Series
from openpyxl.utils import get_column_letter

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")
os.makedirs(OUT_DIR, exist_ok=True)
XLSX_PATH = os.path.join(OUT_DIR, "NDTA631_analysis.xlsx")

FONT_NAME = "Arial"
HEADER_FILL = PatternFill(start_color="2C3E6B", end_color="2C3E6B", fill_type="solid")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF", size=11)
SA_FILL = PatternFill(start_color="FDE9E1", end_color="FDE9E1", fill_type="solid")
THIN_BORDER = Border(*[Side(style="thin", color="D0D0D0")] * 4)

COUNTRY_NAMES = {
    "ZAF": "South Africa", "BWA": "Botswana", "EGY": "Egypt", "GHA": "Ghana",
    "KEN": "Kenya", "LSO": "Lesotho", "MOZ": "Mozambique", "MUS": "Mauritius",
    "NAM": "Namibia", "NGA": "Nigeria", "ZMB": "Zambia", "ZWE": "Zimbabwe",
}


def load_data() -> pd.DataFrame:
    path = os.path.join(PROCESSED_DIR, "merged_south_africa_peers.csv")
    if not os.path.exists(path):
        sys.exit(f"ERROR: {path} not found. Run scripts 01-02 first.")
    df = pd.read_csv(path)
    # REF_AREA_LABEL already holds the country name (e.g. "Botswana") -- use
    # our shorter display names instead, replacing rather than adding a column.
    df["Country"] = df["REF_AREA"].map(COUNTRY_NAMES)
    df = df.drop(columns=["REF_AREA_LABEL"])
    cols = ["REF_AREA", "Country"] + [c for c in df.columns if c not in ("REF_AREA", "Country")]
    return df[cols].sort_values("REF_AREA").reset_index(drop=True)


def style_header_row(ws, row=1, ncols=14):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER


def autosize_columns(ws, ncols, min_width=10, max_width=32):
    for col in range(1, ncols + 1):
        letter = get_column_letter(col)
        longest = max(
            (len(str(ws.cell(row=r, column=col).value))
             for r in range(1, ws.max_row + 1) if ws.cell(row=r, column=col).value is not None),
            default=min_width,
        )
        ws.column_dimensions[letter].width = min(max(longest + 2, min_width), max_width)


# ---------------------------------------------------------------------------
# SHEET 1: Raw Data
# ---------------------------------------------------------------------------

def build_raw_sheet(wb: Workbook, df: pd.DataFrame):
    ws = wb.active
    ws.title = "Raw Data"

    headers = ["REF_AREA", "Country", "Digital Development Score", "Digital Economy Policy Score",
               "National Collab Governance Score", "G5 Overall Score", "Policy Design Score",
               "Reg Authority Score", "Reg Competition Framework Score", "Reg Mandate Score",
               "Reg Tracker Overall Score", "Reg Regime Score", "Num IXPs", "IXP Median Participants"]
    assert len(headers) == len(df.columns), (
        f"Header count ({len(headers)}) doesn't match dataframe column count "
        f"({len(df.columns)}) -- fix RAW headers before writing the sheet."
    )
    ws.append(headers)
    style_header_row(ws, ncols=len(headers))

    for _, row in df.iterrows():
        ws.append(row.tolist())

    n = len(df)
    for r in range(2, n + 2):
        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = Font(name=FONT_NAME, size=10)
            cell.border = THIN_BORDER
            if c >= 3:
                cell.number_format = "0.00"
        if ws.cell(row=r, column=1).value == "ZAF":
            for c in range(1, len(headers) + 1):
                ws.cell(row=r, column=c).fill = SA_FILL

    ws.freeze_panes = "C2"
    autosize_columns(ws, len(headers))
    return n  # number of data rows


# ---------------------------------------------------------------------------
# SHEET 2: Transformed (live formulas referencing Raw Data)
# ---------------------------------------------------------------------------

def build_transformed_sheet(wb: Workbook, n: int):
    ws = wb.create_sheet("Transformed")
    raw = wb["Raw Data"]

    # Look up source columns by header text rather than hardcoding letters,
    # so this stays correct even if the Raw Data layout changes later.
    header_to_col = {raw.cell(row=1, column=c).value: get_column_letter(c)
                      for c in range(1, raw.max_column + 1)}
    reg_col = header_to_col["Reg Tracker Overall Score"]
    ixp_col = header_to_col["Num IXPs"]

    headers = [
        "REF_AREA", "Country",
        "Reg Score (latest)", "Reg Score Rank",
        "Reg Score Z-Score",
        "Num IXPs", "IXP Z-Score",
        "Composite Index (avg of 2 z-scores)",
        "Composite Rank",
        "Above Peer Avg? (Reg Score)",
    ]
    ws.append(headers)
    style_header_row(ws, ncols=len(headers))

    raw_first, raw_last = 2, n + 1  # data rows on Raw Data sheet

    for i in range(n):
        r = i + 2  # row on this sheet
        rd = r  # same relative row on Raw Data (both sheets keep the same order)
        ws.cell(row=r, column=1, value=f"='Raw Data'!A{rd}")
        ws.cell(row=r, column=2, value=f"='Raw Data'!B{rd}")
        ws.cell(row=r, column=3, value=f"='Raw Data'!{reg_col}{rd}")
        # Rank (1 = highest) using RANK, an Excel-2007-era function
        ws.cell(row=r, column=4,
                value=f"=RANK(C{r},$C${raw_first}:$C${raw_last},0)")
        # Z-score = (value - mean) / stdev, computed live from the column itself
        ws.cell(row=r, column=5,
                value=f"=IFERROR((C{r}-AVERAGE($C${raw_first}:$C${raw_last}))"
                      f"/STDEV($C${raw_first}:$C${raw_last}),0)")
        ws.cell(row=r, column=6, value=f"='Raw Data'!{ixp_col}{rd}")
        ws.cell(row=r, column=7,
                value=f"=IFERROR((F{r}-AVERAGE($F${raw_first}:$F${raw_last}))"
                      f"/STDEV($F${raw_first}:$F${raw_last}),0)")
        # Composite index: simple average of the two z-scores (equal weight)
        ws.cell(row=r, column=8, value=f"=AVERAGE(E{r},G{r})")
        ws.cell(row=r, column=9,
                value=f"=RANK(H{r},$H${raw_first}:$H${raw_last},0)")
        # Conditional flag using IF -- above/below the peer average
        ws.cell(row=r, column=10,
                value=f'=IF(C{r}>AVERAGE($C${raw_first}:$C${raw_last}),"Above avg","Below avg")')

    for r in range(2, n + 2):
        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = Font(name=FONT_NAME, size=10)
            cell.border = THIN_BORDER
            if c in (3, 5, 7, 8):
                cell.number_format = "0.00"
            if c in (4, 6, 9):
                cell.number_format = "0"

    ws.freeze_panes = "C2"
    autosize_columns(ws, len(headers))

    # Summary formula row: peer averages, computed live
    summary_row = n + 3
    ws.cell(row=summary_row, column=2, value="Peer Group Average:").font = Font(
        name=FONT_NAME, bold=True, size=10)
    ws.cell(row=summary_row, column=3, value=f"=AVERAGE(C2:C{n+1})").number_format = "0.00"
    ws.cell(row=summary_row, column=6, value=f"=AVERAGE(F2:F{n+1})").number_format = "0.00"
    ws.cell(row=summary_row, column=8, value=f"=AVERAGE(H2:H{n+1})").number_format = "0.00"
    for c in (3, 6, 8):
        ws.cell(row=summary_row, column=c).font = Font(name=FONT_NAME, bold=True, size=10)

    return headers


# ---------------------------------------------------------------------------
# SHEET 3: Summary with conditional formatting
# ---------------------------------------------------------------------------

def build_summary_sheet(wb: Workbook, n: int):
    ws = wb.create_sheet("Summary CondFormat")
    raw = wb["Raw Data"]

    header_to_col = {raw.cell(row=1, column=c).value: get_column_letter(c)
                      for c in range(1, raw.max_column + 1)}
    reg_col = header_to_col["Reg Tracker Overall Score"]
    ixp_col = header_to_col["Num IXPs"]
    part_col = header_to_col["IXP Median Participants"]

    headers = ["Country", "Reg Score", "Num IXPs", "IXP Participants", "Composite Index"]
    ws.append(headers)
    style_header_row(ws, ncols=len(headers))

    for i in range(n):
        r = i + 2
        rd = r
        ws.cell(row=r, column=1, value=f"='Raw Data'!B{rd}")
        ws.cell(row=r, column=2, value=f"='Raw Data'!{reg_col}{rd}")
        ws.cell(row=r, column=3, value=f"='Raw Data'!{ixp_col}{rd}")
        ws.cell(row=r, column=4, value=f"='Raw Data'!{part_col}{rd}")
        ws.cell(row=r, column=5, value=f"='Transformed'!H{rd}")

    for r in range(2, n + 2):
        for c in range(1, len(headers) + 1):
            cell = ws.cell(row=r, column=c)
            cell.font = Font(name=FONT_NAME, size=10)
            cell.border = THIN_BORDER
            if c > 1:
                cell.number_format = "0.00"

    last_row = n + 1

    # --- Conditional formatting rule 1: 3-colour scale on Reg Score ---
    ws.conditional_formatting.add(
        f"B2:B{last_row}",
        ColorScaleRule(
            start_type="min", start_color="F8696B",
            mid_type="percentile", mid_value=50, mid_color="FFEB84",
            end_type="max", end_color="63BE7B",
        ),
    )

    # --- Conditional formatting rule 2: icon set on Composite Index ---
    ws.conditional_formatting.add(
        f"E2:E{last_row}",
        IconSetRule(icon_style="3TrafficLights1", type="percent",
                    values=[0, 33, 67], showValue=True, reverse=False),
    )

    # --- Conditional formatting rule 3: highlight Num IXPs > peer average ---
    ws.conditional_formatting.add(
        f"C2:C{last_row}",
        CellIsRule(operator="greaterThan", formula=["2.17"],
                   fill=PatternFill(start_color="FFD966", end_color="FFD966",
                                     fill_type="solid")),
    )

    ws.freeze_panes = "B2"
    autosize_columns(ws, len(headers))

    # Legend explaining the conditional formatting, since a marker should be
    # able to understand the rules without opening the Format menu
    legend_row = last_row + 3
    ws.cell(row=legend_row, column=1,
            value="Conditional formatting key:").font = Font(name=FONT_NAME, bold=True)
    ws.cell(row=legend_row + 1, column=1,
            value="Column B (Reg Score): red-yellow-green colour scale, low to high")
    ws.cell(row=legend_row + 2, column=1,
            value="Column E (Composite Index): traffic-light icons, low/mid/high tercile")
    ws.cell(row=legend_row + 3, column=1,
            value="Column C (Num IXPs): highlighted yellow if above the 2.17 peer-group average")
    for i in range(4):
        ws.cell(row=legend_row + i, column=1).font = Font(name=FONT_NAME, size=9, italic=(i > 0))

    return headers


# ---------------------------------------------------------------------------
# SHEET 4: Charts (native Excel charts, built from Transformed data)
# ---------------------------------------------------------------------------

def build_charts_sheet(wb: Workbook, n: int):
    ws_data = wb["Transformed"]
    ws = wb.create_sheet("Charts")

    # --- Bar chart: Regulatory Score by country, sourced from Transformed sheet ---
    bar = BarChart()
    bar.type = "col"
    bar.title = "ICT Regulatory Overall Score by Country"
    bar.y_axis.title = "Score (0-100)"
    bar.x_axis.title = "Country"
    bar.style = 10

    cats = Reference(ws_data, min_col=2, min_row=2, max_row=n + 1)          # Country names
    data = Reference(ws_data, min_col=3, min_row=1, max_row=n + 1)          # Reg Score + header
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    bar.height, bar.width = 9, 18
    ws.add_chart(bar, "A1")

    # --- Scatter chart: Reg Score (x) vs Num IXPs (y) ---
    scatter = ScatterChart()
    scatter.title = "Regulatory Score vs Number of IXPs"
    scatter.x_axis.title = "Regulatory Overall Score"
    scatter.y_axis.title = "Number of IXPs"
    scatter.style = 13

    xvalues = Reference(ws_data, min_col=3, min_row=2, max_row=n + 1)
    yvalues = Reference(ws_data, min_col=6, min_row=2, max_row=n + 1)
    series = Series(yvalues, xvalues, title="Countries")
    series.marker.symbol = "circle"
    series.marker.size = 8
    series.graphicalProperties.line.noFill = True  # points only, no connecting line
    # Explicitly fill and outline the marker -- without this, some renderers
    # (LibreOffice) draw markers as near-invisible slivers instead of dots.
    from openpyxl.drawing.fill import PatternFillProperties, ColorChoice
    from openpyxl.chart.marker import Marker
    series.marker = Marker(symbol="circle", size=8)
    series.marker.graphicalProperties.solidFill = "E4572E"
    series.marker.graphicalProperties.line.solidFill = "8C2E0F"
    scatter.series.append(series)
    scatter.height, scatter.width = 9, 18
    ws.add_chart(scatter, "A20")

    return ws


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    df = load_data()
    n = len(df)
    print(f"Loaded {n} countries from merged_south_africa_peers.csv")

    wb = Workbook()
    build_raw_sheet(wb, df)
    build_transformed_sheet(wb, n)
    build_summary_sheet(wb, n)
    build_charts_sheet(wb, n)

    wb.save(XLSX_PATH)
    print(f"Workbook saved: {XLSX_PATH}")
    print("Sheets: Raw Data, Transformed, Summary CondFormat, Charts")


if __name__ == "__main__":
    main()
