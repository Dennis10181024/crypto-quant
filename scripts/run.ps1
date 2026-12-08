param(
    [ValidateSet('all','collect','verify','research','test','demo-init','demo-once','demo-run','demo-parity','demo-status')]
    [string]$Action = 'all',
    [string]$Python,
    [ValidateSet('local-paper','binance-demo','bybit-demo')]
    [string]$DemoAdapter = 'local-paper',
    [string]$DemoDb = 'data/demo/demo_trading.db',
    [double]$Capital = 300,
    [switch]$Notify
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
    if ($Action -like 'demo-*') {
        if ($DemoAdapter -ne 'local-paper') {
            & $venv -c 'import ccxt'
            if ($LASTEXITCODE -ne 0) {
                & $venv -m pip install -r requirements.txt
                if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
            }
        }
        switch ($Action) {
            'demo-init' { & $venv -m crypto_quant.demo_bot --init --db $DemoDb }
            'demo-once' { & $venv -m crypto_quant.demo_bot --once --adapter $DemoAdapter --db $DemoDb --capital $Capital }
            'demo-run' { & $venv -m crypto_quant.demo_bot --daemon --adapter $DemoAdapter --db $DemoDb --capital $Capital }
            'demo-parity' { & $venv -m crypto_quant.demo_parity --db $DemoDb }
            'demo-status' {
                $options = @('--db', $DemoDb)
                if ($Notify) { $options += '--notify' }
                & $venv -m crypto_quant.execution.agent_supervisor @options
            }
        }
        exit $LASTEXITCODE
    }
    & $venv -m crypto_quant.cli $Action
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
