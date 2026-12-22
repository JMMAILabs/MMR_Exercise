from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

import analytics as analytics_module
from analytics import (
    DESCRIPTOR_COLUMNS,
    assess_superiority,
    descriptor_percentages,
    filter_ratings,
    load_study_data,
    mean_scores,
    top_box_percentages,
)

PRODUCTS = ["Current", "Competitor", "Prototype"]


def build_ratings(score_map=None):
    """Make a small, explicit three-product repeated-measures dataset."""
    rows = []
    if score_map is None:
        score_map = {
            product: [1 + ((person * 3 + product_index * 2) % 9) for person in range(4)]
            for product_index, product in enumerate(PRODUCTS)
        }
    for product_index, product in enumerate(PRODUCTS):
        for respondent_index, liking in enumerate(score_map.get(product, []), start=1):
            row = {
                "Respondent_ID": respondent_index,
                "Product_Name": product,
                "Overall_Liking": liking,
                "Purchase_Intent": 1 + ((respondent_index + product_index * 2) % 5),
            }
            row.update(
                {
                    descriptor: int((respondent_index + product_index + column_index) % 2 == 0)
                    for column_index, descriptor in enumerate(DESCRIPTOR_COLUMNS)
                }
            )
            rows.append(row)
    return pd.DataFrame(
        rows,
        columns=[
            "Respondent_ID",
            "Product_Name",
            "Overall_Liking",
            "Purchase_Intent",
            *DESCRIPTOR_COLUMNS,
        ],
    )

# Using a fixture avoids repeating setup code across tests. Each test gets a fresh DataFrame, so changes made in one test don’t affect another.
@pytest.fixture
def tiny_ratings():
    return build_ratings()

'''
8 select product possibilities × 45 liking ranges × 15 intention ranges = 5,400 combinations
'''
def test_filter_ratings_exhausts_all_5400_control_combinations(tiny_ratings):
    product_subsets = [
        [product for bit, product in enumerate(PRODUCTS) if mask & (1 << bit)]
        for mask in range(1 << len(PRODUCTS))
    ]
    liking_ranges = [
        (low, high)
        for low in range(1, 10)
        for high in range(low, 10)
    ]
    intent_ranges = [
        (low, high)
        for low in range(1, 6)
        for high in range(low, 6)
    ]

    # Exhaustively test every combination of the three filter controls.
    # For each one, I compare the function’s selected rows with a straightforward row-by-row reference calculation
    cases = 0
    for selected in product_subsets:
        for liking_range in liking_ranges:
            for intent_range in intent_ranges:
                expected_indices = [
                    index
                    for index, row in tiny_ratings.iterrows()
                    if row["Product_Name"] in selected
                    and liking_range[0] <= row["Overall_Liking"] <= liking_range[1]
                    and intent_range[0] <= row["Purchase_Intent"] <= intent_range[1]
                ]
                actual = filter_ratings(
                    tiny_ratings, selected, liking_range, intent_range
                )
                assert actual.index.tolist() == expected_indices
                cases += 1

    assert cases == 5_400


def test_mean_scores_returns_mean_and_denominator():
    ratings = build_ratings({"Current": [6, 8], "Competitor": [3]})
    ratings["Product_Name"] = pd.Categorical(
        ratings["Product_Name"], categories=PRODUCTS, ordered=True
    )
    product_order = ["Competitor", "Current", "Prototype"]

    liking = mean_scores(ratings, "Overall_Liking", product_order)
    summary = liking.set_index("Product_Name")

    assert summary.loc["Current", "mean"] == 7
    assert summary.loc["Current", "count"] == 2
    assert summary.loc["Competitor", "mean"] == 3
    assert "Prototype" not in summary.index
    assert liking["Product_Name"].tolist() == ["Competitor", "Current"]

    intent = mean_scores(ratings, "Purchase_Intent", product_order).set_index("Product_Name")
    assert intent.loc["Competitor", "mean"] == 4
    assert intent.loc["Competitor", "count"] == 1


def test_mean_scores_rejects_unknown_measure(tiny_ratings):
    with pytest.raises(ValueError, match="Unsupported score metric"):
        mean_scores(tiny_ratings, "Sweet", PRODUCTS)


def test_top_box_percentages_use_filtered_ratings_as_denominator():
    ratings = build_ratings({"Current": [6, 7, 9], "Competitor": [1]})

    summary = top_box_percentages(ratings, PRODUCTS).set_index("Product_Name")

    assert summary.loc["Current", "overall_liking_pct"] == pytest.approx(200 / 3)
    assert summary.loc["Current", "overall_n"] == 3
    assert summary.loc["Current", "purchase_intent_pct"] == pytest.approx(100 / 3)
    assert summary.loc["Current", "purchase_n"] == 3
    assert summary.loc["Competitor", "overall_liking_pct"] == 0


