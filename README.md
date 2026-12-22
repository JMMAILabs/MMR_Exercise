# Chocolate Tasting Dashboard

An interactive dashboard for the MMR chocolate tasting exercise. It compares average scores, the share of high ratings, and taste and texture words selected by respondents. It also tests whether the product with the highest average overall-liking score is rated significantly higher than each competitor, using only respondents who rated both products.

## Requirements

- Python 3.10 through 3.12 (Python 3.12 is recommended)
- The supplied `Junior_Automation_Engineer_Exercise.xlsx` file in the same folder as `app.py`

The required Python packages and their versions are listed in `requirements.txt`.

## Install and run

### Windows

Download and extract the repository ZIP file to a folder.

Python versions 3.10 through 3.12 are supported; Python 3.12 is recommended. If a supported version of Python is not installed, install it for your Windows account with WinGet (the Windows package manager) by opening PowerShell and typing:

```powershell
winget install --id Python.Python.3.12 -e --scope user
```
This command installs Python for your Windows account only. After installation, close and reopen PowerShell so it can find Python.

Use the next command to navigate to the folder where you extracted the project, the one containing `app.py` (replace the example path with the folder where you extracted it):

```powershell
cd "C:\path\to\MMR_Exercise-main"
```

The next command creates a project-specific environment in `.venv` (if you use Python 3.10 or 3.11, replace `-3.12` with `-3.10` or `-3.11`):

```powershell
py -3.12 -m venv .venv
```

The next commands update its package installer (`pip`), install the required packages, and start the dashboard:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS or Linux

Python versions 3.10 through 3.12 are supported; Python 3.12 is recommended. If a supported version of Python is not installed, use the command for your system below.

On macOS, first install [Homebrew](https://brew.sh/) if you do not already have it, then run:

```bash
brew install python@3.12
```

On Ubuntu 24.04 LTS, use APT (Ubuntu's package manager):

```bash
sudo apt update
sudo apt install python3.12 python3.12-venv
```

Ubuntu may ask for your account password to install these system packages.

Other Linux distributions use different package commands. Follow your distribution's instructions to install Python 3.12 and its virtual environment support.

Then open a terminal and navigate to the folder where you extracted the repository, the one containing `app.py`. For example, if it is in your Downloads folder:

```bash
cd "$HOME/Downloads/MMR_Exercise-main"
```

Replace the example path with the folder where you extracted the repository.

The next command creates a project-specific environment in `.venv` (if you use Python 3.10 or 3.11, replace `python3.12` with that version's command, for example, `python3.11`):

```bash
python3.12 -m venv .venv
```


The next commands update its package installer (`pip`), install the required packages, and start the dashboard:

```bash
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## Open the Dashboard

Streamlit prints a local web address in the terminal (usually `http://localhost:8501`). Open it in a browser on the same computer to use the dashboard.

For dashboard details, technology choices, tests, CI, and mutation testing, see the [project guide](docs/project-guide.md).
