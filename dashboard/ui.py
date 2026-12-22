"""Shared dashboard parts: data loading, filters, KPI cards and chart cards."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import analysis, rfm
from src.data_cleaning import load_cancellations, load_sales

# Two shades per card, dark enough for white text to stay readable.
CARD_COLOURS = [
    ("#6d3df0", "#3b1d8f"),
    ("#0b6bcb", "#0a3b80"),
    ("#047857", "#064e3b"),
    ("#b45309", "#713004"),
]


@dataclass
class View:
    """Everything a page needs, already filtered."""

    sales: pd.DataFrame
    cancellations: pd.DataFrame
    previous: pd.DataFrame | None  # the equally long period just before
    period_days: int


# cache_resource keeps one shared copy in memory for all visitors. That is safe
# because no page ever changes these tables; filters always create new ones.
@st.cache_resource(show_spinner="Loading sales data...")
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    return load_sales(), load_cancellations()


@st.cache_resource(show_spinner=False)
def load_segments() -> pd.DataFrame:
    """RFM segments, always based on each customer's full history.

    If the segments were recalculated for every filter, a customer could be a
    "Champion" in one view and "At Risk" in the next, which would be confusing.
    """
    return rfm.rfm_table(load_data()[0])


@st.cache_resource(show_spinner=False)
def product_options() -> list[str]:
    return sorted(load_data()[0]["Description"].cat.categories)


@st.cache_resource(show_spinner=False)
def country_options() -> list[str]:
    return sorted(load_data()[0]["Country"].cat.categories)


def apply_filters(
    data: pd.DataFrame,
    start: date,
    end: date,
    countries: list[str],
    products: list[str],
) -> pd.DataFrame:
    """Keep matching rows. An empty country or product list means "all"."""
    after_end = pd.Timestamp(end) + pd.Timedelta(days=1)
    keep = (data["InvoiceDate"] >= pd.Timestamp(start)) & (
        data["InvoiceDate"] < after_end
    )
    if countries:
        keep &= data["Country"].isin(countries)
    if products:
        keep &= data["Description"].isin(products)
    return data[keep]


def filter_bar() -> None:
    """Draw the filters. Streamlit stores each choice under its key."""
    sales, _ = load_data()
    first, last = sales["InvoiceDate"].min().date(), sales["InvoiceDate"].max().date()
    dates, country, product, download = st.columns(
        [1.5, 1.4, 1.8, 0.9], vertical_alignment="bottom"
    )
    dates.date_input(
        "Date range",
        value=(first, last),
        min_value=first,
        max_value=last,
        format="DD/MM/YYYY",
        key="dates",
        quick_select_options=False,  # presets such as "last week" have no data
    )
    country.multiselect(
        "Country", country_options(), placeholder="All countries", key="countries"
    )
    product.multiselect(
        "Product", product_options(), placeholder="All products", key="products"
    )
    view = current_view()
    # Passing a function means the file is only built when someone clicks.
    download.download_button(
        "Download",
        data=lambda: view.sales.to_csv(index=False).encode("utf-8-sig"),
        file_name="filtered_sales.csv",
        mime="text/csv",
        icon=":material/download:",
        type="primary",
        width="stretch",
        help="Download the filtered sales as a CSV file",
        disabled=view.sales.empty,
    )


def current_view() -> View:
    """Read the filter choices and return the matching data."""
    sales, cancellations = load_data()
    first, last = sales["InvoiceDate"].min().date(), sales["InvoiceDate"].max().date()

    # While someone is picking a range, only the first date is known.
    chosen = st.session_state.get("dates") or (first, last)
    start, end = chosen if len(chosen) == 2 else (chosen[0], last)
    choices = (
        st.session_state.get("countries", []),
        st.session_state.get("products", []),
    )

    days = (end - start).days + 1
    previous_start = start - pd.Timedelta(days=days)
    previous = None
    if previous_start >= first:
        previous = apply_filters(
            sales, previous_start, start - pd.Timedelta(days=1), *choices
        )
    return View(
        sales=apply_filters(sales, start, end, *choices),
        cancellations=apply_filters(cancellations, start, end, *choices),
        previous=previous,
        period_days=days,
    )


def page_view() -> View:
    """Get the data for a page, or show a message if nothing matches."""
    view = current_view()
    if view.sales.empty:
        st.info(
            "Try a longer date range, or remove a country or product.",
            title="No sales match these filters",
            icon=":material/filter_alt_off:",
        )
        st.stop()
    if st.session_state.get("products"):
        st.caption(
            ":material/info: A product filter is active, so revenue and order value "
            "count only the selected products, not the whole basket."
        )
    return view


def change_text(view: View, metric: str, otherwise: str) -> str:
    """Describe the change since the previous period.

    With the full date range there is no earlier data, so the card shows the
    "otherwise" text instead.
    """
    if view.previous is None:
        return otherwise
    before = analysis.summary(view.previous)[metric]
    if not before:
        return "No sales in the previous period"
    change = analysis.summary(view.sales)[metric] / before - 1
    arrow = "▲" if change > 0 else "▼" if change < 0 else "■"
    return f"{arrow} {change:+.1%} vs previous {view.period_days} days"


def kpi_row(cards: list[tuple[str, str, str, str]]) -> None:
    """Draw up to four coloured cards: (label, value, icon, note)."""
    rules = []
    for number, (column, card) in enumerate(
        zip(st.columns(len(cards)), cards, strict=True)
    ):
        label, value, icon, note = card
        light, dark = CARD_COLOURS[number]
        rules.append(
            f".st-key-kpi_{number} {{background: linear-gradient(135deg, {light}, "
            f"{dark}); border-radius: 14px; padding: 1rem 1.2rem;}}"
        )
        with column.container(key=f"kpi_{number}", gap="xsmall", height="stretch"):
            st.metric(label, value, icon=f":material/{icon}:")
            st.markdown(f":small[{note}]")
    st.html(f"<style>{''.join(rules)}</style>")


def show_chart(fig: go.Figure, alt: str) -> None:
    """Show a Plotly figure without the toolbar that covers small charts."""
    st.plotly_chart(fig, config={"displayModeBar": False}, alt=alt)


def chart_card(
    title: str,
    caption: str,
    fig: go.Figure,
    alt: str,
    table: pd.DataFrame | None = None,
    place: Callable = st.card,
) -> None:
    """A titled card with a chart and, optionally, the numbers behind it."""
    with place(title, caption=caption):
        show_chart(fig, alt)
        if table is not None:
            with st.expander("See the numbers"):
                show_table(table, alt=f"Data table for {title}")


def show_table(table: pd.DataFrame, alt: str, height: int | str = "auto") -> None:
    """Show a table with friendly number formats chosen by column name."""
    pounds = st.column_config.NumberColumn(format="£%,.0f")
    # Shares are stored as 0-1; "percent" shows them as 0%-100%.
    percent = st.column_config.NumberColumn(format="percent")
    formats = {
        "Revenue": pounds,
        "Monetary": pounds,
        "AverageOrderValue": st.column_config.NumberColumn(
            "Average order", format="£%,.0f"
        ),
        "RevenuePerDay": st.column_config.NumberColumn(
            "Revenue per trading day", format="£%,.0f"
        ),
        "SevenDayAverage": st.column_config.NumberColumn(
            "7-day average", format="£%,.0f"
        ),
        "AverageSpend": st.column_config.NumberColumn("Average spend", format="£%,.0f"),
        "AverageOrders": st.column_config.NumberColumn("Average orders", format="%.1f"),
        "MedianRecency": st.column_config.NumberColumn(
            "Median days since order", format="%.0f"
        ),
        "TradingDays": "Trading days",
        "Share": percent,
        "CustomerShare": st.column_config.NumberColumn(
            "Share of customers", format="percent"
        ),
        "RevenueShare": st.column_config.NumberColumn(
            "Share of revenue", format="percent"
        ),
        "CustomerID": "Customer ID",
        "Month": st.column_config.DateColumn(format="MMM YYYY"),
        "Date": st.column_config.DateColumn(format="DD MMM YYYY"),
        "FirstOrder": st.column_config.DateColumn("First order", format="DD MMM YYYY"),
        "LastOrder": st.column_config.DateColumn("Last order", format="DD MMM YYYY"),
    }
    st.dataframe(
        table,
        hide_index=True,
        height=height,
        alt=alt,
        column_config={k: v for k, v in formats.items() if k in table.columns},
    )


def date_range_text(sales: pd.DataFrame) -> str:
    """The dates of the first and last sale shown."""
    first, last = sales["InvoiceDate"].min(), sales["InvoiceDate"].max()
    return f"{first:%d %b %Y} – {last:%d %b %Y}"


def partial_month_note(sales: pd.DataFrame) -> str:
    """Warn when the last month shown is incomplete."""
    last = sales["InvoiceDate"].max()
    if len(analysis.monthly_revenue(sales)) == len(analysis.full_months(sales)):
        return ""
    return (
        f" Months cut off by the date range are incomplete (data to {last:%d %b %Y})."
    )
