import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from scipy.stats import norm

st.set_page_config(page_title="Supply Chain Inventory & Demand Optimizer", layout="wide")

@st.cache_data
def load_data():
    df = pd.read_csv("supply_chain_data.csv")
    df["Order_Date"] = pd.to_datetime(df["Order_Date"])
    df["Revenue_INR"] = df["Order_Qty"] * df["Selling_Price_INR"]
    df["COGS_INR"] = df["Order_Qty"] * df["Unit_Cost_INR"]
    df["Lead_Delay"] = df["Actual_Lead_Days"] - df["Expected_Lead_Days"]
    return df

df = load_data()

st.sidebar.header("Manager Control Panel")
selected_wh = st.sidebar.selectbox("Select Warehouse Hub", ["All Warehouses"] + sorted(df["Warehouse"].unique().tolist()))

st.sidebar.subheader("What-If Risk Simulator")
service_level = st.sidebar.slider("Target Service Level (%)", min_value=85, max_value=99, value=95, step=1)
demand_surge_pct = st.sidebar.slider("Simulated Demand Surge (%)", min_value=-20, max_value=50, value=0, step=5)
extra_lead_days = st.sidebar.slider("Port / Supplier Delay (+Days)", min_value=0, max_value=15, value=0, step=1)

filtered_df = df if selected_wh == "All Warehouses" else df[df["Warehouse"] == selected_wh]
z_score = norm.ppf(service_level / 100.0)

sku_summary = filtered_df.groupby(["SKU_ID", "Product_Name", "Category"]).agg(
    Total_Qty=("Order_Qty", "sum"),
    Avg_Daily_Demand=("Order_Qty", "mean"),
    Demand_Std=("Order_Qty", "std"),
    Avg_Lead_Time=("Actual_Lead_Days", "mean"),
    Lead_Time_Std=("Actual_Lead_Days", "std"),
    Unit_Cost=("Unit_Cost_INR", "mean"),
    Total_Revenue=("Revenue_INR", "sum"),
    Current_Stock=("Current_Stock_Units", "last")
).reset_index()

sku_summary["Demand_Std"] = sku_summary["Demand_Std"].fillna(0)
sku_summary["Lead_Time_Std"] = sku_summary["Lead_Time_Std"].fillna(0)

sim_demand = sku_summary["Avg_Daily_Demand"] * (1 + demand_surge_pct / 100.0)
sim_lead = sku_summary["Avg_Lead_Time"] + extra_lead_days

sku_summary["Safety_Stock"] = np.ceil(
    z_score * np.sqrt(
        (sim_lead * (sku_summary["Demand_Std"] ** 2)) +
        ((sim_demand ** 2) * (sku_summary["Lead_Time_Std"] ** 2))
    )
)

sku_summary["Reorder_Point"] = np.ceil((sim_demand * sim_lead) + sku_summary["Safety_Stock"])
sku_summary["Safety_Stock_Capital_INR"] = sku_summary["Safety_Stock"] * sku_summary["Unit_Cost"]

def get_status(row):
    if row["Current_Stock"] < row["Safety_Stock"]:
        return "CRITICAL: Stockout Risk"
    elif row["Current_Stock"] <= row["Reorder_Point"]:
        return "REORDER NOW"
    elif row["Current_Stock"] > row["Reorder_Point"] * 2.2:
        return "OVERSTOCKED (Capital Blocked)"
    else:
        return "OPTIMAL"

sku_summary["Inventory_Status"] = sku_summary.apply(get_status, axis=1)

sku_summary = sku_summary.sort_values(by="Total_Revenue", ascending=False)
sku_summary["Cum_Rev_Pct"] = sku_summary["Total_Revenue"].cumsum() / sku_summary["Total_Revenue"].sum()
sku_summary["ABC"] = sku_summary["Cum_Rev_Pct"].apply(lambda x: "A" if x <= 0.70 else ("B" if x <= 0.90 else "C"))

sku_summary["CV"] = sku_summary["Demand_Std"] / sku_summary["Avg_Daily_Demand"]
sku_summary["XYZ"] = sku_summary["CV"].apply(lambda x: "X" if x <= 0.35 else ("Y" if x <= 0.60 else "Z"))
sku_summary["ABC_XYZ"] = sku_summary["ABC"] + "-" + sku_summary["XYZ"]

st.title("Supply Chain Inventory Optimization & Demand Simulator")
st.markdown(f"**Active Scope:** `{selected_wh}` | **Service Level Target:** `{service_level}%` | **Demand Shift:** `{demand_surge_pct:+d}%` | **Delay Buffer:** `+{extra_lead_days} days`")

