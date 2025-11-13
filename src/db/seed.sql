
INSERT INTO daily_aggregates (date, channel, total_sales, total_revenue) VALUES
('2025-09-12','web_app',3,1100.00),
('2025-09-12','mobile_app',2,300.00),
('2025-09-12','physical_store',8,1500.00)
ON CONFLICT (date, channel) DO UPDATE SET total_sales = EXCLUDED.total_sales, total_revenue = EXCLUDED.total_revenue;

INSERT INTO top_products (date, product_id, total_quantity, total_revenue) VALUES
('2025-09-12','P999',5,1000.00),
('2025-09-12','P789',5,750.00),
('2025-09-12','P123',2,1000.00),
('2025-09-12','P234',1,1000.00),
('2025-09-12','P456',1,300.00)
ON CONFLICT (date, product_id) DO UPDATE SET total_quantity = EXCLUDED.total_quantity, total_revenue = EXCLUDED.total_revenue;
