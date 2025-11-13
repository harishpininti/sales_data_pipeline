#!/usr/bin/env python3
import argparse, os, logging
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

REQUIRED_COLS = ['timestamp','product_id','channel','quantity','price_per_unit']

# ----------------------------------------------------------
# Discover & Read
# ----------------------------------------------------------
def discover_files(input_dir):
    p = Path(input_dir)
    files = list(p.glob("*.*"))
    logging.info(f"Discovered {len(files)} files")
    return files

def read_file(path):
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, dtype=str)
    elif suffix in (".json",):
        return pd.read_json(path, lines=True)
    elif suffix == ".parquet":
        return pd.read_parquet(path)
    else:
        logging.warning(f"Unsupported file type: {path.name}, skipping")
        return pd.DataFrame()

# ----------------------------------------------------------
# Clean Data
# ----------------------------------------------------------
def clean_df(df):
    if df.empty:
        return df

    # Ensure required columns
    for c in REQUIRED_COLS:
        if c not in df.columns:
            logging.error(f"Missing required column: {c}")
            raise ValueError(f"Missing required column: {c}")

    df = df.copy()
    df['product_id'] = df['product_id'].astype(str).str.strip().replace({'nan': None})
    df['channel'] = df['channel'].astype(str).str.strip()
    df['quantity'] = pd.to_numeric(df['quantity'], errors='coerce')
    df['price_per_unit'] = pd.to_numeric(df['price_per_unit'], errors='coerce')
    before = len(df)

    # Drop invalid rows
    df = df.dropna(subset=['timestamp','product_id','channel','quantity','price_per_unit'])
    df = df[(df['quantity'] > 0) & (df['price_per_unit'] >= 0)]
    df['revenue'] = df['quantity'] * df['price_per_unit']

    # --- Robust timestamp parser ---
        # --- Robust timestamp parser (fixed) ---
    def parse_timestamps(df):
        df['timestamp'] = df['timestamp'].astype(str).str.strip()

        # Try numeric conversion first
        numeric = pd.to_numeric(df['timestamp'], errors='coerce')

        # Initialize date column
        df['date'] = pd.NaT

        # Numeric mask
        numeric_mask = numeric.notna()

        # For numeric timestamps (detect seconds vs milliseconds)
        if numeric_mask.any():
            timestamps = numeric[numeric_mask]
            timestamps_converted = pd.to_datetime(
                timestamps.where(timestamps < 1e11, timestamps / 1000),
                unit='s',
                errors='coerce',
                utc=True
            )
            df.loc[numeric_mask, 'date'] = timestamps_converted

        # For non-numeric timestamps (ISO/normal date strings)
        if (~numeric_mask).any():
            timestamps_str = df.loc[~numeric_mask, 'timestamp']
            timestamps_converted = pd.to_datetime(
                timestamps_str,
                errors='coerce',
                utc=True
            )
            df.loc[~numeric_mask, 'date'] = timestamps_converted

        # Drop invalid
        df = df.dropna(subset=['date'])

        # Convert to just date (safe because we know it's datetime now)
        df['date'] = pd.to_datetime(df['date']).dt.date

        return df


    df = parse_timestamps(df)

    logging.info(f"Cleaned rows: {before} -> {len(df)}")
    return df

# ----------------------------------------------------------
# Aggregate + Write
# ----------------------------------------------------------
def aggregate_and_write(df, output_dir, engine=None, top_n=5):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if df.empty:
        logging.info("No data to process")
        return

    agg = df.groupby(['date','channel']).agg(
        total_sales=('quantity','sum'),
        total_revenue=('revenue','sum')
    ).reset_index()

    for d in agg['date'].unique():
        day = agg[agg['date']==d]
        csv_path = output_dir / f"daily_report_{d}.csv"
        day.to_csv(csv_path, index=False)
        logging.info(f"Wrote {csv_path}")

    # Top products
    prod = df.groupby(['date','product_id']).agg(
        total_quantity=('quantity','sum'),
        total_revenue=('revenue','sum')
    ).reset_index()

    top = prod.sort_values(['date','total_quantity','total_revenue'], ascending=[True,False,False]) \
              .groupby('date').head(top_n)

    for d in top['date'].unique():
        csv_path = output_dir / f"top_products_{d}.csv"
        top[top['date']==d].to_csv(csv_path, index=False)
        logging.info(f"Wrote {csv_path}")

    # Optional: write to DB
    if engine is not None:
        with engine.begin() as conn:
            for _, row in agg.iterrows():
                conn.execute(text("""
                    INSERT INTO daily_aggregates(date, channel, total_sales, total_revenue)
                    VALUES(:date, :channel, :total_sales, :total_revenue)
                    ON CONFLICT (date, channel)
                    DO UPDATE SET total_sales = EXCLUDED.total_sales, total_revenue = EXCLUDED.total_revenue;
                """), row.to_dict())

            for _, row in top.iterrows():
                conn.execute(text("""
                    INSERT INTO top_products(date, product_id, total_quantity, total_revenue)
                    VALUES(:date, :product_id, :total_quantity, :total_revenue)
                    ON CONFLICT (date, product_id)
                    DO UPDATE SET total_quantity = EXCLUDED.total_quantity, total_revenue = EXCLUDED.total_revenue;
                """), row.to_dict())

        logging.info("Upserted results into DB")

# ----------------------------------------------------------
# Main Entry
# ----------------------------------------------------------
def main(input_dir, output_dir, db_url=None):
    files = discover_files(input_dir)
    dfs = []
    for f in files:
        df = read_file(f)
        if df is None or df.empty:
            continue
        df['__source_file'] = f.name
        dfs.append(df)

    if not dfs:
        logging.info("No files loaded")
        return

    combined = pd.concat(dfs, ignore_index=True)
    clean = clean_df(combined)

    engine = None
    if db_url:
        engine = create_engine(db_url)

    aggregate_and_write(clean, output_dir, engine=engine)

# ----------------------------------------------------------
# Run Script
# ----------------------------------------------------------
if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, help="Input folder path")
    parser.add_argument('--output', required=True, help="Output folder path")
    parser.add_argument('--db-url', required=False, help="Database connection string (optional)")
    args = parser.parse_args()

    main(args.input, args.output, args.db_url)
