const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, AlignmentType, BorderStyle, ImageRun, PageBreak, ShadingType,
  Header, Footer, PageNumber, LevelFormat, convertInchesToTwip,
} = require("docx");
const fs = require("fs");

const FIG = "/home/claude/ndta631-project/outputs/figures";
const OUT = "/home/claude/ndta631-project/outputs/NDTA631_Report.docx";

// ---------------------------------------------------------------------------
// Style constants
// ---------------------------------------------------------------------------
const NAVY = "2C3E6B";
const ORANGE = "E4572E";
const GREY = "595959";
const FONT = "Calibri";

const H1 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_1,
  spacing: { before: 320, after: 160 },
  children: [new TextRun({ text, bold: true, color: NAVY, size: 30, font: FONT })],
});
const H2 = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_2,
  spacing: { before: 240, after: 120 },
  children: [new TextRun({ text, bold: true, color: NAVY, size: 24, font: FONT })],
});
const Body = (text, opts = {}) => new Paragraph({
  spacing: { after: 160, line: 276 },
  alignment: AlignmentType.JUSTIFIED,
  children: [new TextRun({ text, size: 22, font: FONT, ...opts })],
});
const Bullet = (text) => new Paragraph({
  numbering: { reference: "bullet-list", level: 0 },
  spacing: { after: 80 },
  children: [new TextRun({ text, size: 22, font: FONT })],
});
const Caption = (text) => new Paragraph({
  spacing: { before: 60, after: 240 },
  alignment: AlignmentType.CENTER,
  children: [new TextRun({ text, italics: true, size: 19, color: GREY, font: FONT })],
});

const { imageSize } = require("image-size");
function imageParagraph(path, widthPx) {
  const data = fs.readFileSync(path);
  const dims = imageSize(data);
  const w = widthPx || 560;
  const h = Math.round((dims.height / dims.width) * w);
  return new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 160 },
    children: [new ImageRun({ data, transformation: { width: w, height: h }, type: "png" })],
  });
}

function cell(text, opts = {}) {
  return new TableCell({
    width: { size: opts.width || 2000, type: WidthType.DXA },
    shading: opts.header ? { type: ShadingType.CLEAR, fill: NAVY } : (opts.highlight ? { type: ShadingType.CLEAR, fill: "FDE9E1" } : undefined),
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({
      alignment: opts.align || AlignmentType.CENTER,
      children: [new TextRun({
        text: String(text), size: 19, font: FONT,
        bold: !!opts.header, color: opts.header ? "FFFFFF" : "000000",
      })],
    })],
  });
}

function dataTable(headers, rows, colWidths) {
  const headerRow = new TableRow({
    children: headers.map((h, i) => cell(h, { header: true, width: colWidths[i] })),
  });
  const bodyRows = rows.map((r) => new TableRow({
    children: r.cells.map((v, i) => cell(v, { width: colWidths[i], highlight: r.highlight })),
  }));
  return new Table({
    width: { size: colWidths.reduce((a, b) => a + b, 0), type: WidthType.DXA },
    rows: [headerRow, ...bodyRows],
  });
}

// ---------------------------------------------------------------------------
// Data (pulled from the pipeline's saved CSVs, hand-transcribed for the report)
// ---------------------------------------------------------------------------

const regRanking = [
  ["Kenya", "92.0", "3", "48"],
  ["Nigeria", "92.0", "4", "21"],
  ["Egypt", "87.0", "2", "8"],
  ["South Africa", "86.0", "7", "140"],
  ["Ghana", "81.0", "2", "18"],
  ["Mauritius", "79.5", "1", "10"],
  ["Botswana", "78.0", "1", "14"],
  ["Zambia", "76.3", "2", "14"],
  ["Mozambique", "70.5", "1", "15"],
  ["Zimbabwe", "70.3", "1", "10"],
  ["Lesotho", "69.5", "1", "8"],
  ["Namibia", "63.7", "1", "12"],
];

