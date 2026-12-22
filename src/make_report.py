"""Phase 6: create the static charts and the business insights report.

Run from the project folder:
    python -m src.make_report

Creates PNG charts in reports/figures and reports/business_insights.md.
"""

import sys

import matplotlib

matplotlib.use("Agg")  # draw straight to files; no window is needed

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter

from src import analysis, rfm
from src.config import FIGURES_DIR, REPORTS_DIR, SALES_FILE
from src.data_cleaning import load_cancellations, load_sales
from src.insights import build_insights, money

PURPLE = "#7c3aed"
LIGHT_PURPLE = "#c4b5fd"
DARK_TEXT = "#1f1b3a"

MONEY_AXIS = FuncFormatter(lambda value, _: "£0" if value == 0 else money(value))


def save(fig: plt.Figure, name: str) -> None:
    """Save a chart in reports/figures and free its memory."""
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / f"{name}.png", dpi=150)
    plt.close(fig)


def bar_chart(table: pd.DataFrame, label: str, value: str, title: str, name: str):
    """Horizontal bars with the value written at the end of each bar."""
    fig, axis = plt.subplots(figsize=(10, 5.2))
    sns.barplot(table, x=value, y=label, color=PURPLE, width=0.65, ax=axis)
    is_money = value == "Revenue"
    axis.bar_label(
        axis.containers[0],
        labels=[money(v) if is_money else f"{v:,.0f}" for v in table[value]],
        padding=4,
    )
    axis.set(title=title, xlabel="", ylabel="", xticks=[])
    sns.despine(ax=axis, bottom=True)
    save(fig, name)


