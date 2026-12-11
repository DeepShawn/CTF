param([string] $Destination)
$ErrorActionPreference = "Stop"
$Repo = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
if (-not $Destination) { $Destination = Join-Path $Repo ".venv" }
$Python = Join-Path $Destination "Scripts/python.exe"
if (Get-Command uv -ErrorAction SilentlyContinue) {
    if (-not (Test-Path $Python)) {
        uv venv --python 3.13 $Destination
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
    }
    uv pip install --python $Python (Join-Path $Repo "core")
} else {
    if (-not (Test-Path $Python)) {
        py -3 -m venv $Destination
        if ($LASTEXITCODE) { exit $LASTEXITCODE }
    }
    & $Python -m pip install (Join-Path $Repo "core")
}
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& (Join-Path $Destination "Scripts/ctfkit.exe") --help | Out-Null
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Write-Output "已安装 $(Join-Path $Destination 'Scripts/ctfkit.exe')"
