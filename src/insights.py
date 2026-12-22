"""Phase 6: turn the numbers into business findings and recommendations.

Every number in the text is calculated from the data passed in. The report
passes in all sales; the dashboard passes in the filtered sales, so its
insights change with the filters.
"""

import pandas as pd

from src import analysis
from src.analysis import divide


def money(value: float) -> str:
    """Short money format: £9.82M, £283.4K or £451."""
    if abs(value) >= 999_950:
        return f"£{value / 1e6:.2f}M"
    if abs(value) >= 1_000:
        return f"£{value / 1e3:.1f}K"
    return f"£{value:,.0f}"


def insight(topic: str, title: str, finding: str, action: str) -> dict[str, str]:
    """Package one insight."""
    return {"topic": topic, "title": title, "finding": finding, "action": action}


def product_insights(sales: pd.DataFrame) -> list[dict[str, str]]:
    products = analysis.product_table(sales)
    if len(products) < 10:
        return []
    best = products.iloc[0]
    most_units = products.loc[products["Units"].idxmax()]
    count_80 = int((products["CumulativeShare"] < 0.8).sum()) + 1
    return [
        insight(
            "Products",
            f"Best seller: {best['Product']}",
            f"It earned {money(best['Revenue'])} ({best['Share']:.1%} of product "
            f"revenue) across {best['Orders']:,} orders. By volume, the leader is "
            f"{most_units['Product']} with {most_units['Units']:,} units.",
            "Protect stock of the leading products first and feature them in "
            "campaigns. Offer matching items next to them to raise order value.",
        ),
        insight(
            "Products",
            f"{count_80:,} of {len(products):,} products make 80% of revenue",
            f"That is {count_80 / len(products):.0%} of the range. The other "
            f"{len(products) - count_80:,} products share the remaining 20%.",
            "Review the slowest products for bundling, clearance or removal. "
            "Check profit margins first, because this dataset has no cost data.",
        ),
    ]


def country_insights(sales: pd.DataFrame) -> list[dict[str, str]]:
    countries = analysis.country_table(sales)
    if len(countries) < 2:
        return []
    best = countries.iloc[0]
    others = countries.iloc[1:4]
    names = ", ".join(
        f"{row.Country} ({money(row.Revenue)})" for row in others.itertuples()
    )
    finding = (
        f"{best['Country']} brings in {money(best['Revenue'])}, or "
        f"{best['Share']:.1%} of revenue. Next: {names}."
    )
    second = countries.iloc[1]
    if second["AverageOrderValue"] > best["AverageOrderValue"]:
        finding += (
            f" Average order value: {second['Country']} "
            f"{money(second['AverageOrderValue'])}, {best['Country']} "
            f"{money(best['AverageOrderValue'])}."
        )
    finding += (
        f" {second['Country']} has only {second['Customers']:,} known "
        f"{'customer' if second['Customers'] == 1 else 'customers'}."
    )
    return [
        insight(
            "Markets",
            f"{best['Country']} is the core market",
            finding,
            "Depending on one market is a risk. Look for more wholesale buyers in "
            "the next-largest markets, starting with a small test campaign.",
        )
    ]


def time_insights(sales: pd.DataFrame) -> list[dict[str, str]]:
    results = []
    months = analysis.full_months(sales)
    if len(months) >= 3:
        best = months.loc[months["Revenue"].idxmax()]
        average = months["Revenue"].mean()
        results.append(
            insight(
                "Timing",
                f"{best['Month']:%B %Y} was the peak month",
                f"It earned {money(best['Revenue'])}, which is "
                f"{divide(best['Revenue'], average) - 1:.0%} above the average full "
                f"month ({money(average)}). The weakest full month was "
                f"{months.loc[months['Revenue'].idxmin(), 'Month']:%B %Y} at "
                f"{money(months['Revenue'].min())}.",
                "Build stock and staffing ahead of the peak, and start campaigns "
                "before it begins. One year of data cannot prove that the pattern "
                "repeats, so confirm it with another year.",
            )
        )

    weekdays = analysis.weekday_revenue(sales)
    trading = weekdays[weekdays["TradingDays"] > 0]
    if len(trading) >= 5:
        best = trading.loc[trading["RevenuePerDay"].idxmax()]
        weakest = trading.loc[trading["RevenuePerDay"].idxmin()]
        hours = analysis.hourly_revenue(sales)
        midday = hours[hours["Hour"].between(10, 15)]["Revenue"].sum()
        closed = weekdays.loc[weekdays["TradingDays"] == 0, "Weekday"].astype(str)
        note = f" There are no sales on {', '.join(closed)}." if len(closed) else ""
        results.append(
            insight(
                "Timing",
                f"{best['Weekday']} is the strongest day",
                f"An average {best['Weekday']} earns {money(best['RevenuePerDay'])}, "
                f"against {money(weakest['RevenuePerDay'])} on {weakest['Weekday']}. "
                f"Orders placed from 10:00 to 15:59 bring in "
                f"{divide(midday, sales['Revenue'].sum()):.0%} of revenue.{note}",
                "Send promotions in the morning on the stronger days, and plan "
                "order processing around the midday peak.",
            )
        )
    return results