const compositeRanking = [
  ["1", "South Africa", "+1.07"],
  ["2", "Nigeria", "+0.97"],
  ["3", "Kenya", "+0.87"],
  ["4", "Egypt", "+0.65"],
  ["5", "Ghana", "+0.04"],
  ["6", "Mauritius", "+0.01"],
  ["7", "Botswana", "-0.07"],
  ["8", "Zambia", "-0.21"],
  ["9", "Zimbabwe", "-0.31"],
  ["10", "Namibia", "-0.76"],
  ["11", "Lesotho", "-1.13"],
  ["12", "Mozambique", "-1.14"],
];

// ---------------------------------------------------------------------------
// Document sections
// ---------------------------------------------------------------------------

const titlePage = [
  new Paragraph({ spacing: { before: 2000 }, children: [] }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "Sol Plaatje University", bold: true, size: 28, font: FONT, color: NAVY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 100, after: 400 },
    children: [new TextRun({ text: "Diploma in ICT", size: 22, font: FONT, color: GREY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 400, after: 200 },
    children: [new TextRun({
      text: "Digital Governance and Internet Infrastructure in South Africa:",
      bold: true, size: 32, font: FONT,
    })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 600 },
    children: [new TextRun({
      text: "A Comparative Data Analysis Against African Peer Countries",
      bold: true, size: 32, font: FONT,
    })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 200, after: 60 },
    children: [new TextRun({ text: "NDTA 631 \u2013 Data Analysis and Visualisation", size: 22, font: FONT })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { after: 60 },
    children: [new TextRun({ text: "Group Assignment \u2013 2026", size: 22, font: FONT })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 500, after: 40 },
    children: [new TextRun({ text: "Group Members:", bold: true, size: 22, font: FONT })],
  }),
  ...["[Student Name] \u2013 [Student Number]",
      "[Student Name] \u2013 [Student Number]",
      "[Student Name] \u2013 [Student Number]",
      "[Student Name] \u2013 [Student Number]",
      "[Student Name] \u2013 [Student Number]",
      "[Student Name] \u2013 [Student Number]"].map((t) =>
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 40 },
      children: [new TextRun({ text: t, size: 21, font: FONT })] })
  ),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    spacing: { before: 500 },
    children: [new TextRun({ text: "Examiner: Melvin Kisten  |  Due: 24 August 2026", size: 20, font: FONT, color: GREY })],
  }),
  new Paragraph({ children: [new PageBreak()] }),
];

const introduction = [
  H1("1. Introduction"),
  Body(
    "This report analyses two datasets from the World Bank Data360 platform to examine a " +
    "single question: does South Africa's strength in ICT regulatory governance translate into " +
    "strength in physical internet infrastructure, relative to a group of African peer countries? " +
    "The two datasets are deliberately chosen so they work together \u2013 one measures policy and " +
    "regulatory readiness, the other measures a concrete, physical outcome of that policy " +
    "environment: how well-connected a country's internet infrastructure actually is."
  ),
  Body(
    "Dataset 1 (ITU_ICT) is the International Telecommunication Union's ICT Regulatory " +
    "Tracker and Digital Development \"G5\" scores, covering 10 governance indicators across " +
    "194 countries from 2007 to 2023. Dataset 2 (PCH_IXP) is Packet Clearing House data on " +
    "Internet Exchange Points (IXPs) \u2013 physical facilities where internet networks interconnect " +
    "\u2013 covering the number of IXPs and their median number of participating networks, as a " +
    "2024 snapshot."
  ),
  Body(
    "Both datasets were filtered to South Africa plus 11 African/SADC peer countries " +
    "(Botswana, Egypt, Ghana, Kenya, Lesotho, Mauritius, Mozambique, Namibia, Nigeria, Zambia " +
    "and Zimbabwe), selected because all 12 have coverage in both source datasets \u2013 verified " +
    "programmatically before any analysis began, so no country was silently dropped."
  ),
];

