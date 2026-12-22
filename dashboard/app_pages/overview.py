"""Page 1: the main numbers and one chart for each topic."""

import streamlit as st

from dashboard import charts, ui
from src import analysis, rfm
from src.insights import build_insights, money

view = ui.page_view()
sales = view.sales
kpi = analysis.summary(sales)

ui.kpi_row(
    [
        ("Total revenue", f"£{kpi['revenue']:,.0f}", "payments",
         ui.change_text(view, "revenue", ui.date_range_text(sales))),
        ("Total orders", f"{kpi['orders']:,}", "shopping_cart",
         ui.change_text(view, "orders", f"{kpi['units']:,} units sold")),
        ("Known customers", f"{kpi['customers']:,}", "group",
         ui.change_text(view, "customers", "Sales with a customer ID")),
        ("Average order value", f"£{kpi['average_order_value']:,.0f}", "bar_chart",
         ui.change_text(view, "average_order_value",
                        f"£{kpi['revenue_per_customer']:,.0f} per known customer")),
    ]
)  # fmt: skip

left, right = st.columns([1.15, 1])
note = ui.partial_month_note(sales)
with left.card("Revenue trend", caption=f"Sales revenue over time.{note}") as card:
    period = card.header_extras.segmented_control(
        "Period",
        ["Monthly", "Daily", "Hourly"],
        default="Monthly",
        required=True,
        label_visibility="collapsed",
    )
    if period == "Monthly":
        fig = charts.trend(analysis.monthly_revenue(sales), "Month", "%B %Y", 350)
    elif period == "Daily":
        fig = charts.trend(analysis.daily_revenue(sales), "Date", "%d %b %Y", 350)
    else:
        fig = charts.columns(
            analysis.hourly_revenue(sales), "Hour", "Revenue", height=350
        )
    ui.show_chart(fig, alt=f"{period} revenue for the selected sales")

products = analysis.product_table(sales)
ui.chart_card(
    "Top 10 products by revenue",
    "The products that earn the most",
    charts.ranked_bars(products.head(10), "Product", "Revenue"),
    alt=f"Top products by revenue, led by {products['Product'].iloc[0]}",
    place=right.card,
)

map_column, segment_column, insight_column = st.columns([1.15, 1, 1])

countries = analysis.country_table(sales)
with map_column.card("Sales by country", caption="Brighter means more revenue"):
    ui.show_chart(
        charts.world_map(countries, height=230, show_scale=False),
        alt=f"World map of revenue, highest in {countries['Country'].iloc[0]}",
    )
    top = countries.head(4)
    lines = [f"| {row.Country} | {row.Share:.1%} |" for row in top.itertuples()]
    if len(countries) > 4:
        lines.append(f"| Other countries | {1 - top['Share'].sum():.1%} |")
    st.markdown("\n".join(["| Country | Share of revenue |", "|:--|--:|", *lines]))

customers = analysis.customer_table(sales).merge(
    ui.load_segments()[["CustomerID", "Segment", "Recency"]], on="CustomerID"
)
with segment_column.card(
    "Customer segments (RFM)", caption="Based on recency, frequency and spending"
):
    if customers.empty:
        st.caption("These sales have no customer IDs.")
    else:
        ui.show_chart(
            charts.segment_donut(rfm.segment_summary(customers), height=360),
            alt="Share of customers in each RFM segment",
        )

with insight_column.card("Key insights", caption="Calculated from the current filters"):
    for item in build_insights(sales, view.cancellations, ui.load_segments())[:6]:
        st.markdown(f":violet[:material/arrow_right:] {item['title']}")
    if st.button("View details", icon=":material/arrow_forward:", type="tertiary"):
        st.switch_page("app_pages/insights.py")
    st.caption(f"Total revenue in view: {money(kpi['revenue'])}")
