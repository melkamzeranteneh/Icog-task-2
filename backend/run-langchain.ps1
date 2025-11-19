# Helper PowerShell script to create an isolated virtualenv and install
# LangChain + Pydantic v2 compatible packages. Run this from the `backend`
# directory.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if (Test-Path .venv-langchain) {
    Write-Host "Found existing .venv-langchain. Reusing it."
} else {
    Write-Host "Creating virtual environment '.venv-langchain'..."
    python -m venv .venv-langchain
}

Write-Host "Activating .venv-langchain..."
. .\.venv-langchain\Scripts\Activate.ps1

Write-Host "Upgrading pip/setuptools/wheel..."
python -m pip install --upgrade pip setuptools wheel

Write-Host "Installing LangChain-compatible requirements (pydantic v2)..."
python -m pip install --prefer-binary -r requirements-langchain-pydantic2.txt

Write-Host "Done. To use this env run:"
Write-Host ". .\\.venv-langchain\\Scripts\\Activate.ps1"
