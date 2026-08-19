"""
NDTA 631 - Group Assignment: Data Analysis and Visualisation
Part 4: Database Integration

Builds a normalised SQLite database from the cleaned data (Part 1), runs
analytical SQL queries, demonstrates safe UPDATE/DELETE with parameterised
queries and transactions, and loads query results back into Pandas.

Schema (3rd normal form, star-schema style):

    countries (REF_AREA PK, REF_AREA_LABEL)
        1 --- * observations
    indicators (INDICATOR_CODE PK, INDICATOR_LABEL, SOURCE_DATASET)
        1 --- * observations
    observations (id PK, REF_AREA FK, INDICATOR_CODE FK, TIME_PERIOD,
                  OBS_VALUE, OBS_STATUS_LABEL)

This single `observations` fact table holds BOTH the ITU_ICT and PCH_IXP
data (they share the same long-format shape), with `indicators.SOURCE_DATASET`
distinguishing which original dataset each row came from -- this is the
database-level expression of "the two datasets work together".

SQLite is used because it is file-based, needs no server setup, ships with
Python's standard library (sqlite3), and is fully reproducible for anyone
who clones the GitHub repo and runs this script.
"""

import os
import sqlite3
import sys
import pandas as pd

PROCESSED_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
DB_DIR = os.path.join(os.path.dirname(__file__), "..", "database")
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "ndta631.db")


def load_processed(name: str) -> pd.DataFrame:
    path = os.path.join(PROCESSED_DIR, name)
    if not os.path.exists(path):
        sys.exit(f"ERROR: {path} not found. Run scripts 01 and 02 first.")
    return pd.read_csv(path)


# ---------------------------------------------------------------------------
# 1. BUILD DATABASE: schema + load
# ---------------------------------------------------------------------------

def build_database(conn: sqlite3.Connection, itu_long: pd.DataFrame, pch_long: pd.DataFrame):
    cur = conn.cursor()

    # Fresh start every run so the script is safely re-runnable
    cur.executescript("""
        DROP TABLE IF EXISTS observations;
        DROP TABLE IF EXISTS indicators;
        DROP TABLE IF EXISTS countries;

        CREATE TABLE countries (
            ref_area        TEXT PRIMARY KEY,
            country_name    TEXT NOT NULL
        );

        CREATE TABLE indicators (
            indicator_code  TEXT PRIMARY KEY,
            indicator_label TEXT NOT NULL,
            source_dataset  TEXT NOT NULL CHECK (source_dataset IN ('ITU_ICT', 'PCH_IXP'))
        );

        CREATE TABLE observations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            ref_area        TEXT NOT NULL,
            indicator_code  TEXT NOT NULL,
            time_period     INTEGER NOT NULL,
            obs_value       REAL NOT NULL,
            obs_status      TEXT,
            FOREIGN KEY (ref_area) REFERENCES countries(ref_area),
            FOREIGN KEY (indicator_code) REFERENCES indicators(indicator_code),
            UNIQUE (ref_area, indicator_code, time_period)
        );

        CREATE INDEX idx_obs_country ON observations(ref_area);
        CREATE INDEX idx_obs_indicator ON observations(indicator_code);
        CREATE INDEX idx_obs_year ON observations(time_period);
    """)
    conn.commit()
    print("Schema created: countries, indicators, observations (with FK constraints + indexes).")

    # --- Populate countries (dimension table) ---
    countries = (
        pd.concat([itu_long[["REF_AREA", "REF_AREA_LABEL"]],
                   pch_long[["REF_AREA", "REF_AREA_LABEL"]]])
        .drop_duplicates()
        .rename(columns={"REF_AREA": "ref_area", "REF_AREA_LABEL": "country_name"})
    )
    countries.to_sql("countries", conn, if_exists="append", index=False)

    # --- Populate indicators (dimension table) ---
    itu_ind = itu_long[["INDICATOR", "INDICATOR_LABEL"]].drop_duplicates()
    itu_ind["source_dataset"] = "ITU_ICT"
    pch_ind = pch_long[["INDICATOR", "INDICATOR_LABEL"]].drop_duplicates()
    pch_ind["source_dataset"] = "PCH_IXP"
    indicators = pd.concat([itu_ind, pch_ind]).rename(
        columns={"INDICATOR": "indicator_code", "INDICATOR_LABEL": "indicator_label"})
    indicators.to_sql("indicators", conn, if_exists="append", index=False)

    # --- Populate observations (fact table) ---
    obs_cols = {"REF_AREA": "ref_area", "INDICATOR": "indicator_code",
                "TIME_PERIOD": "time_period", "OBS_VALUE": "obs_value",
                "OBS_STATUS_LABEL": "obs_status"}
    itu_obs = itu_long.rename(columns=obs_cols)[list(obs_cols.values())]
    pch_obs = pch_long.rename(columns=obs_cols)[list(obs_cols.values())]
    observations = pd.concat([itu_obs, pch_obs], ignore_index=True)
    observations.to_sql("observations", conn, if_exists="append", index=False)

    conn.commit()

    print(f"Loaded: {len(countries)} countries, {len(indicators)} indicators, "
          f"{len(observations)} observations.")


