"""Dashboard entry point.

Run from the project folder:
    streamlit run dashboard/app.py

This file draws what every page shares (sidebar, title, filters) and then runs
the page the visitor selected.
"""

import sys
from pathlib import Path

# Streamlit looks for imports next to this file. Adding the project folder lets
# us import from "src" and "dashboard" too, both locally and on Streamlit Cloud.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from dashboard import ui
from src.config import ASSETS_DIR, SALES_FILE

st.set_page_config(
    page_icon=":material/shopping_cart:",
    layout="wide",
    initial_sidebar_state="auto",  # open on computers, closed on phones
)

if not SALES_FILE.exists():
    st.error(
        "Run `python -m src.download_data` and then `python -m src.data_cleaning`.",
        title="The cleaned dataset is missing",
        icon=":material/error:",
    )
    st.stop()

# (file, sidebar name, icon, subtitle)
PAGES = [
    ("overview", "Executive Overview", "home",
     "Explore sales trends, understand customers and find opportunities"),
    ("sales", "Sales Performance", "trending_up",
     "When customers buy: by month, day, weekday and hour"),
    ("products", "Product Analysis", "inventory_2",
     "What sells, what does not, and how concentrated revenue is"),
    ("customers", "Customer Analysis", "group",
     "Who buys, how often they return and which segment they belong to"),
    ("geography", "Geographic Analysis", "public",
     "Where revenue, orders and customers come from"),
    ("insights", "Business Insights", "lightbulb",
     "What the numbers mean and what to do next"),
]  # fmt: skip

pages = [
    st.Page(
        f"app_pages/{file}.py",
        title=title,
        icon=f":material/{icon}:",
        help=subtitle,
        default=file == "overview",
    )
    for file, title, icon, subtitle in PAGES
]
page = st.navigation(pages, position="hidden")
subtitle = next(text for _, title, _, text in PAGES if title == page.title)

with st.sidebar:
    with st.container(horizontal_alignment="center"):
        st.image(ASSETS_DIR / "logo.svg", width=96, alt="")
        st.markdown("### E-Commerce Sales Analysis", text_alignment="center")
        st.caption("Turn data into insights", text_alignment="center")
    st.space("small")
    for item in pages:
        st.page_link(item, width="stretch")
    st.divider()
    st.markdown("**:material/lightbulb: About this project**")
    st.caption(
        "An interactive dashboard that explores a UK online retailer's sales from "
        "December 2010 to December 2011."
    )
    st.caption("— Vidushi Sewmika 💜")
    st.caption(
        "Data: [UCI Online Retail]"
        "(https://archive.ics.uci.edu/dataset/352/online+retail) (CC BY 4.0)"
    )

st.title(page.title, icon=page.icon, anchor=False)
st.caption(subtitle)
ui.filter_bar()
st.space("small")

page.run()