def customer_insights(
    sales: pd.DataFrame, segments: pd.DataFrame
) -> list[dict[str, str]]:
    customers = analysis.customer_table(sales)
    if len(customers) < 20:
        return []
    results = [
        insight(
            "Customers",
            f"The top 10% of customers bring in {analysis.top_share(customers, 0.1):.0%}"
            " of known-customer revenue",
            f"Among {len(customers):,} known customers, the single largest spent "
            f"{money(customers['Revenue'].iloc[0])} "
            f"({customers['Share'].iloc[0]:.1%} of known-customer revenue).",
            "Give the largest accounts a named contact and watch their order "
            "dates, because losing a few of them would be costly.",
        )
    ]

    repeat = analysis.repeat_summary(customers)
    if repeat["repeat_customers"] and repeat["one_time_customers"]:
        two_orders = customers[customers["Orders"] == 2]["Revenue"].mean()
        gain = max(two_orders - repeat["one_time_average_spend"], 0)
        target = round(repeat["one_time_customers"] * 0.1)
        finding = (
            f"{repeat['repeat_rate']:.0%} of customers ordered more than once and "
            f"they bring in {repeat['repeat_revenue_share']:.0%} of known-customer "
            f"revenue. {repeat['one_time_customers']:,} customers ordered once."
        )
        action = "Follow up after the first order with a reason to come back."
        if pd.notna(two_orders) and target and gain:
            action += (
                f" As an illustration, if 10% of one-time customers ({target:,}) "
                "came to spend as much as two-order customers do, revenue would "
                f"rise by about {money(target * gain)}."
            )
        results.append(
            insight("Retention", "Repeat customers drive the business", finding, action)
        )

    labelled = customers.merge(segments[["CustomerID", "Segment"]], on="CustomerID")
    at_risk = labelled[labelled["Segment"] == "At Risk"]
    if len(at_risk):
        results.append(
            insight(
                "Retention",
                f"{len(at_risk):,} good customers are at risk",
                f"They spent {money(at_risk['Revenue'].sum())} "
                f"({divide(at_risk['Revenue'].sum(), customers['Revenue'].sum()):.1%} "
                "of known-customer revenue) but have not ordered recently.",
                "Contact these customers first, starting with the highest "
                "spenders. The list can be downloaded from Customer Analysis.",
            )
        )
    return results


def cancellation_insights(
    sales: pd.DataFrame, cancellations: pd.DataFrame
) -> list[dict[str, str]]:
    cancelled = cancellations["InvoiceNo"].nunique()
    if not cancelled:
        return []
    rate = divide(cancelled, cancelled + sales["InvoiceNo"].nunique())
    return [
        insight(
            "Operations",
            f"{rate:.0%} of invoices are cancellations or returns",
            f"{cancelled:,} cancellation invoices reversed "
            f"{money(cancellations['CancelledValue'].sum())} of products.",
            "Record a reason for each cancellation. Very large quantities could "
            "need a confirmation step, because keying errors are expensive.",
        )
    ]


def build_insights(
    sales: pd.DataFrame, cancellations: pd.DataFrame, segments: pd.DataFrame
) -> list[dict[str, str]]:
    """All insights the given data can support, most important topics first."""
    if sales.empty:
        return []
    return [
        *product_insights(sales),
        *country_insights(sales),
        *time_insights(sales),
        *customer_insights(sales, segments),
        *cancellation_insights(sales, cancellations),
    ]
