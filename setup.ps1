<#
Initialize CineMood locally without rebuilding valid artifacts.

Examples:
  .\setup.ps1
  .\setup.ps1 -RefreshData
  .\setup.ps1 -SkipData
#>
[CmdletBinding()]
param(
  [switch]$RefreshData,
  [switch]$SkipData,
  [switch]$SkipModel,
  [switch]$SkipEmbeddings
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = (Resolve-Path $PSScriptRoot).Path
$BackendRoot = Join-Path $ProjectRoot 'backend'
$Python = Join-Path $BackendRoot '.venv\Scripts\python.exe'

function Invoke-ProjectStep([string]$Description, [string[]]$Arguments) {
  Write-Host ""
  Write-Host "== $Description ==" -ForegroundColor Cyan
  & $Python @Arguments
  if ($LASTEXITCODE -ne 0) { throw "Step failed: $Description" }
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  throw 'uv is required. Install it with: py -3.12 -m pip install --user uv'
}
Push-Location $BackendRoot
try {
  uv sync --locked --python 3.12
  if (-not (Test-Path $Python)) { throw "Backend environment was not created at $Python" }
  if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env' }

  $Database = Join-Path $BackendRoot 'data\cinemood.sqlite3'
  $Snapshot = Join-Path $BackendRoot 'data\raw\movies\current.json'
  if (-not $SkipData -and ($RefreshData -or -not (Test-Path $Database) -or -not (Test-Path $Snapshot))) {
    $dataArgs = @('scripts/setup_data.py')
    if ($RefreshData) { $dataArgs += '--refresh' }
    Invoke-ProjectStep 'Acquire, preprocess, build and validate catalog' $dataArgs
  } elseif (-not $SkipData) {
    Write-Host 'Reusing existing catalog and source snapshots.' -ForegroundColor DarkGray
  }

  $Model = Join-Path $BackendRoot 'data\models\1110a243fdf4706b3f48f1d95db1a4f5529b4d41\model.onnx'
  if (-not $SkipModel -and -not (Test-Path $Model)) {
    Invoke-ProjectStep 'Download and validate pinned MiniLM model' @('scripts/setup_nlp_model.py')
  } elseif (-not $SkipModel) {
    Write-Host 'Reusing existing MiniLM model.' -ForegroundColor DarkGray
  }

  $Pointer = Join-Path $BackendRoot 'data\embeddings\current.json'
  if (-not $SkipEmbeddings -and -not (Test-Path $Pointer)) {
    Invoke-ProjectStep 'Build and publish content embeddings' @('scripts/build_embeddings.py', '--batch-size', '32', '--threads', '2')
  } elseif (-not $SkipEmbeddings) {
    Write-Host 'Reusing existing embedding snapshot.' -ForegroundColor DarkGray
  }
  Write-Host ""
  Write-Host 'CineMood setup is ready.' -ForegroundColor Green
  Write-Host 'Backend:  .\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000'
  Write-Host 'Frontend: cd frontend; npm ci; npm run dev'
} finally {
  Pop-Location
}
