"""Page 4: who buys, how often, and which RFM segment they belong to."""

import pandas as pd
import streamlit as st

from dashboard import charts, ui
from src import analysis, rfm

view = ui.page_view()
segments = ui.load_segments()
customers = analysis.customer_table(view.sales).merge(
    segments.drop(columns=["Frequency", "Monetary"]), on="CustomerID"
)
if customers.empty:
    st.info("These sales have no customer IDs. Try a wider filter.")
    st.stop()

chosen = st.pills(
    "Customer segment",
    rfm.SEGMENTS,
    selection_mode="multi",
    key="segments",
    help="Choose one or more segments, or none to see everyone",
)
if chosen:
    customers = customers[customers["Segment"].isin(chosen)]
    if customers.empty:
        st.info("No customers in this segment match the filters.")
        st.stop()
    # Shares must add up to 100% of the customers now on screen.
    customers = analysis.add_shares(customers.reset_index(drop=True))

repeat = analysis.repeat_summary(customers)
ui.kpi_row(
    [
        ("Known customers", f"{len(customers):,}", "group", "Customers with an ID"),
        ("Repeat customers", f"{repeat['repeat_rate']:.0%}", "autorenew",
         f"They bring in {repeat['repeat_revenue_share']:.0%} of revenue"),
        ("Revenue per customer", f"£{customers['Revenue'].mean():,.0f}",
         "account_balance_wallet", f"Median £{customers['Revenue'].median():,.0f}"),
        ("Orders per customer", f"{customers['Orders'].mean():.1f}", "receipt_long",
         f"Median {customers['Orders'].median():.0f}"),
    ]
)  # fmt: skip

left, right = st.columns(2)
summary = rfm.segment_summary(customers)
ui.chart_card(
    "Customers by segment",
    "Segments use each customer's full history, whatever the date filter",
    charts.segment_donut(summary, height=340),
    alt="Share of customers in each RFM segment",
    place=left.card,
)
ui.chart_card(
    "What each segment is worth",
    "Compare how many customers a segment has with how much it spends",
    charts.segment_shares(summary),
    alt="Share of customers and share of revenue for each segment",
    table=summary,
    place=right.card,
)

with st.expander("What do the segments mean?", icon=":material/help:"):
    st.markdown(
        "Every customer gets a score from 1 to 5 for **recency** (days since the "
        "last order), **frequency** (number of orders) and **monetary** value "
        "(total spent)."
    )
    st.table(
        pd.DataFrame(
            {
                "Segment": rfm.SEGMENTS,
                "Meaning": [rfm.SEGMENT_MEANING[name] for name in rfm.SEGMENTS],
                "Suggested action": [rfm.SEGMENT_ACTION[name] for name in rfm.SEGMENTS],
            }
        ).set_index("Segment"),
        alt="Meaning of each customer segment",
    )

left, right = st.columns(2)
frequency = analysis.order_frequency(customers)
ui.chart_card(
    "Purchase frequency",
    "Number of customers by how many orders they placed",
    charts.columns(frequency, "Orders", "Customers", is_money=False),
    alt="Customers grouped by number of orders",
    table=frequency,
    place=left.card,
)
ui.chart_card(
    "Customer spending concentration",
    f"The top 10% of these customers bring in "
    f"{analysis.top_share(customers, 0.1):.0%} of their revenue",
    charts.concentration(customers, "customers"),
    alt="Cumulative revenue share from highest to lowest spending customer",
    place=right.card,
)

with st.card("Customer list", caption="Highest spending first") as card:
    columns = ["CustomerID", "Segment", "Revenue", "Share", "Orders",
               "AverageOrderValue", "FirstOrder", "LastOrder", "R", "F", "M"]  # fmt: skip
    card.header_extras.download_button(
        "Download list",
        data=lambda: customers[columns].to_csv(index=False).encode("utf-8-sig"),
        file_name="customer_segments.csv",
        mime="text/csv",
        icon=":material/download:",
    )
    ui.show_table(customers[columns], alt="Customers in the selection", height=360)

with st.card("Look up one customer", caption="See what a customer bought"):
    customer_id = st.selectbox(
        "Customer ID", customers["CustomerID"], index=None, placeholder="Choose an ID"
    )
    if customer_id:
        orders = view.sales[view.sales["CustomerID"] == int(customer_id)]
        details = customers.set_index("CustomerID").loc[customer_id]
        st.markdown(
            f"**{details['Segment']}** · £{details['Revenue']:,.0f} in "
            f"{details['Orders']:,} orders · last order in this selection: "
            f"{details['LastOrder']:%d %b %Y}"
        )
        ui.show_table(
            analysis.product_table(orders)[["Product", "Revenue", "Units", "Orders"]],
            alt=f"Products bought by customer {customer_id}",
            height=280,
        )