col1, col2, col3, col4 = st.columns(4)
total_rev_cr = sku_summary["Total_Revenue"].sum() / 1e7
blocked_cap_lakhs = sku_summary["Safety_Stock_Capital_INR"].sum() / 1e5
critical_skus = (sku_summary["Inventory_Status"] == "CRITICAL: Stockout Risk").sum()
reorder_skus = (sku_summary["Inventory_Status"] == "REORDER NOW").sum()

col1.metric("Annualized Revenue", f"₹{total_rev_cr:.2f} Cr")
col2.metric("Required Safety Stock Capital", f"₹{blocked_cap_lakhs:.2f} L")
col3.metric("Critical Stockout SKUs", f"{critical_skus} SKUs", delta="Immediate Action" if critical_skus > 0 else "Safe", delta_color="inverse")
col4.metric("Trigger Reorder Now", f"{reorder_skus} SKUs")

st.divider()

c1, c2 = st.columns([1.2, 1])

with c1:
    st.subheader("ABC-XYZ Strategic Segmentation Matrix")
    matrix_df = sku_summary.groupby(["ABC", "XYZ"]).agg(
        SKU_Count=("SKU_ID", "count"),
        Revenue_Lakhs=("Total_Revenue", lambda x: round(x.sum() / 1e5, 1))
    ).reset_index()
    fig_matrix = px.density_heatmap(
        matrix_df, x="XYZ", y="ABC", z="Revenue_Lakhs",
        text_auto=True, color_continuous_scale="Blues",
        category_orders={"ABC": ["A", "B", "C"], "XYZ": ["X", "Y", "Z"]},
        labels={"Revenue_Lakhs": "Revenue (₹ Lakhs)"}
    )
    st.plotly_chart(fig_matrix, use_container_width=True)

with c2:
    st.subheader("Live Warehouse Stock Health")
    status_counts = sku_summary["Inventory_Status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Count"]
    fig_status = px.pie(
        status_counts, names="Status", values="Count", hole=0.45,
        color="Status",
        color_discrete_map={
            "CRITICAL: Stockout Risk": "#D9534F",
            "REORDER NOW": "#F0AD4E",
            "OPTIMAL": "#5CB85C",
            "OVERSTOCKED (Capital Blocked)": "#5BC0DE"
        }
    )
    st.plotly_chart(fig_status, use_container_width=True)

st.subheader("SKU Demand Trend & 30-Day Moving Forecast")
selected_sku = st.selectbox("Select SKU for Deep-Dive Forecasting", sku_summary["SKU_ID"] + " - " + sku_summary["Product_Name"])
sku_code = selected_sku.split(" - ")[0]

sku_ts = filtered_df[filtered_df["SKU_ID"] == sku_code].groupby("Order_Date")["Order_Qty"].sum().reset_index().sort_values("Order_Date")
sku_ts["Rolling_14D_Avg"] = sku_ts["Order_Qty"].rolling(window=14, min_periods=1).mean()

last_date = sku_ts["Order_Date"].max()
recent_avg = sku_ts["Rolling_14D_Avg"].iloc[-1] * (1 + demand_surge_pct / 100.0)
future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=30)
forecast_df = pd.DataFrame({"Order_Date": future_dates, "Forecast_Qty": recent_avg})

fig_ts = go.Figure()
fig_ts.add_trace(go.Scatter(x=sku_ts["Order_Date"], y=sku_ts["Order_Qty"], mode="lines", name="Daily Orders", line=dict(color="lightgray")))
fig_ts.add_trace(go.Scatter(x=sku_ts["Order_Date"], y=sku_ts["Rolling_14D_Avg"], mode="lines", name="14-Day Trend", line=dict(color="#1f77b4", width=2.5)))
fig_ts.add_trace(go.Scatter(x=forecast_df["Order_Date"], y=forecast_df["Forecast_Qty"], mode="lines", name="30-Day Forecast (Simulated)", line=dict(color="#ff7f0e", dash="dash", width=3)))
fig_ts.update_layout(xaxis_title="Date", yaxis_title="Order Quantity (Units)", height=350)
st.plotly_chart(fig_ts, use_container_width=True)

st.subheader("Manager Replenishment & Reorder Action Plan")
display_cols = [
    "SKU_ID", "Product_Name", "ABC_XYZ", "Current_Stock",
    "Safety_Stock", "Reorder_Point", "Safety_Stock_Capital_INR", "Inventory_Status"
]
formatted_table = sku_summary[display_cols].copy()
formatted_table["Safety_Stock_Capital_INR"] = formatted_table["Safety_Stock_Capital_INR"].map("₹{:,.0f}".format)
st.dataframe(formatted_table, use_container_width=True, hide_index=True)
