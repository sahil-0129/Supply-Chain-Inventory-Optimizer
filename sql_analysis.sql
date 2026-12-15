CREATE TABLE supply_chain_orders (
    order_id VARCHAR(20) PRIMARY KEY,
    order_date DATE,
    warehouse VARCHAR(50),
    sku_id VARCHAR(20),
    product_name VARCHAR(100),
    category VARCHAR(50),
    order_qty INT,
    unit_cost_inr NUMERIC(10, 2),
    selling_price_inr NUMERIC(10, 2),
    expected_lead_days INT,
    actual_lead_days INT,
    current_stock_units INT
);

WITH sku_metrics AS (
    SELECT 
        warehouse, sku_id, product_name, category,
        SUM(order_qty) AS total_units_sold,
        ROUND(AVG(order_qty), 2) AS avg_daily_demand,
        ROUND(STDDEV(order_qty), 2) AS demand_std_dev,
        ROUND(AVG(actual_lead_days), 2) AS avg_lead_time,
        ROUND(STDDEV(actual_lead_days), 2) AS lead_time_std_dev,
        SUM(order_qty * selling_price_inr) AS total_revenue_inr
    FROM supply_chain_orders
    GROUP BY warehouse, sku_id, product_name, category
),
ranked_skus AS (
    SELECT *,
        SUM(total_revenue_inr) OVER (PARTITION BY warehouse ORDER BY total_revenue_inr DESC) 
            / SUM(total_revenue_inr) OVER (PARTITION BY warehouse) AS cumulative_rev_pct,
        (demand_std_dev / NULLIF(avg_daily_demand, 0)) AS coeff_of_variation
    FROM sku_metrics
)
SELECT 
    warehouse, sku_id, product_name, total_revenue_inr,
    CASE WHEN cumulative_rev_pct <= 0.70 THEN 'A' WHEN cumulative_rev_pct <= 0.90 THEN 'B' ELSE 'C' END AS abc_class,
    CASE WHEN coeff_of_variation <= 0.35 THEN 'X' WHEN coeff_of_variation <= 0.65 THEN 'Y' ELSE 'Z' END AS xyz_class,
    avg_daily_demand, avg_lead_time
FROM ranked_skus
ORDER BY warehouse, total_revenue_inr DESC;
