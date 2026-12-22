# Mutation Testing: Surviving Mutants

## Latest run

- Command: `mutmut run` (Mutmut 3.10.0, Ubuntu on WSL)
- Scope: `analytics.py`, tested with `tests/test_analytics.py`
- Mutants generated: 411
- Killed: 395
- Survived: 16
- Mutation score by killed mutants: 96.1%
- Full pytest suite: 29 passed, 100% branch coverage for `analytics.py`

The survivors below were inspected against the current implementation and its supported inputs. A surviving mutant does not by itself mean production code is wrong: some mutations are equivalent under the function's preconditions, and some change diagnostics without changing calculations.

## Workbook validation messages

| Mutant | Change | Why no production fix is needed |
| --- | --- | --- |
| `load_study_data__mutmut_17` | Changes the separator between missing sheet names. | Only the wording of a validation error changes. The missing-sheet detection and exception type are unchanged. |
| `load_study_data__mutmut_51` | Changes the separator between missing data-column names. | Only the wording of a validation error changes. The missing-column detection and exception type are unchanged. |
| `load_study_data__mutmut_62` | Adds `XX` around the invalid product-code message. | Only the diagnostic text changes; code mapping and rejection behavior are unchanged. |
| `load_study_data__mutmut_89` | Adds `XX` around the missing product-code mapping message. | Only the diagnostic text changes; the invalid mapping is still rejected. |
| `load_study_data__mutmut_90` | Changes capitalization in the missing product-code mapping message. | Only capitalization changes; the validation behavior is unchanged. |

The loader tests assert the error type and a meaningful part of each message rather than treating all punctuation and capitalization as a strict interface. Exact-message assertions could kill these mutants, but would add brittle wording checks without improving data validation.

## Filter inclusivity

| Mutant | Change | Why no production fix is needed |
| --- | --- | --- |
| `filter_ratings__mutmut_15` | Removes `inclusive="both"` from the Overall Liking `between` call. | Pandas `Series.between` defaults to inclusive endpoints, so this has the same behavior. |
| `filter_ratings__mutmut_26` | Removes `inclusive="both"` from the Purchase Intent `between` call. | Same equivalent default as above. The exhaustive test covers all 5,400 filter combinations, including endpoints. |

Keeping `inclusive="both"` in production is still useful because it makes the dashboard's endpoint rule explicit to readers.

## Grouping and paired-data construction

| Mutant | Change | Why no production fix is needed |
| --- | --- | --- |
| `assess_superiority__mutmut_28` | Changes `observed=True` to `observed=None` when calculating means. | The function first verifies that every product in `product_order` is present. Including unobserved categories therefore does not add an empty product to this mean calculation. |
| `assess_superiority__mutmut_30` | Removes the `observed` argument from the means `groupby`. | The resulting groups contain the same products under the all-products-present precondition. |
| `assess_superiority__mutmut_34` | Changes `observed=True` to `observed=False` when calculating means. | Same reasoning: all expected product categories must already be present before this grouping runs. |
| `assess_superiority__mutmut_54` | Changes pivot-table `observed=True` to `observed=None`. | The paired frame is subsequently reindexed to the two products in the comparison, removing any extra unobserved category columns. |
| `assess_superiority__mutmut_58` | Removes `aggfunc="mean"` from `pivot_table`. | Pandas uses `mean` as the default aggregation for `pivot_table`, so duplicate respondent/product rows are still averaged. |
| `assess_superiority__mutmut_59` | Removes `observed=True` from `pivot_table`. | Any extra categorical columns are removed by the following explicit reindex before missing pairs are dropped. |
| `assess_superiority__mutmut_84` | Changes pivot-table `observed=True` to `observed=False`. | As above, the subsequent reindex retains only the leading product and the current alternative before pairing. |
| `assess_superiority__mutmut_86` | Changes `pair.reindex(columns=[best_product, other_product])` to `pair.reindex(columns=None)`. | The pivot input has already been restricted to those two products, and both are known to be present. The test accesses scores by product name, so the explicit ordering does not change the paired observations. |

The explicit `observed`, `aggfunc`, and column reindexing are retained because they communicate intent and make the paired-data shape easier to review, even where current library defaults or earlier guards make a mutation equivalent.

## Warning filter

| Mutant | Change | Why no production fix is needed |
| --- | --- | --- |
| `assess_superiority__mutmut_92` | Removes `RuntimeWarning` from `warnings.simplefilter`, which broadens suppression to warning classes generally. | This affects only warning visibility around SciPy's test call, not calculated p-values or superiority decisions. The production code already uses the narrower `RuntimeWarning` filter, which is preferable because unrelated warnings remain visible. No production change is needed; a test for warning-filter scope would be optional if that diagnostic policy needs to be enforced automatically. |

## Conclusion

The surviving changes do not reveal a needed correction to the analytics calculations. They consist of equivalent Pandas defaults, message-text variations, and one broader warning-suppression mutation where the real code is already more conservative. The current implementation therefore remains unchanged based on this mutation run.