const datasetDetails = [
  H1("2. Dataset Details"),
  H2("2.1 ITU ICT Regulatory Tracker and Digital Development Scores"),
  Body(
    "Source: World Bank Data360, originally published by the International Telecommunication " +
    "Union (ITU). The raw file contains 16,370 rows across 39 columns; after removing 31 " +
    "constant/redundant metadata columns (fields like frequency and unit that never varied " +
    "across the file) and filtering to the 12-country peer group, 1,020 usable rows remained. " +
    "Ten indicators are tracked, split into two families: five \"Regulatory Tracker\" indicators " +
    "(covering regulatory authority, mandate, regime, competition framework, and an overall " +
    "score) collected annually from 2007, and five \"G5 Digital Development\" indicators " +
    "(digital development, digital economy policy, national collaboration, policy design, and " +
    "an overall score) collected only in 2021 and 2023. All scores are on a 0\u2013100 scale."
  ),
  H2("2.2 Packet Clearing House Internet Exchange Point Data"),
  Body(
    "Source: World Bank Data360, originally published by Packet Clearing House (PCH), a " +
    "non-profit that operates and monitors global internet exchange infrastructure. The raw " +
    "file contains 404 rows; after cleaning and filtering to the peer group, 24 rows remained " +
    "(12 countries \u00d7 2 indicators). The two indicators are the number of IXPs physically " +
    "located in a country and the median number of networks participating at those IXPs, both " +
    "as a single 2024 snapshot."
  ),
];

const methodology = [
  H1("3. Methodology"),
  H2("3.1 Data Cleaning and Preparation"),
  Body(
    "Both CSVs were loaded with explicit error handling (missing file, empty file, and parse " +
    "errors are all caught and reported). Thirty-one constant SDMX metadata columns were " +
    "dropped, keeping only the eight fields that carry real information. Rows with invalid or " +
    "missing core values (country code, indicator code, year, or observation value) were " +
    "removed; duplicate rows were dropped."
  ),
  Body(
    "The central data-quality challenge was missingness: viewed year-by-year, up to 88% of " +
    "cells were empty for the G5 Digital Development indicators, because those indicators were " +
    "only ever collected in 2021 and 2023, not every year. This is a collection-design pattern, " +
    "not random data loss. Rather than dropping countries with any gap, or fabricating values " +
    "for years an indicator was never measured, the pipeline takes the most recent available " +
    "value per country-indicator \u2013 standard World Bank Data360 practice. This reduced " +
    "missingness in the final analysis table to 0% across all 12 countries and 12 indicators, " +
    "with coverage confirmed programmatically before the two datasets were merged."
  ),
  H2("3.2 Numerical Analysis (NumPy)"),
  Body(
    "Two NumPy array structures were built. A 12-country \u00d7 15-year time-series array (2007\u20132022) " +
    "of the Regulatory Overall Score supported year-over-year growth calculations (np.diff), " +
    "per-country trend statistics, and a reshape into three five-year \u201cpolicy eras\u201d " +
    "(shape (12,15) \u2192 (12,3,5)) to compare early, mid, and recent performance. A separate " +
    "12-country \u00d7 12-indicator snapshot array was z-score normalised via broadcasting, combined " +
    "into an equal-weighted composite index using matrix multiplication, and analysed with a " +
    "full 12\u00d712 correlation matrix (np.corrcoef) linking every governance indicator to the " +
    "infrastructure indicators."
  ),
  H2("3.3 Database Integration"),
  Body(
    "A normalised SQLite database (three tables: countries, indicators, observations) holds " +
    "both source datasets in a single fact table, distinguished by a source_dataset field \u2013 " +
    "the database-level expression of the two datasets working together. Foreign key and " +
    "uniqueness constraints were verified to genuinely reject invalid data, not merely declared. " +
    "Analytical queries used JOINs, correlated subqueries, and GROUP BY aggregation; a safe " +
    "UPDATE and DELETE were each demonstrated using parameterised queries inside explicit " +
    "transactions, with before/after states verified and changes reverted for reproducibility."
  ),
  H2("3.4 Visualisation and Excel Analysis"),
  Body(
    "Six chart types (bar, grouped bar, scatter, line, box plot, and histogram) were produced " +
    "in Python using Matplotlib and Seaborn. A companion Excel workbook was built with " +
    "openpyxl, containing live formulas (RANK, AVERAGE, STDEV, IFERROR, IF) that recalculate " +
    "if the source data changes, three conditional formatting rules, and two native Excel " +
    "charts \u2013 verified with zero formula errors across 183 formulas after recalculation."
  ),
];

