"""Page 5: where sales come from."""

import streamlit as st

from dashboard import charts, ui
from src import analysis

HOME = "United Kingdom"

view = ui.page_view()
countries = analysis.country_table(view.sales)
best = countries.iloc[0]
abroad = countries[countries["Country"] != HOME]

ui.kpi_row(
    [
        ("Markets", f"{len(countries):,}", "public", "Countries and regions sold to"),
        ("Top market", best["Country"], "trophy", f"{best['Share']:.1%} of revenue"),
        ("Revenue outside the UK", f"£{abroad['Revenue'].sum():,.0f}", "flight_takeoff",
         f"{abroad['Share'].sum():.1%} of revenue"),
        ("Orders outside the UK", f"{abroad['Orders'].sum():,}", "shopping_cart",
         f"{analysis.divide(abroad['Orders'].sum(), countries['Orders'].sum()):.1%}"
         " of orders"),
    ]
)  # fmt: skip

ui.chart_card(
    "Revenue around the world",
    "Each colour step means ten times more revenue, so small markets stay visible",
    charts.world_map(countries),
    alt=f"World map of revenue, highest in {best['Country']}",
)

include_home = st.toggle(
    "Include the United Kingdom in the charts below",
    value=abroad.empty,
    help="The UK is much larger than every other market and hides them",
)
shown = countries if include_home else abroad
if shown.empty:
    st.info("Only UK sales match these filters. Switch on the UK to see the charts.")
else:
    specs = [
        ("Revenue by country", "Revenue", True, "Top 10 markets by revenue"),
        ("Orders by country", "Orders", False, "Top 10 markets by number of orders"),
        ("Customers by country", "Customers", False, "Top 10 by known customers"),
    ]
    for column, (title, value, is_money, caption) in zip(
        st.columns(3), specs, strict=True
    ):
        table = shown.nlargest(10, value)
        ui.chart_card(
            title,
            caption,
            charts.ranked_bars(table, "Country", value, is_money=is_money),
            alt=f"{title}, led by {table['Country'].iloc[0]}",
            place=column.card,
        )

with st.card("All countries", caption="Click a column header to sort"):
    ui.show_table(
        countries[
            ["Country", "Revenue", "Share", "Orders", "Customers", "AverageOrderValue"]
        ],
        alt="Revenue, orders and customers for each country",
        height=360,
    )