def test_top_box_handles_absent_products_and_missing_intent_scores():
    ratings = build_ratings({"Competitor": [7, 8], "Prototype": [5]})
    ratings["Purchase_Intent"] = float("nan")

    summary = top_box_percentages(ratings, PRODUCTS)

    assert summary["Product_Name"].tolist() == ["Competitor", "Prototype"]
    assert summary["purchase_intent_pct"].tolist() == [0.0, 0.0]
    assert summary["purchase_n"].tolist() == [0, 0]

    empty = top_box_percentages(ratings.iloc[0:0], PRODUCTS)
    assert empty.columns.tolist() == [
        "Product_Name",
        "overall_liking_pct",
        "overall_n",
        "purchase_intent_pct",
        "purchase_n",
    ]


def test_descriptor_percentages_are_percent_of_ones():
    ratings = build_ratings({"Current": [6, 7], "Competitor": [5]})
    ratings["Product_Name"] = pd.Categorical(
        ratings["Product_Name"], categories=PRODUCTS, ordered=True
    )
    product_order = ["Competitor", "Current", "Prototype"]

    summary = descriptor_percentages(ratings, product_order)

    assert summary.loc["Current", "Sweet"] == 50
    assert summary.index.tolist() == ["Competitor", "Current"]
    assert summary.index.name == "Product_Name"


def test_superiority_requires_both_paired_tests_to_be_significant():
    scores = {
        "Current": [8, 9] * 15,
        "Competitor": [5, 6] * 15,
        "Prototype": [3, 4] * 15,
    }
    ratings = build_ratings(scores)

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)

    assert result.status == "ready"
    assert result.best_product == "Current"
    assert result.best_mean == pytest.approx(8.5)
    assert result.is_superior is True
    assert len(result.comparisons) == 2
    assert [item.other_product for item in result.comparisons] == ["Competitor", "Prototype"]
    assert all(item.higher_mean for item in result.comparisons)
    assert all(item.paired_n == 30 for item in result.comparisons)
    assert all(item.p_value is not None and item.p_value < 0.05 for item in result.comparisons)


def test_superiority_is_not_declared_when_a_comparison_is_not_significant():
    ratings = build_ratings(
        {
            "Current": [9, 9, 5, 9, 9, 5],
            "Competitor": [9, 5, 9, 5, 9, 5],
            "Prototype": [2, 3, 2, 3, 2, 3],
        }
    )

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)

    assert result.best_product == "Current"
    assert result.is_superior is False
    assert any(not item.significant for item in result.comparisons)


def test_equal_paired_scores_do_not_produce_a_superiority_claim():
    ratings = build_ratings(
        {"Current": [5] * 6, "Competitor": [5] * 6, "Prototype": [5] * 6}
    )

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)

    assert result.best_product == "Current"
    assert result.is_superior is False
    assert all(item.paired_n == 6 for item in result.comparisons)
    assert all(item.p_value is None for item in result.comparisons)


def test_superiority_uses_a_one_tailed_p_value():
    ratings = build_ratings(
        {"Current": [8, 8, 8], "Competitor": [7, 6, 5], "Prototype": [1, 2, 3]}
    )

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)
    competitor_comparison = result.comparisons[0]

    assert competitor_comparison.other_product == "Competitor"
    assert competitor_comparison.p_value is not None
    assert 0.025 < competitor_comparison.p_value < 0.05
    assert result.is_superior is True

# guards an important statistical threshold: a p-value exactly on the cutoff does not pass a rule requiring it to be strictly below 0.05
def test_superiority_requires_p_value_strictly_below_point_zero_five(monkeypatch):
    ratings = build_ratings(
        {"Current": [9] * 5, "Competitor": [6] * 5, "Prototype": [3] * 5}
    )
    alternatives = []

    def p_value_at_cutoff(_best_scores, _other_scores, *, alternative):
        alternatives.append(alternative)
        return SimpleNamespace(pvalue=0.05)

    monkeypatch.setattr(analytics_module, "ttest_rel", p_value_at_cutoff)

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)

    assert alternatives == ["greater", "greater"]
    assert all(item.p_value == 0.05 for item in result.comparisons)
    assert all(not item.significant for item in result.comparisons)
    assert result.is_superior is False


