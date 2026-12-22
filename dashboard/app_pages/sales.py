"""Page 2: when customers buy."""

import streamlit as st

from dashboard import charts, ui
from src import analysis

view = ui.page_view()
sales = view.sales
kpi = analysis.summary(sales)
trading_days = sales["InvoiceDate"].dt.date.nunique()

ui.kpi_row(
    [
        ("Total revenue", f"£{kpi['revenue']:,.0f}", "payments",
         ui.change_text(view, "revenue", ui.date_range_text(sales))),
        ("Total orders", f"{kpi['orders']:,}", "shopping_cart",
         ui.change_text(view, "orders", f"{kpi['orders'] / trading_days:,.0f} per trading day")),
        ("Units sold", f"{kpi['units']:,}", "package_2",
         ui.change_text(view, "units", f"{kpi['units'] / kpi['orders']:,.0f} per order")),
        ("Average order value", f"£{kpi['average_order_value']:,.0f}", "bar_chart",
         ui.change_text(view, "average_order_value", "Revenue divided by orders")),
    ]
)  # fmt: skip

left, right = st.columns(2)
monthly = analysis.monthly_revenue(sales)
ui.chart_card(
    "Monthly revenue",
    f"Total revenue in each month.{ui.partial_month_note(sales)}",
    charts.trend(monthly, "Month", "%B %Y"),
    alt="Revenue for each month",
    table=monthly,
    place=left.card,
)

full_months = analysis.full_months(sales)
with right.card(
    "Seasonal pattern",
    caption="Each full month against the average month (incomplete months left out)",
):
    if len(full_months) >= 3:
        ui.show_chart(
            charts.against_average(full_months),
            alt="Months above and below average revenue",
        )
        with st.expander("See the numbers"):
            ui.show_table(full_months, alt="Revenue for each full month")
    else:
        st.info("Select at least three full months to compare seasons.")

daily = analysis.daily_revenue(sales)
ui.chart_card(
    "Daily revenue",
    "The 7-day average smooths out the weekly rhythm so the trend is easier to see",
    charts.daily_with_average(daily),
    alt="Daily revenue with its 7-day average",
    table=daily,
)

left, right = st.columns(2)
weekdays = analysis.weekday_revenue(sales)
ui.chart_card(
    "Weekday performance",
    "Average revenue per trading day, so every weekday is compared fairly",
    charts.columns(weekdays, "Weekday", "RevenuePerDay"),
    alt="Average revenue per trading day for each weekday",
    table=weekdays,
    place=left.card,
)
hourly = analysis.hourly_revenue(sales)
ui.chart_card(
    "Hourly sales",
    "Total revenue by the hour the order was placed",
    charts.columns(hourly, "Hour", "Revenue"),
    alt="Revenue for each hour of the day",
    table=hourly,
    place=right.card,
)

ui.chart_card(
    "Busiest times of the week",
    "Brighter cells earned more. Use this to time promotions and staffing",
    charts.heatmap(analysis.weekday_hour_table(sales)),
    alt="Revenue by weekday and hour",
)