def make_figures(sales: pd.DataFrame, customers: pd.DataFrame) -> None:
    """Draw every static chart."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(
        style="white", rc={"text.color": DARK_TEXT, "axes.titleweight": "bold"}
    )

    monthly = analysis.monthly_revenue(sales)
    fig, axis = plt.subplots(figsize=(10, 4.8))
    axis.plot(monthly["Month"], monthly["Revenue"], color=PURPLE, lw=2, marker="o")
    axis.annotate(
        f"Data ends {sales['InvoiceDate'].max():%d %b}",
        (monthly["Month"].iloc[-1], monthly["Revenue"].iloc[-1]),
        xytext=(0, -18),
        textcoords="offset points",
        ha="center",
    )
    axis.set(title="Revenue peaked in the autumn", xlabel="", ylabel="")
    axis.set_ylim(0)
    axis.set_xticks(monthly["Month"], [f"{m:%b\n%Y}" for m in monthly["Month"]])
    axis.yaxis.set_major_formatter(MONEY_AXIS)
    axis.grid(axis="y", color="#e5e7eb")
    sns.despine(ax=axis, left=True)
    save(fig, "monthly_revenue")

    fig, axis = plt.subplots(figsize=(10, 4))
    sns.heatmap(
        analysis.weekday_hour_table(sales) / 1000,
        cmap=sns.light_palette(PURPLE, as_cmap=True),
        linewidths=1.5,
        cbar_kws={"label": "Revenue (£ thousand)"},
        ax=axis,
    )
    axis.set(title="Sales by weekday and hour", ylabel="", xlabel="Hour of day")
    save(fig, "weekday_hour_heatmap")

    products = analysis.product_table(sales)
    bar_chart(
        products.head(10), "Product", "Revenue",
        "Top 10 products by revenue", "top_products_revenue",
    )  # fmt: skip
    bar_chart(
        products.nlargest(10, "Units"), "Product", "Units",
        "Top 10 products by units sold", "top_products_units",
    )  # fmt: skip
    # The UK is left out here because it would hide every other country.
    abroad = analysis.country_table(sales).query("Country != 'United Kingdom'")
    bar_chart(
        abroad.head(10), "Country", "Revenue",
        "Top 10 markets outside the UK", "top_countries",
    )  # fmt: skip

    segments = rfm.segment_summary(customers)
    long = segments.melt(
        "Segment", ["CustomerShare", "RevenueShare"], var_name="Measure"
    ).replace({"CustomerShare": "Customers", "RevenueShare": "Revenue"})
    fig, axis = plt.subplots(figsize=(10, 4.8))
    sns.barplot(
        long, x="Segment", y="value", hue="Measure",
        palette=[LIGHT_PURPLE, PURPLE], ax=axis,
    )  # fmt: skip
    for bars in axis.containers:
        axis.bar_label(bars, fmt=lambda v: f"{v:.0%}", padding=3)
    axis.set(title="Share of customers and revenue by segment", xlabel="", ylabel="")
    axis.set_yticks([])
    axis.legend(title="")
    sns.despine(ax=axis, left=True)
    save(fig, "customer_segments")

    fig, axis = plt.subplots(figsize=(10, 4.8))
    position = (customers.index + 1) / len(customers)
    axis.plot(position, customers["CumulativeShare"], color=PURPLE, lw=2)
    top_ten = analysis.top_share(customers, 0.1)
    axis.plot(0.1, top_ten, "o", color=PURPLE)
    axis.annotate(
        f"Top 10% of customers: {top_ten:.0%} of revenue",
        (0.1, top_ten),
        xytext=(12, -8),
        textcoords="offset points",
    )
    percent = FuncFormatter(lambda value, _: f"{value:.0%}")
    axis.xaxis.set_major_formatter(percent)
    axis.yaxis.set_major_formatter(percent)
    axis.set(
        title="Revenue is concentrated in few customers",
        xlabel="Customers, from highest to lowest spending",
        ylabel="Cumulative share of revenue",
        xlim=(0, 1),
        ylim=(0, 1.02),
    )
    axis.grid(color="#e5e7eb")
    sns.despine(ax=axis)
    save(fig, "customer_concentration")


def table_lines(header: list[str], rows: list[list[str]]) -> list[str]:
    """Format a Markdown table."""
    lines = [header, ["---"] * len(header), *rows]
    return ["| " + " | ".join(line) + " |" for line in lines]


def make_report(
    sales: pd.DataFrame,
    cancellations: pd.DataFrame,
    segments: pd.DataFrame,
    customers: pd.DataFrame,
) -> str:
    """Write the report text."""
    kpi = analysis.summary(sales)
    start, end = sales["InvoiceDate"].min(), sales["InvoiceDate"].max()
    lines = [
        "# Business insights report",
        "",
        f"Online Retail sales, {start:%d %B %Y} to {end:%d %B %Y}. This file is "
        "generated by `python -m src.make_report`, so every number comes from the "
        "data.",
        "",
        "## Headline numbers",
        "",
        *table_lines(
            ["Metric", "Value"],
            [
                ["Product revenue", f"£{kpi['revenue']:,.0f}"],
                ["Orders", f"{kpi['orders']:,}"],
                ["Units sold", f"{kpi['units']:,}"],
                ["Known customers", f"{kpi['customers']:,}"],
                ["Average order value", f"£{kpi['average_order_value']:,.2f}"],
                [
                    "Average revenue per known customer",
                    f"£{kpi['revenue_per_customer']:,.2f}",
                ],
            ],
        ),
        "",
        "![Monthly revenue](figures/monthly_revenue.png)",
        "",
        "## Findings and recommendations",
        "",
    ]
    for item in build_insights(sales, cancellations, segments):
        lines += [
            f"### {item['title']}",
            "",
            item["finding"],
            "",
            f"**Recommendation:** {item['action']}",
            "",
        ]

    lines += ["## Customer segments", ""]
    lines += table_lines(
        ["Segment", "Customers", "Share of customers", "Share of revenue",
         "Average spend", "Suggested action"],
        [
            [
                row.Segment,
                f"{row.Customers:,}",
                f"{row.CustomerShare:.1%}",
                f"{row.RevenueShare:.1%}",
                f"£{row.AverageSpend:,.0f}",
                rfm.SEGMENT_ACTION[row.Segment],
            ]
            for row in rfm.segment_summary(customers).itertuples()
        ],
    )  # fmt: skip
    no_id = sales.loc[sales["CustomerID"].isna(), "Revenue"].sum()
    lines += [
        "",
        "![Customer segments](figures/customer_segments.png)",
        "",
        "![Customer concentration](figures/customer_concentration.png)",
        "",
        "## Products and markets",
        "",
        "![Top products](figures/top_products_revenue.png)",
        "",
        "![Top products by units](figures/top_products_units.png)",
        "",
        "![Top markets](figures/top_countries.png)",
        "",
        "## Timing",
        "",
        "![Weekday and hour](figures/weekday_hour_heatmap.png)",
        "",
        "## Read these numbers with care",
        "",
        f"- Sales without a customer ID ({money(no_id)}, "
        f"{no_id / kpi['revenue']:.1%} of revenue) count towards revenue but not "
        "towards customer metrics.",
        f"- {end:%B %Y} stops on day {end.day}, so it is left out of month "
        "comparisons.",
        "- The dataset has no costs, so these are revenue findings, not profit.",
        "- Sales cancelled in full are removed. Partial returns are not deducted.",
        "- Recommendations are ideas to test; this data cannot prove their effect.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    if not SALES_FILE.exists():
        sys.exit("Clean data not found. First run: python -m src.data_cleaning")
    sales, cancellations = load_sales(), load_cancellations()
    segments = rfm.rfm_table(sales)
    customers = analysis.customer_table(sales).merge(
        segments[["CustomerID", "Recency", "Segment"]], on="CustomerID"
    )

    make_figures(sales, customers)
    report = make_report(sales, cancellations, segments, customers)
    (REPORTS_DIR / "business_insights.md").write_text(report, encoding="utf-8")
    print(f"Charts saved: {len(list(FIGURES_DIR.glob('*.png')))} in reports/figures")
    print("Report saved: reports/business_insights.md")


if __name__ == "__main__":
    main()