def test_equal_overall_means_cannot_be_declared_superior_from_paired_subset():
    ratings = build_ratings(
        {
            "Current": [8, 8, 8, 8, 8, 1, 8],
            "Competitor": [7, 7, 7, 7, 7, 5, 9],
            "Prototype": [4, 4, 4, 4, 4],
        }
    )
    current_unpaired = (ratings["Product_Name"] == "Current") & (ratings["Respondent_ID"] > 5)
    competitor_unpaired = (ratings["Product_Name"] == "Competitor") & (
        ratings["Respondent_ID"] > 5
    )
    ratings.loc[current_unpaired, "Respondent_ID"] += 100
    ratings.loc[competitor_unpaired, "Respondent_ID"] += 200

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)
    competitor_comparison = result.comparisons[0]

    assert result.best_product == "Current"
    assert result.best_mean == pytest.approx(7)
    assert competitor_comparison.p_value is not None
    assert competitor_comparison.p_value < 0.05
    assert competitor_comparison.higher_mean is False
    assert competitor_comparison.significant is False
    assert result.is_superior is False


def test_paired_t_test_is_available_with_two_matched_respondents():
    ratings = build_ratings(
        {"Current": [8, 9], "Competitor": [6, 7], "Prototype": [4, 5]}
    )

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)

    assert all(item.paired_n == 2 for item in result.comparisons)
    assert all(item.p_value is not None for item in result.comparisons)


def test_each_paired_comparison_uses_only_its_two_products():
    ratings = build_ratings(
        {
            "Current": [9, 8, 9, 8],
            "Competitor": [5, 4, 5, 4],
            "Prototype": [3, 2, 3, 2],
        }
    )
    ratings.loc[ratings["Product_Name"] == "Prototype", "Respondent_ID"] += 100

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)
    comparisons = {item.other_product: item for item in result.comparisons}

    assert comparisons["Competitor"].paired_n == 4
    assert comparisons["Prototype"].paired_n == 0


def test_paired_tests_only_use_respondents_with_both_product_ratings():
    ratings = build_ratings(
        {"Current": [9, 8], "Competitor": [5, 4], "Prototype": [3, 2]}
    )
    ratings.loc[ratings["Product_Name"] == "Competitor", "Respondent_ID"] += 2
    ratings.loc[ratings["Product_Name"] == "Prototype", "Respondent_ID"] += 4

    result = assess_superiority(ratings, selected_product_count=3, product_order=PRODUCTS)

    assert result.status == "ready"
    assert result.is_superior is False
    assert all(item.paired_n == 0 for item in result.comparisons)
    assert all(item.p_value is None for item in result.comparisons)


def test_superiority_handles_insufficient_product_selections_and_availability(tiny_ratings):
    insufficient_product_order = assess_superiority(tiny_ratings, 1, ["Current"])
    fewer_selected = assess_superiority(tiny_ratings, 2, PRODUCTS)
    fewer_available = assess_superiority(
        tiny_ratings.loc[tiny_ratings["Product_Name"] != "Prototype"], 3, PRODUCTS
    )

    assert insufficient_product_order.status == "need_multiple_products"
    assert fewer_selected.status == "select_all_products"
    assert fewer_available.status == "need_all_products_available"


def test_superiority_uses_product_order_for_expected_product_and_comparison_counts():
    product_order = ["Current", "Competitor"]
    ratings = build_ratings({"Current": [8, 7], "Competitor": [5, 4]})
    ratings = ratings.loc[ratings["Product_Name"].isin(product_order)]

    result = assess_superiority(ratings, selected_product_count=2, product_order=product_order)

    assert result.status == "ready"
    assert len(result.comparisons) == len(product_order) - 1


def test_superiority_handles_no_data(tiny_ratings):
    result = assess_superiority(tiny_ratings.iloc[0:0], 3, PRODUCTS)

    assert result.status == "no_data"
    assert result.best_product is None
    assert result.comparisons == ()


def test_loader_reads_the_supplied_workbook_and_product_names():
    workbook_name = "Junior_Automation_Engineer_Exercise.xlsx"
    workbook = None
    for parent in Path(__file__).resolve().parents:
        candidate = parent / workbook_name
        if candidate.is_file():
            workbook = candidate
            break

    assert workbook is not None, f"Could not find {workbook_name} in the project directories."
    ratings, product_order = load_study_data(workbook)

    assert len(ratings) == 450
    assert ratings["Respondent_ID"].nunique() == 150
    assert product_order == ["Current", "Competitor product 1", "Prototype 1"]
    assert set(ratings["Product_Name"].astype(str)) == set(product_order)
    assert isinstance(ratings["Product_Name"].dtype, pd.CategoricalDtype)
    assert not ratings["Product_Name"].cat.ordered
    assert ratings["Product_Name"].cat.categories.tolist() == product_order
    for column in ["Overall_Liking", "Purchase_Intent", *DESCRIPTOR_COLUMNS]:
        assert pd.api.types.is_numeric_dtype(ratings[column])