const visualisations = [
  H1("4. Visualisations and Findings"),
  H2("4.1 Regulatory Readiness: South Africa vs Peer Countries"),
  imageParagraph(`${FIG}/01_bar_regulatory_score.png`, 480),
  Caption("Figure 1. ICT Regulatory Tracker Overall Score, ranked, South Africa highlighted."),
  Body(
    "South Africa scores 86.0 on the Regulatory Overall Score, above the peer-group mean of " +
    "78.8, but ranks 4th of 12 \u2013 Kenya and Nigeria (both 92.0) and Egypt (87.0) score higher. " +
    "South Africa's regulatory readiness is strong but not exceptional within this peer group."
  ),
  dataTable(
    ["Country", "Reg. Score", "IXPs", "IXP Participants"],
    regRanking.map((r, i) => ({ cells: r, highlight: r[0] === "South Africa" })),
    [2600, 1600, 1400, 1900],
  ),
  Caption("Table 1. Regulatory score and IXP infrastructure, ranked by regulatory score."),

  H2("4.2 Internet Exchange Point Infrastructure"),
  imageParagraph(`${FIG}/02_grouped_bar_ixp_infrastructure.png`, 500),
  Caption("Figure 2. Number of IXPs and median IXP participants by country, 2024."),
  Body(
    "Here the pattern reverses sharply. South Africa has 7 IXPs \u2013 more than three times the " +
    "next-highest country (Nigeria, 4) \u2013 and a median of 140 participants per exchange, over " +
    "five times the peer-group mean (26.5) and ten times the peer-group median (14.0). While " +
    "South Africa is 4th on regulatory score, it is unambiguously 1st on infrastructure scale, " +
    "and by a wide margin. This is consistent with South Africa hosting the continent's largest " +
    "IXP ecosystem (including NAPAfrica and JINX)."
  ),

  H2("4.3 Governance vs Infrastructure: Are They Related?"),
  imageParagraph(`${FIG}/03_scatter_governance_vs_infrastructure.png`, 460),
  Caption("Figure 3. Regulatory score vs number of IXPs, with least-squares trend line."),
  Body(
    "A NumPy correlation matrix (np.corrcoef) across all 12 governance and infrastructure " +
    "indicators found a moderate, positive relationship between regulatory score and IXP count " +
    "(r = 0.64). This confirms governance and infrastructure are related, but the relationship " +
    "is moderate, not strong \u2013 regulatory score alone does not fully predict infrastructure " +
    "scale. South Africa sits well above the trend line: its infrastructure lead is more extreme " +
    "(IXP count z-score +2.80) than its governance lead (regulatory score z-score +0.81), " +
    "suggesting factors beyond regulation \u2013 market size, being the continent's financial hub, " +
    "and decades of legacy telecom investment \u2013 are also driving its infrastructure advantage."
  ),

  H2("4.4 Regulatory Score Over Time"),
  imageParagraph(`${FIG}/04_line_regulatory_trend.png`, 500),
  Caption("Figure 4. Regulatory Overall Score trend, 2007\u20132022, South Africa vs peer-group mean."),
  Body(
    "South Africa began 2007 below the peer-group average (41.3) and overtook the average by " +
    "around 2020. Reshaping the 15-year series into three five-year \u201cpolicy eras\u201d shows South " +
    "Africa's score rose from a mean of 46.5 in the earliest era to 79.1 in the most recent era " +
    "\u2013 the single largest improvement of any country in the peer group across that period, and " +
    "the second-fastest percentage growth rate overall (+108%)."
  ),

  H2("4.5 Distribution of Governance Indicators"),
  imageParagraph(`${FIG}/05_boxplot_governance_indicators.png`, 520),
  Caption("Figure 5. Distribution of all 10 ITU governance indicators across the peer group, South Africa marked."),
  Body(
    "South Africa sits above the median on most governance indicators. Its largest genuine " +
    "outlier (by z-score, not just visual position) is the Policy Design Score, at +2.16 " +
    "standard deviations above the peer mean \u2013 the widest gap of any of the 10 governance " +
    "indicators. The box plot also shows the peer group's spread is wide for the Digital " +
    "Development and G5 Overall scores, and narrower for the Regulatory Authority Score, where " +
    "most peer countries cluster closely together."
  ),

  H2("4.6 Distribution of Regulatory Scores, All Country-Years"),
  imageParagraph(`${FIG}/06_histogram_composite_index.png`, 460),
  Caption("Figure 6. Distribution of Regulatory Overall Scores, all 12 countries \u00d7 15 years (n=180)."),
  Body(
    "Pooling all 180 country-year observations from 2007 to 2022 shows a left-skewed " +
    "distribution: most observations cluster between 60 and 90, with a thinner tail down to " +
    "the 20s and 30s from early-year, lower-scoring observations. South Africa's 2022 score " +
    "(86.0) sits in the upper part of this distribution, but scores in the 80s and 90s are " +
    "common by the later years \u2013 South Africa's current score is high, but not off the " +
    "historical scale for this peer group."
  ),
];

