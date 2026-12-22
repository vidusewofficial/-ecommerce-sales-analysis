"""Page 3: what sells and what does not."""

import streamlit as st

from dashboard import charts, ui
from src import analysis

view = ui.page_view()
products = analysis.product_table(view.sales)
units = products["Units"].sum()
products_for_80 = int((products["CumulativeShare"] < 0.8).sum()) + 1

ui.kpi_row(
    [
        ("Products sold", f"{len(products):,}", "category",
         "Different products with a sale"),
        ("Units sold", f"{units:,}", "package_2",
         ui.change_text(view, "units", "All products together")),
        ("Average price per unit",
         f"£{analysis.divide(products['Revenue'].sum(), units):,.2f}", "sell",
         "Revenue divided by units"),
        ("Products making 80%", f"{min(products_for_80, len(products)):,}", "stars",
         f"{products_for_80 / len(products):.0%} of products sold"),
    ]
)  # fmt: skip

left, right = st.columns(2)
ui.chart_card(
    "Top 10 by revenue",
    "The products that earn the most money",
    charts.ranked_bars(products.head(10), "Product", "Revenue"),
    alt=f"Top products by revenue, led by {products['Product'].iloc[0]}",
    place=left.card,
)
by_units = products.nlargest(10, "Units")
ui.chart_card(
    "Top 10 by quantity",
    "The products that sell the most units, often at low prices",
    charts.ranked_bars(by_units, "Product", "Units", is_money=False),
    alt=f"Top products by units, led by {by_units['Product'].iloc[0]}",
    place=right.card,
)

left, right = st.columns(2)
ui.chart_card(
    "Product revenue contribution",
    "A steep start means a few products earn most of the revenue",
    charts.concentration(products, "products"),
    alt="Cumulative revenue share from best to weakest product",
    place=left.card,
)
with right.card(
    "Lowest-performing products",
    caption="Lowest revenue among products with enough orders to judge",
):
    minimum = st.number_input(
        "Minimum number of orders",
        min_value=1,
        max_value=100,
        value=10,
        help="Hides products that were barely offered. Lower it to see all of them.",
    )
    weakest = products[products["Orders"] >= minimum].nsmallest(10, "Revenue")
    if weakest.empty:
        st.info("No product has that many orders. Try a lower minimum.")
    else:
        ui.show_table(
            weakest[["Product", "Revenue", "Units", "Orders"]],
            alt="Products with the lowest revenue",
        )

with st.card("All products", caption="Click a column header to sort"):
    ui.show_table(
        products[["Product", "Revenue", "Share", "Units", "Orders"]],
        alt="Every product in the current selection",
        height=360,
    )
