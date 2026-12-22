"""Check the cleaning and analysis rules on tiny, hand-made examples."""

import pandas as pd
import pytest

from src import analysis, rfm
from src.data_cleaning import clean


def row(invoice, code, quantity, when, price=2.0, customer=1.0, name="MUG"):
    return {
        "InvoiceNo": invoice,
        "StockCode": code,
        "Description": name,
        "Quantity": quantity,
        "InvoiceDate": pd.Timestamp(when),
        "UnitPrice": price,
        "CustomerID": customer,
        "Country": "EIRE",
    }


@pytest.fixture
def cleaned():
    kept = row("100", "10001a", 5, "2011-01-03 10:00")
    raw = pd.DataFrame(
        [
            kept,
            kept,  # exact duplicate
            row("101", "10001A", 70, "2011-01-04 10:00"),  # cancelled in full below
            row("C102", "10001A", -70, "2011-01-04 10:15"),
            row("103", "10001A", 9, "2011-01-05 10:00"),  # only partly returned
            row("C104", "10001A", -2, "2011-01-06 10:00"),
            row("105", "10002", 60, "2011-01-07 10:00", 649.5),  # manual credit below
            row("C106", "M", -1, "2011-01-07 10:10", 38970.0),
            row("107", "POST", 1, "2011-01-08 10:00", 18.0),  # postage
            row("108", "10001A", 3, "2011-01-09 10:00", 0.0),  # free
            row("109", "10001A", -4, "2011-01-09 11:00"),  # stock correction
            row("110", "10001A", 1, "2011-01-09 12:00", customer=None),
        ]
    )
    return clean(raw)


def test_only_real_sales_are_kept(cleaned):
    sales, cancellations, log = cleaned
    assert sorted(sales["InvoiceNo"]) == [100, 103, 110]
    assert sorted(cancellations["InvoiceNo"]) == ["C102", "C104"]
    assert log["rows_left"].iloc[-1] == len(sales)


def test_columns_are_standardised(cleaned):
    sales = cleaned[0]
    assert set(sales["StockCode"]) == {"10001A"}
    assert set(sales["Country"]) == {"Ireland"}
    first = sales.iloc[0]
    assert first["Revenue"] == 10.0
    assert (first["Year"], first["Month"], first["Day"]) == (2011, 1, 3)
    assert (first["Weekday"], first["Hour"]) == ("Monday", 10)


def test_a_cancellation_never_removes_a_later_sale():
    raw = pd.DataFrame(
        [
            row("C100", "10001", -5, "2011-01-03 10:00"),
            row("101", "10001", 5, "2011-01-04 10:00"),
        ]
    )
    assert list(clean(raw)[0]["InvoiceNo"]) == [101]


def test_summary_leaves_anonymous_sales_out_of_customer_average(cleaned):
    kpi = analysis.summary(cleaned[0])
    assert kpi["revenue"] == 30.0  # 10 + 18 + 2
    assert kpi["orders"] == 3
    assert kpi["average_order_value"] == 10.0
    assert kpi["customers"] == 1
    assert kpi["revenue_per_customer"] == 28.0  # the £2 anonymous sale is excluded


def test_empty_data_does_not_crash(cleaned):
    empty = cleaned[0].iloc[0:0]
    assert analysis.summary(empty)["average_order_value"] == 0
    assert analysis.product_table(empty).empty
    assert analysis.full_months(empty).empty


def test_scores_treat_equal_customers_equally():
    scores = rfm.score(pd.Series([1, 1, 1, 5, 9]))
    assert scores.iloc[:3].nunique() == 1
    assert scores.is_monotonic_increasing
    assert scores.between(1, 5).all()


@pytest.mark.parametrize(
    ("recency", "value", "expected"),
    [
        (5, 5, "Champions"),
        (4, 3.5, "Loyal Customers"),
        (3, 5, "Loyal Customers"),
        (5, 2.5, "Potential Loyalists"),
        (2, 3, "At Risk"),
        (1, 1, "Hibernating"),
    ],
)
def test_segment_rules(recency, value, expected):
    result = rfm.assign_segments(pd.Series([recency]), pd.Series([value]))
    assert result[0] == expected
