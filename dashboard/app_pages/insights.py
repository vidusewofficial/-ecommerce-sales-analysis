"""Page 6: findings and recommendations for the current filters."""

import streamlit as st

from dashboard import ui
from src.insights import build_insights

ICONS = {
    "Products": "inventory_2",
    "Markets": "public",
    "Timing": "calendar_month",
    "Customers": "group",
    "Retention": "favorite",
    "Operations": "settings",
}

view = ui.page_view()
items = build_insights(view.sales, view.cancellations, ui.load_segments())
if not items:
    st.info("There is too little data here to draw conclusions. Widen the filters.")
    st.stop()

topics = list(dict.fromkeys(item["topic"] for item in items))
chosen = st.pills("Topic", topics, selection_mode="multi", key="topics")
shown = [item for item in items if not chosen or item["topic"] in chosen]

for start in range(0, len(shown), 2):
    for column, item in zip(st.columns(2), shown[start : start + 2], strict=False):
        with column.card(item["topic"], icon=f":material/{ICONS[item['topic']]}:"):
            st.markdown(f"#### {item['title']}")
            st.markdown(item["finding"])
            st.markdown(f":violet[**Recommendation:**] {item['action']}")

st.caption(
    "Every number is calculated from the current filters. The data has no costs, so "
    "these are revenue findings, not profit. Recommendations are ideas to test."
)
