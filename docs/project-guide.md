# Project guide

## Dashboard guide

- The product selector and the two score ranges apply to every card. Score ranges include both endpoints.
- **Mean score** switches between Overall Liking and Purchase Intent.
- **Top box** means Overall Liking scores 7–9 or Purchase Intent scores 4–5. Percentages use the currently filtered ratings for that product as the denominator.
- **Descriptors** show the percentage of filtered product ratings where each descriptor equals 1.
- **Superior?** first identifies the product with the highest filtered mean Overall Liking. It then runs two one-tailed paired t-tests, using only respondents with filtered ratings for both products in each comparison. “Superior” requires a higher mean and p < 0.05 in both tests. The paired sample size and p-values are displayed.
- If filters leave no ratings, every card displays a message. Superiority is not assessed unless all three selected products still have data after the score filters.

## Data and implementation notes

The app reads the `Data` and `Product_Codes` sheets directly from the supplied workbook using a path relative to `app.py`. Product codes are mapped to their names before displaying results.

## Technology choices

The dashboard uses a small set of Python tools, each for a specific part of the exercise:

| Tool | Why it is used |
| --- | --- |
| Python | Keeps the dashboard and analysis in the language required by the brief. |
| Streamlit | Provides interactive product and score filters, reruns the analysis when controls change, and serves the dashboard locally without a separate frontend framework. |
| Pandas | Reads the Excel sheets into tables and makes filtering, grouping, percentage, and mean calculations clear and concise. |
| openpyxl | Lets Pandas read the supplied `.xlsx` workbook. |
| Plotly | Renders interactive, labeled charts for score comparisons and descriptor percentages. |
| SciPy | Calculates the one-tailed paired t-tests and their p-values using the matched respondent ratings. |

## Tests and quality checks

On Windows, run the full pre-PR check from PowerShell at the project root. These commands use the Python executable inside `.venv` directly, so you do not need to activate the environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe -m ruff check app.py analytics.py tests
.\.venv\Scripts\python.exe -m mypy app.py analytics.py
.\.venv\Scripts\python.exe -m pytest --cov=analytics --cov-branch --cov-report=term-missing --cov-fail-under=90
```

The equivalent commands for macOS/Linux, also run from the project root, are:

```bash
.venv/bin/python -m pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/python -m ruff check app.py analytics.py tests
.venv/bin/python -m mypy app.py analytics.py
.venv/bin/python -m pytest --cov=analytics --cov-branch --cov-report=term-missing --cov-fail-under=90
```

The test suite checks all **5,400** combinations of product selection and integer score ranges in the pure filter function. Separate tests cover metric boundaries, denominators, paired respondent matching, and the no-results and significant-results paths. Streamlit's `AppTest` exercises representative widget changes and confirms the four cards handle an empty product selection without raising an exception.

Mypy checks the annotated app and analytics modules. Pull requests and pushes to `main` run Ruff, Mypy, and the test suite on Python 3.10 and 3.12. Dependabot checks weekly for Python package and GitHub Actions updates.

## Manual mutation testing

The full mutation run is intentionally manual. Mutmut is configured to mutate only `analytics.py` and run its focused unit tests; it is not part of the PR workflow.

Mutmut needs Linux `fork` support. On Windows, run it in WSL. From a WSL shell in the project directory:

```bash
python3 -m venv .venv-mutation
.venv-mutation/bin/python -m pip install -r requirements.txt -r requirements-dev.txt -r requirements-mutation.txt
.venv-mutation/bin/mutmut run
.venv-mutation/bin/mutmut results
.venv-mutation/bin/mutmut browse
```

`.venv-mutation/bin/mutmut browse` opens an interactive terminal view of the mutants. To inspect one diff directly, use `.venv-mutation/bin/mutmut show <mutant-id>`. For best performance, keep the working copy in WSL's Linux filesystem. Mutmut stores its results locally so a run can be resumed and reviewed; surviving mutants should be triaged rather than treated automatically as defects, since some changes may be behaviorally equivalent.

The latest local run and the review of each surviving mutant are documented in [Mutation Testing: Surviving Mutants](mutation-survivors.md).

The full mutation suite can also be started manually from the repository's **Actions** tab by selecting **Manual mutation testing** and choosing **Run workflow**. The run is not scheduled and is not part of the pull-request checks; its surviving mutants are listed in the workflow summary.

## AI assistance and Author Reviews

OpenAI Codex was used to interpret the brief, implement the dashboard and calculations, and draft the project documentation. The supplied workbook contains 450 ratings from 150 respondents, three product ratings per respondent, and 14 descriptors.

Following the author's review, the project was refined in these areas:

- Added comments around workbook validation, filtering, denominators, paired comparisons, and Streamlit rerun behavior to make the reasoning easier to follow.
- Added `Literal` types for supported score metrics and superiority-analysis statuses.
- Added explicit validation and a clear error for missing `Data` or `Product_Codes` workbook sheets, plus a test for the missing-sheet case.
- Made superiority checks derive the required product and comparison counts from `product_order`, and named the minimum paired-respondent threshold.
- Made the superiority card handle each analysis status explicitly, with a fallback for unsupported statuses.
- Clarified the dashboard subtitle and leading-product label, and added information help for the mean score and paired sample size `n`.
- Changed the Top Box chart colors so they represent its two metrics and do not reuse the product colors from the mean-score chart.
- Added a mutation-survivor report after inspecting the latest Mutmut run.

The full local test suite passes with 29 tests and 100% branch coverage for `analytics.py`. The GitHub Actions CI workflow also completed successfully on Python 3.10 and 3.12 for the dashboard pull request. Ruff and Mypy were run locally as part of the review. The author reviewed the code and can explain the filters, metric denominators, and paired-test logic.

## Submission checklist

The project is published at [JMMAILabs/MMR_Exercise](https://github.com/JMMAILabs/MMR_Exercise). The dashboard implementation and supporting project files are submitted through the pull request.