const compositeSection = [
  H1("5. Composite Index and Overall Ranking"),
  Body(
    "To combine governance and infrastructure into a single comparable measure, all 12 " +
    "indicators (10 governance, 2 infrastructure) were z-score normalised and averaged into an " +
    "equal-weighted composite index via matrix multiplication (z \u00b7 w). This is the single " +
    "clearest expression of the two datasets \u201cworking together\u201d: it treats regulatory scores " +
    "on a 0\u2013100 scale and IXP counts on a 1\u201310 scale as directly comparable, standardised units."
  ),
  dataTable(
    ["Rank", "Country", "Composite Index"],
    compositeRanking.map((r) => ({ cells: r, highlight: r[1] === "South Africa" })),
    [1400, 3000, 2500],
  ),
  Caption("Table 2. Composite governance + infrastructure index, ranked."),
  Body(
    "South Africa ranks 1st of 12 on the composite index, ahead of Nigeria and Kenya. Despite " +
    "ranking only 4th on regulatory score alone, its overwhelming infrastructure lead is enough " +
    "to make it the top-ranked country overall once both dimensions are combined."
  ),
];

const database = [
  H1("6. Database Evidence"),
  Body(
    "A SQLite database (ndta631.db) with three tables (countries, indicators, observations) " +
    "stores 1,044 observations from both source datasets in one normalised structure. Referential " +
    "integrity was tested directly: an attempted insert referencing a non-existent country code " +
    "was correctly rejected by the foreign key constraint, and an attempted duplicate " +
    "country-indicator-year observation was correctly rejected by a UNIQUE constraint."
  ),
  Body(
    "A representative query result, joining all three tables to pull South Africa's latest " +
    "value for every indicator, is shown below (abbreviated to the Regulatory Tracker family):"
  ),
  dataTable(
    ["Indicator", "Year", "Value"],
    [
      { cells: ["Reg Authority Score", "2022", "18.0"] },
      { cells: ["Reg Competition Framework Score", "2022", "28.0"] },
      { cells: ["Reg Mandate Score", "2022", "22.0"] },
      { cells: ["Reg Regime Score", "2022", "18.0"] },
      { cells: ["Reg Tracker Overall Score", "2022", "86.0"], highlight: true },
    ],
    [4200, 1500, 1700],
  ),
  Caption("Table 3. Sample SQL query result: South Africa, Regulatory Tracker family (latest year)."),
];

