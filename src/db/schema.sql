
CREATE TABLE IF NOT EXISTS daily_aggregates (
  date DATE NOT NULL,
  channel VARCHAR(64) NOT NULL,
  total_sales BIGINT NOT NULL,
  total_revenue NUMERIC(18,2) NOT NULL,
  PRIMARY KEY (date, channel)
);

CREATE TABLE IF NOT EXISTS top_products (
  date DATE NOT NULL,
  product_id VARCHAR(128) NOT NULL,
  total_quantity BIGINT NOT NULL,
  total_revenue NUMERIC(18,2) NOT NULL,
  PRIMARY KEY (date, product_id)
);
