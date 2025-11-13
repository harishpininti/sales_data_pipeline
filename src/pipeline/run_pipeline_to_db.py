
#!/usr/bin/env python3
import argparse, os, csv, logging
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

REQUIRED_COLS = ['timestamp','product_id','channel','quantity','price_per_unit']

def discover_files(input_dir):
    p = Path(input_dir)
    files = list(p.glob("*.*"))
    logging.info(f"Discovered {len(files)} files")
    return files

def read_file(path):
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, parse_dates=['timestamp'], dtype=str)
    elif suffix in (".json",):
        return pd.read_json(path, lines=True)
    elif suffix == ".parquet":
        return pd.read_parquet(path)
    else:
        logging.warning(f"Unsupported file type: {path.name}, skipping")
        return pd.DataFrame()

def clean_df(df):
    if df.empty:
        return df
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
    df = df.dropna(subset=['timestamp','product_id','channel','quantity','price_per_unit'])
    df = df[(df['quantity'] > 0) & (df['price_per_unit'] >= 0)]
    df['revenue'] = df['quantity'] * df['price_per_unit']
    df['date'] = pd.to_datetime(df['timestamp']).dt.date
    logging.info(f"Cleaned rows: {before} -> {len(df)}")
    return df

def aggregate_and_write(df, output_dir, engine=None, top_n=5):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if df.empty:
        logging.info("No data to process")
        return
    agg = df.groupby(['date','channel']).agg(total_sales=('quantity','sum'), total_revenue=('revenue','sum')).reset_index()
    for d in agg['date'].unique():
        day = agg[agg['date']==d]
        csv_path = output_dir / f"daily_report_{d}.csv"
        day.to_csv(csv_path, index=False)
        logging.info(f"Wrote {csv_path}")
    # top products
    prod = df.groupby(['date','product_id']).agg(total_quantity=('quantity','sum'), total_revenue=('revenue','sum')).reset_index()
    top = prod.sort_values(['date','total_quantity','total_revenue'], ascending=[True,False,False]).groupby('date').head(top_n)
    for d in top['date'].unique():
        csv_path = output_dir / f"top_products_{d}.csv"
        top[top['date']==d].to_csv(csv_path, index=False)
        logging.info(f"Wrote {csv_path}")
    # write to DB if engine provided (upsert simple implementation)
    if engine is not None:
        with engine.begin() as conn:
            for _, row in agg.iterrows():
                conn.execute(text(\"\"\"INSERT INTO daily_aggregates(date, channel, total_sales, total_revenue)
                    VALUES(:date, :channel, :total_sales, :total_revenue)
                    ON CONFLICT (date, channel) DO UPDATE SET total_sales = EXCLUDED.total_sales, total_revenue = EXCLUDED.total_revenue;
                \"\"\"), {"date": row['date'], "channel": row['channel'], "total_sales": int(row['total_sales']), "total_revenue": float(row['total_revenue'])})
            for _, row in top.iterrows():
                conn.execute(text(\"\"\"INSERT INTO top_products(date, product_id, total_quantity, total_revenue)
                    VALUES(:date, :product_id, :total_quantity, :total_revenue)
                    ON CONFLICT (date, product_id) DO UPDATE SET total_quantity = EXCLUDED.total_quantity, total_revenue = EXCLUDED.total_revenue;
                \"\"\"), {"date": row['date'], "product_id": row['product_id'], "total_quantity": int(row['total_quantity']), "total_revenue": float(row['total_revenue'])})
        logging.info("Upserted results into DB")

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

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--db-url', required=False)
    args = parser.parse_args()
    main(args.input, args.output, args.db_url)
