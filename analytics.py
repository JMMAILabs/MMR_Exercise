"""Workbook loading, filtering, summaries, and statistical analysis"""

import warnings
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pandas as pd
from scipy.stats import ttest_rel

# The 14 sensory descriptor columns from the workbook
DESCRIPTOR_COLUMNS = [
    "Sweet",
    "Bitter",
    "Creamy",
    "Smooth",
    "Melting",
    "Cocoa",
    "Milky",
    "Caramel",
    "Vanilla",
    "Nutty",
    "Fruity",
    "Floral",
    "Grainy",
    "Waxy",
]
LIKING_RANGE = (1, 9)
INTENT_RANGE = (1, 5)
SuperiorityStatus = Literal[
    "no_data",
    "need_multiple_products",
    "select_all_products",
    "need_all_products_available",
    "ready",
]
ScoreMetric = Literal["Overall_Liking", "Purchase_Intent"]
MIN_PAIRED_RESPONDENTS = 2

# We use dataclasses as result objects with a generated constructor, readable field names, type annotations, and a useful representation.
@dataclass(frozen=True)
class ProductComparison:
    """One paired comparison between the leading and another product."""

    other_product: str
    paired_n: int
    p_value: float | None
    # whether the leader’s mean is larger
    higher_mean: bool
    # whether the comparison meets the project’s superiority rule
    significant: bool


@dataclass(frozen=True)
class SuperiorityAnalysis:
    """Result for the superiority card, including statuses when analysis cannot run."""

    # Tells the UI whether analysis is ready or what prevents it from running
    status: SuperiorityStatus
    best_product: str | None = None
    best_mean: float | None = None
    comparisons: tuple[ProductComparison, ...] = ()
    is_superior: bool = False


def load_study_data(workbook_path: Path) -> tuple[pd.DataFrame, list[str]]:
    """Read ratings and product names from the supplied Excel workbook."""
    workbook_path = Path(workbook_path)
    if not workbook_path.exists():
        raise FileNotFoundError(
            f"Could not find {workbook_path.name}. Keep the Excel file beside app.py."
        )

    required_sheets = ("Data", "Product_Codes")
    with pd.ExcelFile(workbook_path) as workbook:
        missing_sheets = [sheet for sheet in required_sheets if sheet not in workbook.sheet_names]
        if missing_sheets:
            raise ValueError(f"Workbook is missing required sheet(s): {', '.join(missing_sheets)}.")
        ratings = pd.read_excel(workbook, sheet_name="Data")
        codes = pd.read_excel(workbook, sheet_name="Product_Codes")
    # Validate the workbook contract early so later calculations fail with a useful message.
    required_columns = {
        "Respondent_ID",
        "Product",
        "Overall_Liking",
        "Purchase_Intent",
        *DESCRIPTOR_COLUMNS,
    }
    missing = required_columns.difference(ratings.columns)
    if missing:
        raise ValueError(f"The Data sheet is missing columns: {', '.join(sorted(missing))}")
    if not {"Product", "Product_Name"}.issubset(codes.columns):
        raise ValueError("The Product_Codes sheet needs Product and Product_Name columns.")

    # The Data sheet stores product codes; map them once and preserve codebook order for charts.
    code_map = dict(zip(codes["Product"], codes["Product_Name"]))
    ratings["Product_Name"] = ratings["Product"].map(code_map)
    if ratings["Product_Name"].isna().any():
        raise ValueError("At least one product code has no matching name in Product_Codes.")

    # Treat malformed numeric cells as missing so Pandas can safely exclude them from summaries.
    for column in ["Overall_Liking", "Purchase_Intent", *DESCRIPTOR_COLUMNS]:
        ratings[column] = pd.to_numeric(ratings[column], errors="coerce")

    product_order = codes["Product_Name"].dropna().astype(str).tolist()
    ratings["Product_Name"] = pd.Categorical(
        ratings["Product_Name"], categories=product_order
    )
    return ratings, product_order


def filter_ratings(
    ratings: pd.DataFrame,
    selected_products: list[str] | tuple[str, ...],
    liking_range: tuple[int, int],
    intent_range: tuple[int, int],
) -> pd.DataFrame:
    """Apply the dashboard's inclusive product and score filters."""
    liking_min, liking_max = liking_range
    intent_min, intent_max = intent_range
    # Filters are combined with AND; both score endpoints are intentionally inclusive.
    mask = (
        ratings["Product_Name"].isin(selected_products)
        & ratings["Overall_Liking"].between(liking_min, liking_max, inclusive="both")
        & ratings["Purchase_Intent"].between(intent_min, intent_max, inclusive="both")
    )
    # Return an independent frame so downstream card calculations cannot mutate the source data.
    return ratings.loc[mask].copy()


