<#
Shortcuts for the Market Entry Explorer. Run from the project folder in PowerShell.

    .\run.ps1 setup       create the virtual environment and install packages (once)
    .\run.ps1 data        download raw data + commune boundaries into data/raw/
    .\run.ps1 data -Latest   same, but fetch the newest releases instead of the pinned ones
    .\run.ps1 build       clean the data and build the tables the dashboard reads (data/marts/)
    .\run.ps1 test        run the tests
    .\run.ps1 lint        check code style (add -Fix to fix what can be fixed automatically)
    .\run.ps1 app         open the dashboard in your browser
    .\run.ps1 all         data + build + test
#>
param(
    [Parameter(Position = 0)]
    [ValidateSet("setup", "data", "build", "test", "lint", "app", "all", "help")]
    [string]$Task = "help",
    [switch]$Latest,
    [switch]$Fix
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

function Assert-Venv {
    if (-not (Test-Path $py)) {
        Write-Host "No virtual environment yet. Run: .\run.ps1 setup" -ForegroundColor Yellow
        exit 1
    }
}

function Invoke-Step([string[]]$PyArgs) {
    & $py @PyArgs
    if ($LASTEXITCODE -ne 0) { Write-Host "Failed: python $PyArgs" -ForegroundColor Red; exit $LASTEXITCODE }
}

switch ($Task) {
    "setup" {
        python -m venv .venv
        & $py -m pip install --upgrade pip
        & $py -m pip install -r requirements-dev.txt
        Write-Host "Setup done. In VS Code, pick .venv as the Python interpreter." -ForegroundColor Green
    }
    "data" {
        Assert-Venv
        $dl = @("-m", "src.ingest.download")
        if ($Latest) { $dl += "--latest" }
        Invoke-Step $dl
        Invoke-Step @("-m", "src.ingest.geo")
    }
    "build"     { Assert-Venv; Invoke-Step @("-m", "src.build") }
    "test"      { Assert-Venv; Invoke-Step @("-m", "pytest", "-q") }
    "lint" {
        Assert-Venv
        if ($Fix) { Invoke-Step @("-m", "ruff", "check", ".", "--fix"); Invoke-Step @("-m", "ruff", "format", ".") }
        else { Invoke-Step @("-m", "ruff", "check", ".") }
    }
    "app"       { Assert-Venv; Invoke-Step @("-m", "streamlit", "run", "app/Home.py") }
    "all" {
        Assert-Venv
        Invoke-Step @("-m", "src.ingest.download")
        Invoke-Step @("-m", "src.ingest.geo")
        Invoke-Step @("-m", "src.build")
        Invoke-Step @("-m", "pytest", "-q")
    }
    default { Get-Content $PSCommandPath -TotalCount 12 | Select-Object -Skip 1 | Write-Host }
}