const conclusion = [
  H1("7. Conclusions and Recommendations"),
  H2("7.1 Summary of Findings"),
  Bullet("South Africa ranks 4th of 12 peer countries on ICT regulatory readiness (86.0/100), above the peer average but behind Kenya, Nigeria, and Egypt."),
  Bullet("South Africa ranks 1st of 12 by a wide margin on physical internet infrastructure \u2013 7 IXPs and 140 median participants, both far exceeding every peer country."),
  Bullet("Regulatory score and IXP count are moderately, positively correlated (r = 0.64) across the peer group \u2013 governance and infrastructure are related, but governance alone does not explain South Africa's infrastructure lead."),
  Bullet("South Africa's regulatory score nearly doubled between the earliest (2007\u20132011) and most recent (2018\u20132022) policy eras \u2013 the largest improvement of any peer country."),
  Bullet("On a combined governance + infrastructure composite index, South Africa ranks 1st of 12 overall."),
  H2("7.2 Interpretation"),
  Body(
    "The story these two datasets tell together is that South Africa's internet infrastructure " +
    "advantage is real but only partly explained by its regulatory environment. Good governance " +
    "appears to be a contributing factor \u2013 the moderate positive correlation supports that \u2013 but " +
    "South Africa's infrastructure scale is disproportionate even relative to its own strong " +
    "regulatory score, pointing to other drivers such as market size, its role as a regional " +
    "financial and business hub, and decades of prior telecommunications investment."
  ),
  H2("7.3 Recommendations"),
  Bullet("For peer countries with strong regulatory scores but few IXPs (e.g. Mauritius, Botswana), the gap between governance and infrastructure suggests targeted infrastructure investment, not further regulatory reform, may yield the larger near-term improvement."),
  Bullet("South Africa's continued regulatory improvement (largest gain of any peer country over 2007\u20132022) should be sustained, as regulatory quality is still positively associated with infrastructure growth even if not the dominant factor."),
  Bullet("Given IXP participant counts (a proxy for network effects and interconnection depth) are even more concentrated in South Africa than IXP counts themselves, regional infrastructure-sharing initiatives could help smaller peer countries benefit from South Africa's connectivity without each needing to replicate its scale independently."),
  H2("7.4 Limitations"),
  Body(
    "The PCH_IXP dataset is a single-year (2024) snapshot, so no infrastructure trend over time " +
    "could be analysed \u2013 only the ITU governance data supports a time-series view. The peer " +
    "group of 12 countries, while chosen for full data coverage in both sources, is a relatively " +
    "small sample for correlation analysis; a moderate correlation (r = 0.64) on 12 data points " +
    "should be treated as suggestive rather than conclusive."
  ),
];

// ---------------------------------------------------------------------------
// Assemble document
// ---------------------------------------------------------------------------

const doc = new Document({
  numbering: {
    config: [{
      reference: "bullet-list",
      levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 480, hanging: 260 } } } }],
    }],
  },
  sections: [{
    properties: {
      page: {
        size: { width: 12240, height: 15840 }, // US Letter
        margin: { top: 1080, bottom: 1080, left: 1080, right: 1080 },
      },
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          alignment: AlignmentType.RIGHT,
          children: [new TextRun({ text: "NDTA 631 \u2013 Group Assignment 2026", size: 16, color: GREY, font: FONT })],
        })],
      }),
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [
            new TextRun({ text: "Page ", size: 16, color: GREY, font: FONT }),
            new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GREY, font: FONT }),
            new TextRun({ text: " of ", size: 16, color: GREY, font: FONT }),
            new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: GREY, font: FONT }),
          ],
        })],
      }),
    },
    children: [
      ...titlePage,
      ...introduction,
      ...datasetDetails,
      ...methodology,
      ...visualisations,
      ...compositeSection,
      ...database,
      ...conclusion,
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUT, buf);
  console.log("Saved:", OUT);
});
