# Chocolate Tasting Dashboard

An interactive dashboard for the MMR chocolate tasting exercise. It compares products across average scores, high-score percentages, taste and texture descriptors, and paired significance tests.

## Requirements

- Python 3.10 or newer
- The supplied `Junior_Automation_Engineer_Exercise.xlsx` file in the same folder as `app.py`

The Python package versions are pinned in `requirements.txt`.

## Install and run

### Windows PowerShell

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

Streamlit prints a local URL in the terminal (usually `http://localhost:8501`). Open that URL in a browser.

For dashboard details, technology choices, tests, CI, and mutation testing, see the [project guide](docs/project-guide.md).
