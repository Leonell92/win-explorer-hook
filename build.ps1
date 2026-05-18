# Build Win Explorer Hook
# Run from the project directory: .\build.ps1

param(
    [switch]$Install,
    [switch]$Clean
)

$ProjectDir = $PSScriptRoot

if ($Clean) {
    Write-Host "Cleaning build artefacts..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force "$ProjectDir\build"    -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force "$ProjectDir\dist"     -ErrorAction SilentlyContinue
    Remove-Item -Recurse -Force "$ProjectDir\__pycache__" -ErrorAction SilentlyContinue
    Write-Host "Clean done." -ForegroundColor Green
}

if ($Install) {
    Write-Host "Installing dependencies..." -ForegroundColor Cyan
    pip install -r "$ProjectDir\requirements.txt"
    if ($LASTEXITCODE -ne 0) { Write-Error "pip install failed."; exit 1 }
    Write-Host "Dependencies installed." -ForegroundColor Green
}

Write-Host "Building with PyInstaller..." -ForegroundColor Cyan
Set-Location $ProjectDir
pyinstaller WinExplorerHook.spec --noconfirm

if ($LASTEXITCODE -eq 0) {
    $exe = "$ProjectDir\dist\WinExplorerHook.exe"
    if (Test-Path $exe) {
        Write-Host "Build succeeded: $exe" -ForegroundColor Green
    }
} else {
    Write-Error "PyInstaller build failed."
    exit 1
}