# ---------------------------------------------------------------------------
# 2. QUERY: analytical SQL, results loaded back into Pandas
# ---------------------------------------------------------------------------

def run_queries(conn: sqlite3.Connection):
    print("\n" + "=" * 70)
    print("ANALYTICAL QUERIES (results loaded into Pandas via pd.read_sql_query)")
    print("=" * 70)

    # Query 1: South Africa's latest score on every indicator, joined across
    # all three tables -- demonstrates multi-table JOIN + subquery for "latest year".
    q1 = """
        SELECT c.country_name,
               i.indicator_label,
               i.source_dataset,
               o.time_period,
               o.obs_value
        FROM observations o
        JOIN countries  c ON c.ref_area = o.ref_area
        JOIN indicators i ON i.indicator_code = o.indicator_code
        WHERE o.ref_area = 'ZAF'
          AND o.time_period = (
              SELECT MAX(o2.time_period) FROM observations o2
              WHERE o2.ref_area = o.ref_area AND o2.indicator_code = o.indicator_code
          )
        ORDER BY i.source_dataset, i.indicator_label;
    """
    df1 = pd.read_sql_query(q1, conn)
    print("\n[Query 1] South Africa's latest value for every indicator (JOIN + subquery):")
    print(df1.to_string(index=False))

    # Query 2: peer-country ranking on regulatory score, with SQL-side
    # aggregation (AVG) and a window-free rank via ORDER BY.
    q2 = """
        SELECT c.country_name,
               o.obs_value AS reg_overall_score,
               o.time_period
        FROM observations o
        JOIN countries c ON c.ref_area = o.ref_area
        WHERE o.indicator_code = 'ITU_ICT_REG_OVRL_SCR'
          AND o.time_period = (
              SELECT MAX(o2.time_period) FROM observations o2
              WHERE o2.ref_area = o.ref_area AND o2.indicator_code = o.indicator_code
          )
        ORDER BY reg_overall_score DESC;
    """
    df2 = pd.read_sql_query(q2, conn)
    print("\n[Query 2] Peer countries ranked by latest Regulatory Overall Score:")
    print(df2.to_string(index=False))

    # Query 3: GROUP BY + aggregate functions -- average score per source
    # dataset per country, showing SQL doing real aggregation work.
    q3 = """
        SELECT c.country_name,
               i.source_dataset,
               COUNT(*)          AS num_observations,
               ROUND(AVG(o.obs_value), 2) AS avg_value,
               ROUND(MIN(o.obs_value), 2) AS min_value,
               ROUND(MAX(o.obs_value), 2) AS max_value
        FROM observations o
        JOIN countries  c ON c.ref_area = o.ref_area
        JOIN indicators i ON i.indicator_code = o.indicator_code
        WHERE c.ref_area = 'ZAF'
        GROUP BY i.source_dataset
        ORDER BY i.source_dataset;
    """
    df3 = pd.read_sql_query(q3, conn)
    print("\n[Query 3] South Africa: aggregate stats per source dataset (GROUP BY + AVG/MIN/MAX):")
    print(df3.to_string(index=False))

    # Query 4: South Africa's full regulatory-score time series (for the
    # trend chart in Part 3) pulled directly from the database.
    q4 = """
        SELECT o.time_period, o.obs_value AS reg_overall_score
        FROM observations o
        WHERE o.ref_area = 'ZAF' AND o.indicator_code = 'ITU_ICT_REG_OVRL_SCR'
        ORDER BY o.time_period;
    """
    df4 = pd.read_sql_query(q4, conn)
    print("\n[Query 4] South Africa's Regulatory Overall Score time series:")
    print(df4.to_string(index=False))

    return df1, df2, df3, df4


# ---------------------------------------------------------------------------
# 3. UPDATE / DELETE: safe, parameterised, transactional
# ---------------------------------------------------------------------------

