import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(42)

skus = [
    ("SKU-101", "Industrial Servo Motor", "Electronics", 14500, 19500, 12),
    ("SKU-102", "PLC Control Unit", "Electronics", 22000, 29000, 15),
    ("SKU-103", "Proximity Sensor Pack", "Electronics", 1800, 2600, 5),
    ("SKU-104", "Heavy Duty Conveyor Belt", "Mechanical", 8500, 12000, 10),
    ("SKU-105", "Hydraulic Valve Assembly", "Mechanical", 6200, 8900, 8),
    ("SKU-106", "Ball Bearing Set (50mm)", "Mechanical", 950, 1450, 4),
    ("SKU-107", "Corrugated Export Box XL", "Packaging", 120, 190, 3),
    ("SKU-108", "Stretch Wrap Pallet Film", "Packaging", 450, 680, 2),
    ("SKU-109", "Silica Gel Desiccant 1kg", "Packaging", 320, 500, 3),
    ("SKU-110", "Lithium Backup Battery", "Electronics", 5400, 7600, 9),
    ("SKU-111", "Stainless Steel Flange", "Mechanical", 2100, 3100, 6),
    ("SKU-112", "Barcode Thermal Labels", "Packaging", 280, 420, 2),
    ("SKU-113", "Variable Frequency Drive", "Electronics", 18500, 24800, 14),
    ("SKU-114", "Pneumatic Cylinder", "Mechanical", 4300, 6100, 7),
    ("SKU-115", "Wooden Euro Pallet", "Packaging", 850, 1250, 4),
    ("SKU-116", "Thermal Imaging Camera", "Electronics", 34000, 45000, 18),
    ("SKU-117", "Industrial Gearbox", "Mechanical", 16000, 21500, 14),
    ("SKU-118", "Anti-Static Bubble Roll", "Packaging", 600, 900, 3),
    ("SKU-119", "Smart Energy Meter", "Electronics", 3900, 5500, 6),
    ("SKU-120", "Pressure Gauge Digital", "Mechanical", 1500, 2250, 5),
]

warehouses = ["Mumbai_Port_WH", "Delhi_NCR_Hub", "Chennai_South_WH", "Ahmedabad_West_WH"]
start_date = datetime(2025, 1, 1)
days = 365

records = []
order_id = 10000

for day_offset in range(days):
    current_date = start_date + timedelta(days=day_offset)
    month = current_date.month
    seasonal_factor = 1.35 if month in [10, 11, 12] else (0.9 if month in [6, 7] else 1.0)
    
    for wh in warehouses:
        for sku_id, name, cat, unit_cost, sell_price, base_lead in skus:
            if np.random.rand() < 0.65:
                base_demand = 40 if cat == "Packaging" else (15 if cat == "Mechanical" else 6)
                daily_qty = max(1, int(np.random.normal(base_demand * seasonal_factor, base_demand * 0.35)))
                delay = np.random.choice([0, 1, 2, 5, 8], p=[0.55, 0.20, 0.12, 0.08, 0.05])
                actual_lead_time = base_lead + delay
                current_stock = int(daily_qty * np.random.uniform(3, 18))
                order_id += 1
                records.append([
                    f"ORD-{order_id}", current_date.strftime("%Y-%m-%d"), wh,
                    sku_id, name, cat, daily_qty, unit_cost, sell_price,
                    base_lead, actual_lead_time, current_stock
                ])

columns = [
    "Order_ID", "Order_Date", "Warehouse", "SKU_ID", "Product_Name",
    "Category", "Order_Qty", "Unit_Cost_INR", "Selling_Price_INR",
    "Expected_Lead_Days", "Actual_Lead_Days", "Current_Stock_Units"
]

df = pd.DataFrame(records, columns=columns)
df.to_csv("supply_chain_data.csv", index=False)
print(f"Dataset generated successfully: {len(df)} rows saved to supply_chain_data.csv")
