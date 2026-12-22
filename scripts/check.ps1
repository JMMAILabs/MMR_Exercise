$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VirtualEnvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$Python = if (Test-Path -LiteralPath $VirtualEnvPython) { $VirtualEnvPython } else { "python" }

function Invoke-ProjectCheck {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    Write-Host "`n==> $Name"
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Name failed with exit code $LASTEXITCODE."
    }
}

Push-Location -LiteralPath $ProjectRoot
try {
    Invoke-ProjectCheck -Name "Ruff" -Arguments @(
        "-m", "ruff", "check", "app.py", "analytics.py", "tests"
    )
    Invoke-ProjectCheck -Name "Mypy" -Arguments @(
        "-m", "mypy", "app.py", "analytics.py"
    )
    Invoke-ProjectCheck -Name "Pytest with branch coverage" -Arguments @(
        "-m", "pytest", "--cov=analytics", "--cov-branch",
        "--cov-report=term-missing", "--cov-fail-under=90"
    )
}
finally {
    Pop-Location
}
