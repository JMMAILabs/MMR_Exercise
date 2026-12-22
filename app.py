"""Interactive chocolate tasting dashboard for the MMR exercise."""

from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analytics import (
    DESCRIPTOR_COLUMNS,
    INTENT_RANGE,
    LIKING_RANGE,
    ScoreMetric,
    assess_superiority,
    descriptor_percentages,
    filter_ratings,
    mean_scores,
    top_box_percentages,
)
from analytics import load_study_data as read_study_data

st.set_page_config(
    page_title="Chocolate Tasting | MMR",
    page_icon="🍫",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# Resolve data beside this script so launching Streamlit from another working directory still works.
WORKBOOK_PATH = Path(__file__).resolve().parent / "Junior_Automation_Engineer_Exercise.xlsx"
NO_RESULTS_TEXT = "No data for these filters. Please change the filters."
PRODUCT_PALETTE = ["#287B70", "#D88755", "#70539A"]
INK = "#252B36"


@st.cache_data(show_spinner="Loading tasting results…")
def load_study_data() -> tuple[pd.DataFrame, list[str]]:
    # Streamlit reruns the script after widget changes; cache the unchanged workbook read.
    return read_study_data(WORKBOOK_PATH)


def product_color(product: str, product_order: list[str]) -> str:
    """Give each product a consistent color across all cards."""
    return PRODUCT_PALETTE[product_order.index(product) % len(PRODUCT_PALETTE)]


def make_figure(height: int, **layout_options: Any) -> go.Figure:
    # Build a fresh figure and merge overrides before calling Plotly to avoid duplicate layout kwargs.
    figure = go.Figure()
    layout = {
        "height": height,
        "margin": dict(l=8, r=18, t=12, b=10),
        "font": dict(family="Inter, Arial, sans-serif", color=INK, size=12),
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(0,0,0,0)",
    }
    # Let each chart override defaults (for example, the descriptor heatmap margin).
    layout.update(layout_options)
    figure.update_layout(**layout)
    return figure


def reset_filters(products: list[str]) -> None:
    # Widget keys live in session state, so updating them resets all controls together.
    st.session_state["product_filter"] = products
    st.session_state["liking_filter"] = LIKING_RANGE
    st.session_state["intent_filter"] = INTENT_RANGE


try:
    data, product_order = load_study_data()
except (FileNotFoundError, ValueError, KeyError) as error:
    # Stop after a clear message instead of rendering cards with an invalid or missing workbook.
    st.error(f"Unable to load the study data: {error}")
    st.stop()


st.markdown(
    """
    <style>
      [data-testid="stAppViewContainer"] { background: #f4f5f7; }
      [data-testid="stHeader"] { background: transparent; }
      .block-container { max-width: 1500px; padding-top: 2.1rem; padding-bottom: 2.5rem; }
      .st-key-dashboard-header { box-sizing: border-box; padding: 0 0.75rem; }
      .st-key-dashboard-header [data-testid="stSlider"] {
        box-sizing: border-box;
        padding-right: 0.65rem;
        padding-left: 0.65rem;
      }
      h1, h2, h3 { color: #252b36; letter-spacing: -0.025em; }
      h1 { margin-bottom: 0.15rem; }
      .eyebrow { color: #287b70; font-size: 0.76rem; font-weight: 750; letter-spacing: 0.12em; text-transform: uppercase; }
      .subtitle { color: #657080; margin: 0.15rem 0 1.25rem; }
      [data-testid="stVerticalBlockBorderWrapper"] {
        background: #ffffff;
        border: 1px solid #e2e5e9;
        border-radius: 16px;
        box-shadow: 0 3px 12px rgba(28, 35, 45, 0.035);
      }
      .st-key-mean-card, .st-key-topbox-card, .st-key-descriptor-card, .st-key-superior-card {
        min-height: 640px;
        box-sizing: border-box;
        padding: 0.75rem 1.4rem 1rem;
      }
      @media (max-width: 640px) {
        .st-key-dashboard-header { padding-right: 0.65rem; padding-left: 0.65rem; }
        .st-key-dashboard-header [data-testid="stHorizontalBlock"] {
          align-items: stretch;
          flex-direction: column;
        }
        .st-key-dashboard-header [data-testid="column"] {
          flex: 1 1 100% !important;
          max-width: 100% !important;
          width: 100% !important;
        }
        .st-key-mean-card, .st-key-topbox-card, .st-key-descriptor-card, .st-key-superior-card {
          min-height: 680px;
          padding-right: 0.9rem;
          padding-left: 0.9rem;
        }
      }
      .card-kicker { color: #287b70; font-size: 0.72rem; font-weight: 750; letter-spacing: 0.1em; text-transform: uppercase; }
      .card-note { color: #657080; font-size: 0.83rem; line-height: 1.45; }
      .status-pill { display: inline-block; border-radius: 999px; padding: 0.42rem 0.8rem; font-size: 0.78rem; font-weight: 800; letter-spacing: 0.055em; }
      .status-good { background: #e2f2eb; color: #21654d; }
      .status-neutral { background: #f1e8df; color: #855334; }
      .best-product { color: #252b36; font-size: 1.35rem; font-weight: 750; margin: 0.45rem 0 0.1rem; }
      .best-product-label { color: #657080; font-size: inherit; font-weight: inherit; }
      .pvalue-row { border-top: 1px solid #eceef1; display: flex; justify-content: space-between; gap: 1rem; padding: 0.55rem 0; color: #454e5b; font-size: 0.88rem; }
      .pvalue-row strong { color: #252b36; white-space: nowrap; }
      div[data-testid="stMetric"] { background: #f8f9fa; border: 1px solid #eceef1; padding: 0.7rem 0.85rem; border-radius: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.container(key="dashboard-header"):
    st.markdown('<div class="eyebrow">MMR · Sensory research</div>', unsafe_allow_html=True)
    st.title("Chocolate tasting results")
    st.markdown(
        '<div class="subtitle">Compare overall liking, purchase intent and sensory descriptors across the products, and assess whether the leading product is statistically superior, all based on the selected filters.</div>',
        unsafe_allow_html=True,
    )

    # Initialize widget state only on the first run; later reruns retain the user's selections.
    if "product_filter" not in st.session_state:
        st.session_state["product_filter"] = product_order.copy()
    if "liking_filter" not in st.session_state:
        st.session_state["liking_filter"] = LIKING_RANGE
    if "intent_filter" not in st.session_state:
        st.session_state["intent_filter"] = INTENT_RANGE

    st.markdown("#### Filters")
    filter_columns = st.columns([0.55, 1.6, 1, 1], gap="medium")
    with filter_columns[0]:
        st.button(
            "Reset",
            on_click=reset_filters,
            args=(product_order,),
            help="Restore all products and the full score ranges.",
            use_container_width=True,
        )
    with filter_columns[1]:
        st.multiselect(
            "Products",
            options=product_order,
            key="product_filter",
            help="Choose one or more products. These filters apply to all four cards.",
        )
    with filter_columns[2]:
        st.slider(
            "Overall liking score",
            min_value=LIKING_RANGE[0],
            max_value=LIKING_RANGE[1],
            key="liking_filter",
            help="Keep ratings within this inclusive range.",
        )
    with filter_columns[3]:
        st.slider(
            "Purchase intent score",
            min_value=INTENT_RANGE[0],
            max_value=INTENT_RANGE[1],
            key="intent_filter",
            help="Keep ratings within this inclusive range.",
        )

    selected_products = st.session_state["product_filter"]
    liking_min, liking_max = st.session_state["liking_filter"]
    intent_min, intent_max = st.session_state["intent_filter"]
    # One shared filtered frame feeds all four cards so every comparison uses the same records.
    filtered = filter_ratings(
        data,
        selected_products,
        (liking_min, liking_max),
        (intent_min, intent_max),
    )

    st.caption(
        f"Showing **{len(filtered):,} ratings** from **{filtered['Respondent_ID'].nunique():,} respondents** "
        "after applying the filters."
    )

no_results_detail = NO_RESULTS_TEXT
# Give empty product selection and score ranges distinct instructions in every card.
if not selected_products:
    no_results_detail = "No data for these filters. Please select at least one product or change the filters."
elif filtered.empty:
    no_results_detail = "No data for these filters. Please change the score ranges."

card_columns = st.columns(2, gap="large")

with card_columns[0]:
    with st.container(border=True, key="mean-card"):
        st.markdown('<div class="card-kicker">01 · Average scores</div>', unsafe_allow_html=True)
        st.subheader("Mean score by product")
        metric_labels: dict[str, ScoreMetric] = {
            "Overall liking (1–9)": "Overall_Liking",
            "Purchase intent (1–5)": "Purchase_Intent",
        }
        chosen_metric_label = st.radio(
            "Measure",
            options=list(metric_labels),
            horizontal=True,
            label_visibility="collapsed",
            key="mean_metric",
        )
        chosen_metric = metric_labels[chosen_metric_label]
        if filtered.empty:
            st.info(no_results_detail, icon="ℹ️")
        else:
            # Keep values and counts together so the chart can show precise means and rating totals.
            summary = mean_scores(filtered, chosen_metric, product_order)
            shown_products = summary["Product_Name"].tolist()
            means = summary.set_index("Product_Name")["mean"].to_dict()
            counts = summary.set_index("Product_Name")["count"].to_dict()
            fig = make_figure(
                290,
                showlegend=False,
                xaxis=dict(
                    title="Mean score",
                    range=[0, 9 if chosen_metric == "Overall_Liking" else 5],
                    dtick=1,
                    gridcolor="#edf0f2",
                    zeroline=False,
                ),
                yaxis=dict(title=None, autorange="reversed", automargin=True),
            )
            fig.add_trace(
                go.Bar(
                    x=[means[name] for name in shown_products],
                    y=shown_products,
                    orientation="h",
                    marker_color=[product_color(name, product_order) for name in shown_products],
                    text=[f"{means[name]:.2f}" for name in shown_products],
                    textposition="outside",
                    cliponaxis=False,
                    customdata=[counts[name] for name in shown_products],
                    hovertemplate="%{y}<br>Mean: %{x:.2f}<br>Ratings: %{customdata}<extra></extra>",
                )
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            st.markdown(
                f'<div class="card-note">Average {chosen_metric_label.lower()} for the ratings currently in view.</div>',
                unsafe_allow_html=True,
            )

with card_columns[1]:
    with st.container(border=True, key="topbox-card"):
        st.markdown('<div class="card-kicker">02 · High ratings</div>', unsafe_allow_html=True)
        st.subheader("Top box by product")
        st.markdown(
            '<div class="card-note">Share of ratings in the high-score range: liking 7–9 and purchase intent 4–5.</div>',
            unsafe_allow_html=True,
        )
        if filtered.empty:
            st.info(no_results_detail, icon="ℹ️")
        else:
            # The analytics layer supplies a separate denominator for each score measure.
            top_box = top_box_percentages(filtered, product_order)
            top_box_rows = top_box.to_dict(orient="records")
            shown_products = [row["Product_Name"] for row in top_box_rows]
            fig = make_figure(
                335,
                barmode="group",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                xaxis=dict(
                    title="Share of ratings",
                    range=[0, 118],
                    tickvals=[0, 20, 40, 60, 80, 100],
                    ticksuffix="%",
                    gridcolor="#edf0f2",
                    zeroline=False,
                ),
                yaxis=dict(title=None, autorange="reversed", automargin=True),
            )
            top_box_specs = [
                ("Overall liking · 7–9", "overall_liking_pct", "overall_n", "#0072B2"),
                ("Purchase intent · 4–5", "purchase_intent_pct", "purchase_n", "#D55E00"),
            ]
            for label, percentage_column, count_column, color in top_box_specs:
                rates = [float(row[percentage_column]) for row in top_box_rows]
                sizes = [int(row[count_column]) for row in top_box_rows]
                fig.add_trace(
                    go.Bar(
                        name=label,
                        x=rates,
                        y=shown_products,
                        orientation="h",
                        marker_color=color,
                        text=[f"{value:.1f}%" for value in rates],
                        textposition="outside",
                        cliponaxis=False,
                        customdata=sizes,
                        hovertemplate="%{y}<br>Top box: %{x:.1f}%<br>Ratings: %{customdata}<extra></extra>",
                    )
                )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            st.markdown(
                '<div class="card-note">Each percentage uses the filtered ratings for that product as its denominator.</div>',
                unsafe_allow_html=True,
            )

with card_columns[0]:
    with st.container(border=True, key="descriptor-card"):
        st.markdown('<div class="card-kicker">03 · Taste and texture</div>', unsafe_allow_html=True)
        st.subheader("Descriptor selection")
        st.markdown(
            '<div class="card-note">Percentage of respondents who selected each word for each product.</div>',
            unsafe_allow_html=True,
        )
        if filtered.empty:
            st.info(no_results_detail, icon="ℹ️")
        else:
            descriptors = descriptor_percentages(filtered, product_order)
            shown_products = descriptors.index.tolist()
            # Plotly heatmaps expect rows as y categories and columns as x categories.
            z_values = [
                [float(descriptors.loc[name, word]) for name in shown_products]
                for word in DESCRIPTOR_COLUMNS
            ]
            fig = make_figure(
                340,
                margin=dict(l=82, r=20, t=8, b=42),
                xaxis=dict(
                    title=None,
                    side="bottom",
                    tickangle=0,
                    tickmode="array",
                    tickvals=shown_products,
                    ticktext=[name.replace(" ", "<br>", 1) for name in shown_products],
                    tickfont=dict(size=9),
                    automargin=True,
                ),
                yaxis=dict(title=None, autorange="reversed", automargin=True),
            )
            fig.add_trace(
                go.Heatmap(
                    x=shown_products,
                    y=DESCRIPTOR_COLUMNS,
                    z=z_values,
                    zmin=0,
                    zmax=100,
                    colorscale=[[0, "#F5F3EF"], [0.5, "#C6B29A"], [1, "#6C4935"]],
                    showscale=False,
                    texttemplate="%{z:.0f}%",
                    hovertemplate="%{y}<br>%{x}: %{z:.1f}%<extra></extra>",
                    xgap=3,
                    ygap=2,
                )
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
            st.markdown(
                '<div class="card-note">A darker cell means more respondents selected that descriptor.</div>',
                unsafe_allow_html=True,
            )

with card_columns[1]:
    with st.container(border=True, key="superior-card"):
        st.markdown('<div class="card-kicker">04 · Statistical comparison</div>', unsafe_allow_html=True)
        st.subheader("Is the leading product superior?")
        st.markdown(
            '<div class="card-note">One-tailed paired t-tests compare the highest mean liking product with each alternative.</div>',
            unsafe_allow_html=True,
        )
        with st.popover("ℹ️", help="What do n and p represent?"):
            st.markdown(
                "**n** is the number of respondents with valid ratings for both products in a comparison. "
                "The **p-value** measures evidence that the leading product scores higher; values below 0.05 "
                "meet the significance threshold used here."
            )
        if filtered.empty:
            st.info(no_results_detail, icon="ℹ️")
        else:
            # Show the analysis status first; p-values exist only when all required products are available.
            analysis = assess_superiority(filtered, len(selected_products), product_order)
            if analysis.status == "need_multiple_products":
                st.info(
                    "Superiority analysis needs at least two products in the product code list.",
                    icon="â„¹ï¸",
                )
            elif analysis.status == "select_all_products":
                st.info(
                    f"Select all {len(product_order)} products to assess superiority. "
                    f"The current product filter includes {len(selected_products)} of {len(product_order)}.",
                    icon="ℹ️",
                )
            elif analysis.status == "need_all_products_available":
                available_count = filtered["Product_Name"].nunique()
                st.info(
                    f"Superiority needs data for all {len(product_order)} products after filtering. "
                    f"There are currently {available_count} products with data.",
                    icon="ℹ️",
                )
            elif analysis.status == "no_data":
                st.info(no_results_detail)
            elif analysis.status == "ready":
                st.markdown('<div class="card-note">Highest mean overall liking</div>', unsafe_allow_html=True)
                st.markdown(
                    f'<div class="best-product"><span class="best-product-label">Leading Product:</span> '
                    f"{analysis.best_product}</div>",
                    unsafe_allow_html=True,
                )
                st.metric(
                    "Mean overall liking",
                    f"{analysis.best_mean:.2f} / 9",
                    help=(
                        "Average Overall Liking score for the leading product among ratings remaining "
                        "after the selected filters. The scale runs from 1 (low) to 9 (high)."
                    ),
                )

                status_class = "status-good" if analysis.is_superior else "status-neutral"
                status_text = "SUPERIOR" if analysis.is_superior else "NOT SUPERIOR"
                st.markdown(
                    f'<div class="status-pill {status_class}">{status_text}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown("")
                for comparison in analysis.comparisons:
                    p_text = (
                        f"{comparison.p_value:.4f}"
                        if comparison.p_value is not None and comparison.p_value >= 0.0001
                        else ("< 0.0001" if comparison.p_value is not None else "Not available")
                    )
                    st.markdown(
                        f'<div class="pvalue-row"><span>vs. {comparison.other_product} · n={comparison.paired_n}</span>'
                        f'<strong>p = {p_text}</strong></div>',
                        unsafe_allow_html=True,
                    )
                if any(item.p_value is None for item in analysis.comparisons):
                    st.markdown(
                        '<div class="card-note">There were too few paired ratings, or no variation in paired differences, '
                        'to calculate a p-value for at least one comparison. The product is marked not superior unless '
                        'both tests show p &lt; 0.05 and the highest mean is greater.</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        '<div class="card-note">Superior requires a higher mean and p &lt; 0.05 in both paired tests. '
                        'Only respondents with ratings for both products in each comparison are included.</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.error("The superiority analysis returned an unsupported status.")

st.markdown(
    "<div style='text-align:center;color:#7a8390;font-size:.78rem;margin-top:1.2rem'>"
    "Source: MMR chocolate tasting study · Top box = Overall liking 7–9 / Purchase intent 4–5 · 95% confidence level"
    "</div>",
    unsafe_allow_html=True,
)
