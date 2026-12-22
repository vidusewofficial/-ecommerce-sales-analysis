"""Plotly chart builders shared by all dashboard pages.

Each function receives a small table and returns a figure. Nothing here loads
or filters data, which keeps the drawing code separate from the calculations.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.config import COUNTRY_ISO
from src.rfm import SEGMENTS

PURPLE = "#8b5cf6"
AMBER = "#d97706"
SURFACE = "#080b1f"
GRID = "rgba(160, 160, 220, 0.16)"
TEXT = "#f1f0ff"

# This colour order was checked for colour-blind readers on the dark background.
SEGMENT_COLOURS = dict(
    zip(SEGMENTS, [PURPLE, "#0ea5e9", "#10b981", AMBER, "#e0559b"], strict=True)
)

MONEY = "£%{y:,.0f}"


def style(fig: go.Figure, height: int = 340) -> go.Figure:
    """Apply the shared look: no background, light grid, compact margins."""
    fig.update_layout(
        height=height,
        margin={"l": 8, "r": 8, "t": 12, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        bargap=0.35,
        hoverlabel={"bgcolor": "#241d5c", "font": {"color": TEXT}},
    )
    fig.update_xaxes(showgrid=False, zeroline=False, title=None, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, title=None, automargin=True)
    return fig


def money_axis(fig: go.Figure) -> go.Figure:
    """Show the vertical axis as pounds, starting from zero."""
    return fig.update_yaxes(tickprefix="£", tickformat="~s", rangemode="tozero")


def trend(table: pd.DataFrame, x: str, x_format: str, height: int = 340) -> go.Figure:
    """Revenue line with a shaded area, for monthly or daily data."""
    fig = go.Figure(
        go.Scatter(
            x=table[x],
            y=table["Revenue"],
            # Dots help on 13 months but would be clutter on 300 days.
            mode="lines+markers" if len(table) <= 40 else "lines",
            line={"color": PURPLE, "width": 2},
            marker={"size": 8, "line": {"color": TEXT, "width": 1.5}},
            fill="tozeroy",
            fillcolor="rgba(139, 92, 246, 0.18)",
            cliponaxis=False,  # keep the first and last dots whole
            hovertemplate=f"%{{x|{x_format}}}<br>{MONEY}<extra></extra>",
        )
    )
    return money_axis(style(fig, height))


def daily_with_average(table: pd.DataFrame) -> go.Figure:
    """Faint daily revenue with a bold 7-day average on top."""
    fig = go.Figure()
    fig.add_scatter(
        x=table["Date"],
        y=table["Revenue"],
        name="Daily revenue",
        line={"color": "rgba(139, 92, 246, 0.45)", "width": 1},
        hovertemplate=MONEY,
    )
    fig.add_scatter(
        x=table["Date"],
        y=table["SevenDayAverage"],
        name="7-day average",
        line={"color": "#0ea5e9", "width": 2.5},
        hovertemplate=MONEY,
    )
    money_axis(style(fig))
    return fig.update_layout(
        showlegend=True,
        legend={"orientation": "h", "y": 1.12, "x": 0},
        hovermode="x unified",
    )


def columns(
    table: pd.DataFrame, x: str, y: str, is_money: bool = True, height: int = 340
) -> go.Figure:
    """Vertical bars in one colour."""
    fig = go.Figure(
        go.Bar(
            x=table[x].astype(str),
            y=table[y],
            marker={"color": PURPLE, "cornerradius": 4},
            hovertemplate="%{x}<br>"
            + (MONEY if is_money else "%{y:,.0f}")
            + "<extra></extra>",
        )
    )
    style(fig, height).update_xaxes(type="category")
    return money_axis(fig) if is_money else fig


def ranked_bars(
    table: pd.DataFrame, label: str, value: str, is_money: bool = True
) -> go.Figure:
    """Horizontal bars, largest at the top, with the value beside each bar."""
    prefix = "£" if is_money else ""
    fig = go.Figure(
        go.Bar(
            x=table[value],
            y=table[label],
            orientation="h",
            marker={"color": PURPLE, "cornerradius": 4},
            # £170k for money, but exact whole numbers for counts.
            texttemplate="£%{x:.3s}" if is_money else "%{x:,.0f}",
            textposition="outside",
            textfont={"color": TEXT},
            cliponaxis=False,
            hovertemplate=f"%{{y}}<br>{prefix}%{{x:,.0f}}<extra></extra>",
        )
    )
    style(fig, height=70 + 28 * len(table))
    # Leave room on the right so the longest bar's label is not cut off.
    longest = table[value].max() if len(table) else 1
    fig.update_xaxes(visible=False, range=[0, longest * 1.18])
    return fig.update_yaxes(autorange="reversed", showgrid=False)


def against_average(table: pd.DataFrame) -> go.Figure:
    """Each month compared with the average month, above or below zero."""
    difference = table["Revenue"] / table["Revenue"].mean() - 1
    fig = go.Figure(
        go.Bar(
            x=table["Month"].dt.strftime("%b<br>%Y"),
            y=difference,
            marker={
                "color": [PURPLE if value >= 0 else AMBER for value in difference],
                "cornerradius": 4,
            },
            texttemplate="%{y:+.0%}",
            textposition="outside",
            textfont={"color": TEXT},
            cliponaxis=False,
            customdata=table["Revenue"],
            hovertemplate="%{x}<br>£%{customdata:,.0f}<br>%{y:+.1%} against the "
            "average month<extra></extra>",
        )
    )
    return style(fig).update_yaxes(tickformat="+.0%")


def heatmap(table: pd.DataFrame) -> go.Figure:
    """Weekday by hour. Brighter cells mean more revenue."""
    fig = go.Figure(
        go.Heatmap(
            z=table.to_numpy(),
            x=[f"{hour}:00" for hour in table.columns],
            y=table.index.astype(str),
            colorscale=[[0, "#15183a"], [0.5, "#6d3df0"], [1, "#ded4ff"]],
            xgap=2,
            ygap=2,
            colorbar={"tickprefix": "£", "tickformat": "~s", "thickness": 12},
            hovertemplate="%{y}, %{x}<br>£%{z:,.0f}<extra></extra>",
        )
    )
    return style(fig).update_yaxes(autorange="reversed", showgrid=False)


def concentration(table: pd.DataFrame, noun: str) -> go.Figure:
    """How quickly revenue adds up from the best item to the weakest."""
    position = (np.arange(len(table)) + 1) / max(len(table), 1)
    fig = go.Figure(
        go.Scatter(
            x=position,
            y=table["CumulativeShare"],
            line={"color": PURPLE, "width": 2},
            fill="tozeroy",
            fillcolor="rgba(139, 92, 246, 0.18)",
            hovertemplate=f"Top %{{x:.1%}} of {noun}<br>%{{y:.1%}} of revenue"
            "<extra></extra>",
        )
    )
    fig.add_hline(
        y=0.8,
        line={"color": "rgba(241, 240, 255, 0.5)", "width": 1},
        annotation_text="80% of revenue",
        annotation_position="bottom right",
        annotation_font_color=TEXT,
    )
    style(fig).update_yaxes(tickformat=".0%", range=[0, 1.03])
    return fig.update_xaxes(
        tickformat=".0%", title=f"{noun.capitalize()}, from highest to lowest revenue"
    )


def world_map(
    countries: pd.DataFrame, height: int = 420, show_scale: bool = True
) -> go.Figure:
    """Revenue by country.

    The colour uses a logarithmic scale: each step means ten times more revenue.
    On a normal scale the UK would be bright and every other country black.
    """
    table = countries.assign(Code=countries["Country"].map(COUNTRY_ISO)).dropna(
        subset=["Code"]
    )
    ticks = [2, 3, 4, 5, 6, 7]
    fig = go.Figure(
        go.Choropleth(
            locations=table["Code"],
            z=np.log10(table["Revenue"].clip(lower=1)),
            text=table["Country"],
            customdata=table[["Revenue", "Share"]],
            colorscale=[[0, "#3b2a86"], [0.5, "#7c4dff"], [1, "#e3dbff"]],
            marker_line={"color": SURFACE, "width": 0.5},
            showscale=show_scale,
            colorbar={
                "tickvals": ticks,
                "ticktext": ["£100", "£1K", "£10K", "£100K", "£1M", "£10M"],
                "thickness": 10,
                "len": 0.8,
            },
            hovertemplate="%{text}<br>£%{customdata[0]:,.0f} "
            "(%{customdata[1]:.1%})<extra></extra>",
        )
    )
    style(fig, height)
    return fig.update_geos(
        bgcolor="rgba(0,0,0,0)",
        landcolor="#1d2249",
        showland=True,
        showframe=False,
        showcoastlines=False,
        showcountries=False,
        projection_type="natural earth",
        lataxis_range=[-58, 85],
    )


def segment_donut(segments: pd.DataFrame, height: int = 260) -> go.Figure:
    """Customers in each RFM segment, with the total in the middle."""
    fig = go.Figure(
        go.Pie(
            labels=segments["Segment"],
            values=segments["Customers"],
            hole=0.62,
            sort=False,
            direction="clockwise",
            marker={
                "colors": [SEGMENT_COLOURS[name] for name in segments["Segment"]],
                "line": {"color": SURFACE, "width": 2},
            },
            texttemplate="%{percent:.0%}",
            textposition="outside",
            textfont={"color": TEXT},
            hovertemplate="%{label}<br>%{value:,} customers (%{percent})<extra></extra>",
        )
    )
    fig.add_annotation(
        text=f"<b>{segments['Customers'].sum():,.0f}</b><br>customers",
        showarrow=False,
        font={"size": 16, "color": TEXT},
    )
    return style(fig, height).update_layout(
        showlegend=True,
        legend={"orientation": "h", "y": -0.08, "x": 0.5, "xanchor": "center"},
    )


def segment_shares(segments: pd.DataFrame) -> go.Figure:
    """Compare each segment's share of customers with its share of revenue."""
    fig = go.Figure()
    for column, name, colour in [
        ("CustomerShare", "Share of customers", "#0ea5e9"),
        ("RevenueShare", "Share of revenue", PURPLE),
    ]:
        fig.add_bar(
            x=segments["Segment"],
            y=segments[column],
            name=name,
            marker={"color": colour, "cornerradius": 4},
            texttemplate="%{y:.0%}",
            textposition="outside",
            textfont={"color": TEXT},
            cliponaxis=False,
            hovertemplate="%{x}<br>%{y:.1%}",
        )
    style(fig).update_yaxes(visible=False)
    return fig.update_layout(
        showlegend=True, legend={"orientation": "h", "y": 1.15, "x": 0}
    )
