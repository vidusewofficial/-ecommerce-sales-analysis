"""Phase 4: RFM customer segmentation.

RFM describes each customer with three numbers:
    Recency    days since the last order       (lower is better)
    Frequency  number of different orders      (higher is better)
    Monetary   total amount spent              (higher is better)

Each number becomes a score from 1 (weakest) to 5 (strongest), and simple
rules turn the scores into named segments.
"""

import numpy as np
import pandas as pd

from src.analysis import customer_table, divide

# Segment order is fixed so charts always use the same colour for a segment.
SEGMENTS = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "At Risk",
    "Hibernating",
]

SEGMENT_MEANING = {
    "Champions": "Bought recently, buy often and spend the most",
    "Loyal Customers": "Active, with above-average orders and spending",
    "Potential Loyalists": "Bought recently, but few or small orders so far",
    "At Risk": "Were good customers but have not ordered lately",
    "Hibernating": "Low activity and no recent orders",
}

SEGMENT_ACTION = {
    "Champions": "Reward them with early access and loyalty benefits",
    "Loyal Customers": "Recommend related products and volume offers",
    "Potential Loyalists": "Encourage the next order with a time-limited offer",
    "At Risk": "Contact them now with a personal win-back offer",
    "Hibernating": "Use low-cost email only; do not overspend here",
}


def score(values: pd.Series) -> pd.Series:
    """Turn values into scores from 1 to 5, where higher values score higher.

    rank(pct=True) gives each customer's position from 0 to 1. Multiplying by 5
    and rounding up splits them into five groups. Customers with equal values
    always get the same score, so the groups are not exactly equal in size.
    """
    return np.ceil(values.rank(pct=True) * 5).astype("int64")


def assign_segments(recency: pd.Series, value: pd.Series) -> np.ndarray:
    """Name a segment from the R score and the average of the F and M scores."""
    return np.select(
        [
            (recency >= 4) & (value >= 4),
            (recency >= 3) & (value >= 3),
            recency >= 3,
            value >= 3,
        ],
        SEGMENTS[:4],
        default=SEGMENTS[4],
    )


def rfm_table(sales: pd.DataFrame) -> pd.DataFrame:
    """Calculate RFM values, scores and segments for every known customer."""
    table = customer_table(sales)
    # "Today" is the day after the last sale, so the newest customer has R = 1.
    snapshot = sales["InvoiceDate"].max().normalize() + pd.Timedelta(days=1)
    table["Recency"] = (snapshot - table["LastOrder"].dt.normalize()).dt.days
    table["Frequency"] = table["Orders"]
    table["Monetary"] = table["Revenue"]

    table["R"] = score(-table["Recency"])  # minus: fewer days is better
    table["F"] = score(table["Frequency"])
    table["M"] = score(table["Monetary"])
    table["Segment"] = assign_segments(table["R"], (table["F"] + table["M"]) / 2)
    return table[
        ["CustomerID", "Recency", "Frequency", "Monetary", "R", "F", "M", "Segment"]
    ]


def segment_summary(customers: pd.DataFrame) -> pd.DataFrame:
    """Size and value of each segment. Needs Segment, Revenue and Orders."""
    result = (
        customers.groupby("Segment")
        .agg(
            Customers=("CustomerID", "size"),
            Revenue=("Revenue", "sum"),
            AverageOrders=("Orders", "mean"),
            AverageSpend=("Revenue", "mean"),
            MedianRecency=("Recency", "median"),
        )
        .reindex(SEGMENTS)
        .dropna(subset=["Customers"])
        .reset_index()
    )
    result["CustomerShare"] = result["Customers"] / max(len(customers), 1)
    total = customers["Revenue"].sum()
    result["RevenueShare"] = [divide(value, total) for value in result["Revenue"]]
    return result
