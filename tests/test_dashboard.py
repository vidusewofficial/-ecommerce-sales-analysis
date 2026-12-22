"""Open every dashboard page and check that the filters change the numbers."""

from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from src import analysis
from src.config import PROJECT_ROOT, SALES_FILE
from src.data_cleaning import load_sales

pytestmark = pytest.mark.skipif(
    not SALES_FILE.exists(), reason="run python -m src.data_cleaning first"
)

PAGES = ["overview", "sales", "products", "customers", "geography", "insights"]


def open_app() -> AppTest:
    app = AppTest.from_file(
        str(PROJECT_ROOT / "dashboard" / "app.py"), default_timeout=60
    )
    return app.run()


@pytest.fixture(scope="module")
def app():
    return open_app()


@pytest.mark.parametrize("name", PAGES)
def test_page_opens(app, name):
    app.switch_page(f"app_pages/{name}.py").run()
    assert not app.exception


def test_filters_update_the_kpis():
    app = open_app()
    app.multiselect(key="countries").set_value(["France"])
    app.date_input(key="dates").set_value((date(2011, 6, 1), date(2011, 8, 31))).run()
    assert not app.exception

    sales = load_sales()
    expected = sales[
        (sales["Country"] == "France")
        & (sales["InvoiceDate"] >= "2011-06-01")
        & (sales["InvoiceDate"] < "2011-09-01")
    ]
    kpi = analysis.summary(expected)
    values = [metric.value for metric in app.metric]
    assert values[0] == f"£{kpi['revenue']:,.0f}"
    assert values[1] == f"{kpi['orders']:,}"
    assert values[2] == f"{kpi['customers']:,}"


@pytest.mark.parametrize("name", PAGES)
def test_small_and_empty_selections_do_not_crash(name):
    app = open_app()
    app.switch_page(f"app_pages/{name}.py")
    app.multiselect(key="countries").set_value(["Saudi Arabia"]).run()
    assert not app.exception
    # Saudi Arabia has no sales in this week, so a message should appear.
    app.date_input(key="dates").set_value((date(2011, 6, 1), date(2011, 6, 7))).run()
    assert not app.exception
    assert app.info


def test_customer_segment_filter():
    app = open_app()
    app.switch_page("app_pages/customers.py").run()
    everyone = app.metric[0].value
    app.get_by_key("segments").set_value(["At Risk"]).run()
    assert not app.exception
    assert app.metric[0].value != everyone
