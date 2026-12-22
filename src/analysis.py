"""Phase 3: reusable sales calculations.

Every function takes the cleaned sales table (or a filtered part of it) and
returns numbers or a small table. The notebook, the report and the dashboard
all call these functions, so the same metric is always calculated the same way.
"""

import pandas as pd

from src.config import WEEKDAYS


def divide(top: float, bottom: float) -> float:
    """Divide safely: return 0 instead of crashing when there is no data."""
    return float(top / bottom) if bottom else 0.0


# --- A. Overall sales -------------------------------------------------------


def summary(sales: pd.DataFrame) -> dict[str, float]:
    """The headline KPIs.

    Revenue per customer uses only sales with a known customer. Including
    anonymous sales would add money to the top of the fraction without adding
    people to the bottom, which would overstate the result.
    """
    known = sales[sales["CustomerID"].notna()]
    revenue = sales["Revenue"].sum()
    orders = sales["InvoiceNo"].nunique()
    customers = known["CustomerID"].nunique()
    return {
        "revenue": float(revenue),
        "orders": orders,
        "units": int(sales["Quantity"].sum()),
        "customers": customers,
        "average_order_value": divide(revenue, orders),
        "revenue_per_customer": divide(known["Revenue"].sum(), customers),
    }


# --- B. Time ----------------------------------------------------------------


def monthly_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    """Revenue and orders per calendar month."""
    return (
        sales.groupby(pd.Grouper(key="InvoiceDate", freq="MS"))
        .agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"))
        .rename_axis("Month")
        .reset_index()
    )


def daily_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    """Revenue per day, with a 7-day average that smooths the weekly pattern.

    Days without sales count as zero, so the average covers a full week.
    """
    daily = (
        sales.groupby(pd.Grouper(key="InvoiceDate", freq="D"))["Revenue"]
        .sum()
        .rename_axis("Date")
        .reset_index()
    )
    daily["SevenDayAverage"] = daily["Revenue"].rolling(7).mean()
    return daily


def weekday_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    """Total revenue, and average revenue per trading day, for each weekday."""
    result = (
        sales.assign(Date=sales["InvoiceDate"].dt.date)
        .groupby("Weekday", observed=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            TradingDays=("Date", "nunique"),
        )
        .reindex(WEEKDAYS)
    )
    result["RevenuePerDay"] = (
        result["Revenue"] / result["TradingDays"].where(result["TradingDays"] > 0)
    ).fillna(0)
    return result.reset_index()


def hourly_revenue(sales: pd.DataFrame) -> pd.DataFrame:
    """Revenue and orders for each hour of the day."""
    return (
        sales.groupby("Hour")
        .agg(Revenue=("Revenue", "sum"), Orders=("InvoiceNo", "nunique"))
        .reset_index()
    )


def weekday_hour_table(sales: pd.DataFrame) -> pd.DataFrame:
    """Revenue for each weekday (rows) and hour (columns), for a heatmap."""
    table = sales.pivot_table(
        index="Weekday",
        columns="Hour",
        values="Revenue",
        aggfunc="sum",
        observed=True,
        fill_value=0,
    )
    return table.reindex([day for day in WEEKDAYS if day in table.index])


def full_months(sales: pd.DataFrame) -> pd.DataFrame:
    """Monthly revenue for months the sales cover from start to finish.

    December 2011 stops on the 9th. Comparing 9 days with a whole month would
    look like a collapse in sales, so incomplete months are left out. A month
    may start or end up to 3 days short because of weekends and holidays.
    """
    monthly = monthly_revenue(sales)
    if monthly.empty:
        return monthly
    first, last = sales["InvoiceDate"].min(), sales["InvoiceDate"].max()
    grace = pd.Timedelta(days=3)
    month_end = monthly["Month"] + pd.offsets.MonthEnd(0)
    complete = (monthly["Month"] + grace >= first.normalize()) & (
        month_end - grace <= last.normalize()
    )
    return monthly[complete].reset_index(drop=True)


# --- C. Products ------------------------------------------------------------


def product_table(sales: pd.DataFrame) -> pd.DataFrame:
    """One row per product, highest revenue first."""
    products = (
        sales.groupby("Description", observed=True)
        .agg(
            Revenue=("Revenue", "sum"),
            Units=("Quantity", "sum"),
            Orders=("InvoiceNo", "nunique"),
        )
        .rename_axis("Product")
        .reset_index()
        .sort_values("Revenue", ascending=False, ignore_index=True)
    )
    products["Product"] = products["Product"].astype(str)
    return add_shares(products)


def add_shares(table: pd.DataFrame) -> pd.DataFrame:
    """Add each row's revenue share and the running total of those shares.

    The table must already be sorted from highest to lowest revenue.
    """
    total = table["Revenue"].sum()
    share = table["Revenue"] / total if total else table["Revenue"] * 0.0
    return table.assign(Share=share, CumulativeShare=share.cumsum())


# --- D. Geography -----------------------------------------------------------


def country_table(sales: pd.DataFrame) -> pd.DataFrame:
    """One row per country, highest revenue first."""
    countries = (
        sales.groupby("Country", observed=True)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Customers=("CustomerID", "nunique"),
        )
        .reset_index()
        .sort_values("Revenue", ascending=False, ignore_index=True)
    )
    countries["Country"] = countries["Country"].astype(str)
    countries["AverageOrderValue"] = countries["Revenue"] / countries["Orders"]
    return add_shares(countries)


# --- E. Customers -----------------------------------------------------------


def customer_table(sales: pd.DataFrame) -> pd.DataFrame:
    """One row per known customer, highest revenue first."""
    known = sales[sales["CustomerID"].notna()]
    customers = (
        known.groupby("CustomerID")
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Units=("Quantity", "sum"),
            FirstOrder=("InvoiceDate", "min"),
            LastOrder=("InvoiceDate", "max"),
        )
        .reset_index()
        .sort_values("Revenue", ascending=False, ignore_index=True)
    )
    customers["CustomerID"] = customers["CustomerID"].astype("int64").astype(str)
    customers["AverageOrderValue"] = customers["Revenue"] / customers["Orders"]
    return add_shares(customers)


def repeat_summary(customers: pd.DataFrame) -> dict[str, float]:
    """How many customers bought more than once, and what they are worth."""
    repeat = customers[customers["Orders"] > 1]
    once = customers[customers["Orders"] == 1]
    return {
        "repeat_customers": len(repeat),
        "one_time_customers": len(once),
        "repeat_rate": divide(len(repeat), len(customers)),
        "repeat_revenue_share": divide(
            repeat["Revenue"].sum(), customers["Revenue"].sum()
        ),
        "repeat_average_spend": divide(repeat["Revenue"].sum(), len(repeat)),
        "one_time_average_spend": divide(once["Revenue"].sum(), len(once)),
    }


def order_frequency(customers: pd.DataFrame) -> pd.DataFrame:
    """Number of customers in each order-count group."""
    labels = ["1", "2", "3-5", "6-10", "11-20", "21+"]
    groups = pd.cut(
        customers["Orders"], [0, 1, 2, 5, 10, 20, float("inf")], labels=labels
    )
    return (
        groups.value_counts()
        .reindex(labels)
        .rename_axis("Orders")
        .reset_index(name="Customers")
    )


def top_share(table: pd.DataFrame, fraction: float) -> float:
    """Revenue share of the top part of a table (0.1 means the top 10%)."""
    if table.empty:
        return 0.0
    count = max(1, round(len(table) * fraction))
    return divide(table["Revenue"].head(count).sum(), table["Revenue"].sum())
