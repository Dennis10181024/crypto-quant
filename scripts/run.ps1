param(
    [ValidateSet('all','collect','verify','research','test')]
    [string]$Action = 'all',
    [string]$Python
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
    $venv = Join-Path $root '.venv\Scripts\python.exe'
    if (!(Test-Path -LiteralPath $venv)) {
        if (!$Python) {
            $launcher = Get-Command py -ErrorAction SilentlyContinue
            if ($launcher) {
                & $launcher.Source -3 -m venv .venv
            }
            if (!(Test-Path -LiteralPath $venv)) { & python -m venv .venv }
        } else {
            & $Python -m venv .venv
        }
        if (!(Test-Path -LiteralPath $venv)) { throw 'Windows Python 3.10+ with venv is required.' }
    }
    & $venv -c 'import crypto_quant, scipy, pyarrow, pytest, tabulate'
    if ($LASTEXITCODE -ne 0) {
        & $venv -m pip install -e '.[test]'
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    & $venv -m crypto_quant.cli $Action
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