def demonstrate_update_delete(conn: sqlite3.Connection):
    print("\n" + "=" * 70)
    print("UPDATE / DELETE DEMONSTRATION (parameterised queries, explicit transactions)")
    print("=" * 70)

    cur = conn.cursor()

    # --- Safe UPDATE ---
    # World Bank Data360 occasionally revises published scores. Simulate a
    # revision: Zambia's 2022 Regulatory Overall Score is corrected.
    # ALWAYS use '?' placeholders -- never f-strings/string concatenation --
    # to prevent SQL injection, even though this data is trusted/internal.
    print("\n-- BEFORE update --")
    before = pd.read_sql_query(
        "SELECT ref_area, indicator_code, time_period, obs_value FROM observations "
        "WHERE ref_area = ? AND indicator_code = ? AND time_period = ?",
        conn, params=("ZMB", "ITU_ICT_REG_OVRL_SCR", 2022))
    print(before.to_string(index=False))

    try:
        cur.execute(
            "UPDATE observations SET obs_value = ? "
            "WHERE ref_area = ? AND indicator_code = ? AND time_period = ?",
            (77.0, "ZMB", "ITU_ICT_REG_OVRL_SCR", 2022)
        )
        conn.commit()
        print(f"\nUPDATE succeeded: {cur.rowcount} row(s) affected.")
    except sqlite3.Error as e:
        conn.rollback()
        print(f"UPDATE failed, rolled back: {e}")

    print("\n-- AFTER update --")
    after = pd.read_sql_query(
        "SELECT ref_area, indicator_code, time_period, obs_value FROM observations "
        "WHERE ref_area = ? AND indicator_code = ? AND time_period = ?",
        conn, params=("ZMB", "ITU_ICT_REG_OVRL_SCR", 2022))
    print(after.to_string(index=False))

    # --- Safe DELETE ---
    # Demonstrate removing a single duplicate/erroneous observation safely.
    # First INSERT a deliberately duplicate-looking test row into a year that
    # doesn't already exist for this indicator, then delete ONLY that row --
    # showing the delete is scoped precisely and doesn't touch real data.
    print("\n-- Inserting a test row to safely demonstrate DELETE --")
    try:
        cur.execute(
            "INSERT INTO observations (ref_area, indicator_code, time_period, obs_value, obs_status) "
            "VALUES (?, ?, ?, ?, ?)",
            ("ZAF", "ITU_ICT_REG_OVRL_SCR", 1999, 0.0, "Test - to be deleted")
        )
        conn.commit()
        print(f"Inserted test row with id={cur.lastrowid}.")
    except sqlite3.IntegrityError as e:
        conn.rollback()
        print(f"INSERT failed (constraint violation), rolled back: {e}")

    test_row = pd.read_sql_query(
        "SELECT * FROM observations WHERE obs_status = ?",
        conn, params=("Test - to be deleted",))
    print("\n-- Test row before DELETE --")
    print(test_row.to_string(index=False))

    try:
        cur.execute("DELETE FROM observations WHERE obs_status = ?",
                    ("Test - to be deleted",))
        conn.commit()
        print(f"\nDELETE succeeded: {cur.rowcount} row(s) removed.")
    except sqlite3.Error as e:
        conn.rollback()
        print(f"DELETE failed, rolled back: {e}")

    remaining = pd.read_sql_query(
        "SELECT COUNT(*) AS count FROM observations WHERE obs_status = ?",
        conn, params=("Test - to be deleted",))
    print(f"Rows remaining with test status (should be 0): {remaining['count'].iloc[0]}")

    # Revert the earlier UPDATE so the database matches the cleaned CSVs
    # exactly for anyone re-running downstream scripts.
    cur.execute(
        "UPDATE observations SET obs_value = ? "
        "WHERE ref_area = ? AND indicator_code = ? AND time_period = ?",
        (76.333333, "ZMB", "ITU_ICT_REG_OVRL_SCR", 2022)
    )
    conn.commit()
    print("\n(Reverted the demo UPDATE so the database matches the source CSVs "
          "for downstream reproducibility.)")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    itu_long = load_processed("itu_ict_clean_long.csv")
    pch_long = load_processed("pch_ixp_clean_long.csv")

    # Remove any existing DB file so the script is idempotent/re-runnable
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("PRAGMA foreign_keys = ON;")  # enforce FK constraints
    except sqlite3.Error as e:
        sys.exit(f"ERROR: could not connect to database: {e}")

    try:
        build_database(conn, itu_long, pch_long)
        query_results = run_queries(conn)
        demonstrate_update_delete(conn)

        # Export a query result back to CSV, demonstrating DB -> Pandas -> CSV round trip
        out_path = os.path.join(PROCESSED_DIR, "db_south_africa_latest.csv")
        query_results[0].to_csv(out_path, index=False)
        print(f"\nExported Query 1 result to: {out_path}")

    except Exception as e:
        print(f"\nUnexpected error during database operations: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()
        print(f"\nDatabase connection closed. Database file: {DB_PATH}")


if __name__ == "__main__":
    main()