def mean_scores(
    filtered: pd.DataFrame, metric: ScoreMetric, product_order: list[str]
) -> pd.DataFrame:
    """Return one mean and rating count for each product with filtered data."""
    if metric not in {"Overall_Liking", "Purchase_Intent"}:
        raise ValueError(f"Unsupported score metric: {metric}")
    # Count non-missing scores alongside the mean for chart tooltips and denominators.
    summary = filtered.groupby("Product_Name", observed=True)[metric].agg(["mean", "count"])
    # Reindex to the workbook's product order, while omitting products removed by the filters.
    summary = summary.reindex([name for name in product_order if name in summary.index])
    summary.index.name = "Product_Name"
    return summary.reset_index()


def top_box_percentages(filtered: pd.DataFrame, product_order: list[str]) -> pd.DataFrame:
    """Return top-box percentages and denominators for both score measures."""
    rows = []
    present_products = set(filtered["Product_Name"].dropna().astype(str))
    for product in product_order:
        if product not in present_products:
            continue
        group = filtered.loc[filtered["Product_Name"] == product]
        # Each top-box percentage uses valid ratings for that measure as its own denominator.
        liking = group["Overall_Liking"].dropna()
        intent = group["Purchase_Intent"].dropna()
        rows.append(
            {
                "Product_Name": product,
                "overall_liking_pct": float(liking.ge(7).mean() * 100) if len(liking) else 0.0,
                "overall_n": int(len(liking)),
                "purchase_intent_pct": float(intent.ge(4).mean() * 100) if len(intent) else 0.0,
                "purchase_n": int(len(intent)),
            }
        )
    return pd.DataFrame(
        rows,
        columns=[
            "Product_Name",
            "overall_liking_pct",
            "overall_n",
            "purchase_intent_pct",
            "purchase_n",
        ],
    )


def descriptor_percentages(filtered: pd.DataFrame, product_order: list[str]) -> pd.DataFrame:
    """Return each descriptor's percentage of selected ratings by product."""
    # Descriptor values are 0/1 flags, so their mean is the proportion selected; NaNs are excluded.
    available = filtered.groupby("Product_Name", observed=True)[DESCRIPTOR_COLUMNS].mean()
    available = available.reindex([name for name in product_order if name in available.index]) * 100
    available.index.name = "Product_Name"
    return available


def assess_superiority(
    filtered: pd.DataFrame,
    selected_product_count: int,
    product_order: list[str],
) -> SuperiorityAnalysis:
    """Compare the highest mean product to both alternatives with paired tests."""
    # The UI needs explicit states for empty filters and incomplete product selections.
    if filtered.empty:
        return SuperiorityAnalysis(status="no_data")
    expected_product_count = len(product_order)
    if expected_product_count < 2:
        return SuperiorityAnalysis(status="need_multiple_products")
    if selected_product_count != expected_product_count:
        return SuperiorityAnalysis(status="select_all_products")

    present = set(filtered["Product_Name"].dropna().astype(str))
    available_products = [name for name in product_order if name in present]
    if len(available_products) != expected_product_count:
        return SuperiorityAnalysis(status="need_all_products_available")

    # The candidate winner is chosen by filtered mean overall liking, then tested against both others.
    means = filtered.groupby("Product_Name", observed=True)["Overall_Liking"].mean()
    best_product = max(available_products, key=lambda name: means[name])
    best_mean = float(means[best_product])
    comparisons = []

    for other_product in available_products:
        if other_product == best_product:
            continue

        # Pivot to one respondent per row; averaging protects against duplicate respondent/product rows.
        pair = filtered.loc[
            filtered["Product_Name"].isin([best_product, other_product]),
            ["Respondent_ID", "Product_Name", "Overall_Liking"],
        ].pivot_table(
            index="Respondent_ID",
            columns="Product_Name",
            values="Overall_Liking",
            aggfunc="mean",
            observed=True,
        )
        # Paired t-tests use only respondents who rated both products.
        paired = pair.reindex(columns=[best_product, other_product]).dropna()
        p_value = None
        # With fewer than two pairs, or a degenerate test, SciPy cannot provide a usable p-value.
        if len(paired) >= MIN_PAIRED_RESPONDENTS:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                test_result = ttest_rel(
                    paired[best_product].to_numpy(),
                    paired[other_product].to_numpy(),
                    alternative="greater",
                )
            if pd.notna(test_result.pvalue):
                p_value = float(test_result.pvalue)

        higher_mean = best_mean > float(means[other_product])
        # The study's rule requires both statistical significance and a genuinely higher mean.
        significant = p_value is not None and p_value < 0.05 and higher_mean
        comparisons.append(
            ProductComparison(
                other_product=other_product,
                paired_n=len(paired),
                p_value=p_value,
                higher_mean=higher_mean,
                significant=significant,
            )
        )

    expected_comparison_count = expected_product_count - 1
    is_superior = len(comparisons) == expected_comparison_count and all(
        item.significant for item in comparisons
    )
    return SuperiorityAnalysis(
        status="ready",
        best_product=best_product,
        best_mean=best_mean,
        comparisons=tuple(comparisons),
        is_superior=is_superior,
    )