def test_loader_coerces_malformed_numeric_cells_to_missing_values(tmp_path):
    workbook = tmp_path / "numeric-conversion.xlsx"
    row = {
        "Respondent_ID": 1,
        "Product": 12,
        "Overall_Liking": "not-a-score",
        "Purchase_Intent": "4",
        **{descriptor: "1" if descriptor == "Sweet" else "0" for descriptor in DESCRIPTOR_COLUMNS},
    }
    with pd.ExcelWriter(workbook) as writer:
        pd.DataFrame([row]).to_excel(writer, sheet_name="Data", index=False)
        pd.DataFrame(
            {"Product": [12], "Product_Name": ["Current"]}
        ).to_excel(writer, sheet_name="Product_Codes", index=False)

    ratings, _ = load_study_data(workbook)

    assert pd.isna(ratings.loc[0, "Overall_Liking"])
    assert ratings.loc[0, "Purchase_Intent"] == 4
    assert ratings.loc[0, "Sweet"] == 1
    assert pd.api.types.is_numeric_dtype(ratings["Purchase_Intent"])


def test_loader_rejects_a_missing_workbook(tmp_path):
    with pytest.raises(FileNotFoundError, match="Keep the Excel file beside app.py"):
        load_study_data(tmp_path / "missing.xlsx")


def test_loader_reports_missing_workbook_sheet(tmp_path):
    workbook = tmp_path / "missing-product-codes-sheet.xlsx"
    pd.DataFrame({"placeholder": [1]}).to_excel(workbook, sheet_name="Data", index=False)

    with pytest.raises(ValueError, match="missing required sheet") as error:
        load_study_data(workbook)

    assert str(error.value) == "Workbook is missing required sheet(s): Product_Codes."


def test_loader_reports_missing_data_columns(tmp_path):
    workbook = tmp_path / "missing-columns.xlsx"
    with pd.ExcelWriter(workbook) as writer:
        pd.DataFrame({"Respondent_ID": [1]}).to_excel(writer, sheet_name="Data", index=False)
        pd.DataFrame(
            {"Product": [12], "Product_Name": ["Current"]}
        ).to_excel(writer, sheet_name="Product_Codes", index=False)

    with pytest.raises(ValueError, match="The Data sheet is missing columns"):
        load_study_data(workbook)


def test_loader_reports_invalid_product_code(tmp_path):
    workbook = tmp_path / "unknown-code.xlsx"
    row = {
        "Respondent_ID": 1,
        "Product": 999,
        "Overall_Liking": 7,
        "Purchase_Intent": 4,
        **{descriptor: 0 for descriptor in DESCRIPTOR_COLUMNS},
    }
    with pd.ExcelWriter(workbook) as writer:
        pd.DataFrame([row]).to_excel(writer, sheet_name="Data", index=False)
        pd.DataFrame(
            {"Product": [12], "Product_Name": ["Current"]}
        ).to_excel(writer, sheet_name="Product_Codes", index=False)

    with pytest.raises(ValueError, match="no matching name"):
        load_study_data(workbook)


def test_loader_reports_malformed_product_code_sheet(tmp_path):
    workbook = tmp_path / "malformed-codes.xlsx"
    row = {
        "Respondent_ID": 1,
        "Product": 12,
        "Overall_Liking": 7,
        "Purchase_Intent": 4,
        **{descriptor: 0 for descriptor in DESCRIPTOR_COLUMNS},
    }
    with pd.ExcelWriter(workbook) as writer:
        pd.DataFrame([row]).to_excel(writer, sheet_name="Data", index=False)
        pd.DataFrame({"Product": [12]}).to_excel(
            writer, sheet_name="Product_Codes", index=False
        )

    with pytest.raises(ValueError, match="needs Product and Product_Name"):
        load_study_data(workbook)


def test_summary_functions_handle_empty_or_missing_scores():
    empty = build_ratings({})
    assert mean_scores(empty, "Overall_Liking", PRODUCTS).empty
    assert top_box_percentages(empty, PRODUCTS).empty
    assert descriptor_percentages(empty, PRODUCTS).empty

    missing_scores = build_ratings({"Current": [float("nan")]})
    top_box = top_box_percentages(missing_scores, PRODUCTS).iloc[0]
    assert top_box["overall_n"] == 0
    assert top_box["overall_liking_pct"] == 0
