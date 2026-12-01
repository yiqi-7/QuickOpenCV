# Standalone build helper for this study unit.
param(
    [Parameter(Position = 0)]
    [string]$Target = '',
    [ValidateSet('Release', 'Debug', 'RelWithDebInfo')]
    [string]$Config = 'Release',
    [switch]$Run,
    [switch]$Reconfigure,
    [switch]$SkipConfigure,
    [switch]$List,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ProgramArgs = @()
)

$ErrorActionPreference = 'Stop'
$UnitRoot = $PSScriptRoot
$RepoRoot = (Resolve-Path (Join-Path $UnitRoot '..\..')).Path
$BuildDir = Join-Path $UnitRoot 'build'
$OpenCvDir = 'E:/opencv/cmake/opencv4'
$Generator = 'Visual Studio 16 2019'

function Find-CMake {
    $cmd = Get-Command cmake -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fallback = 'E:\CMake\cmake-3.31.12-windows-x86_64\bin\cmake.exe'
    if (Test-Path -LiteralPath $fallback) { return $fallback }
    throw 'cmake not found. Add CMake to PATH, or install it and retry.'
}

function Get-Targets {
    Get-ChildItem -LiteralPath (Join-Path $UnitRoot 'code') -Filter *.cpp -ErrorAction SilentlyContinue |
        ForEach-Object { $_.BaseName } |
        Sort-Object -Unique
}

$cmake = Find-CMake
$known = @(Get-Targets)

if ($List) {
    Write-Host "Available targets in $UnitRoot"
    if ($known.Count -eq 0) {
        Write-Host '  No .cpp files yet.' -ForegroundColor Yellow
    } else {
        $known | ForEach-Object { Write-Host "  $_" }
    }
    exit 0
}

$cacheFile = Join-Path $BuildDir 'CMakeCache.txt'
if ($SkipConfigure -and -not $Reconfigure -and (Test-Path -LiteralPath $cacheFile)) {
    Write-Host '[configure] skipped (-SkipConfigure)' -ForegroundColor DarkGray
} else {
    Write-Host "[configure] $Generator x64, OpenCV_DIR=$OpenCvDir" -ForegroundColor Cyan
    & $cmake -S $UnitRoot -B $BuildDir -G $Generator -A x64 "-DOpenCV_DIR=$OpenCvDir"
    if ($LASTEXITCODE -ne 0) { throw "cmake configure failed (exit $LASTEXITCODE)" }
}

$buildArgs = @('--build', $BuildDir, '--config', $Config, '--parallel', '8')
if ($Target) { $buildArgs += @('--target', $Target) }
Write-Host "[build] $($buildArgs -join ' ')" -ForegroundColor Cyan
& $cmake @buildArgs
$code = $LASTEXITCODE
if ($code -ne 0) {
    Write-Host "Build failed (exit $code)." -ForegroundColor Red
    if ($Target -and ($known -notcontains $Target)) {
        Write-Host "Target '$Target' does not exist in this unit. Available targets:" -ForegroundColor Yellow
        $known | ForEach-Object { Write-Host "  $_" }
    }
    exit $code
}

if ($Run) {
    if (-not $Target) { throw '-Run needs a target, e.g. .\build.ps1 03_image_properties -Run' }
    $exe = Join-Path $BuildDir "$Config\$Target.exe"
    if (-not (Test-Path -LiteralPath $exe)) { throw "executable not found: $exe" }
    Write-Host "[run] $exe" -ForegroundColor Cyan
    $previousConsoleEncoding = [Console]::OutputEncoding
    $previousPipelineEncoding = $OutputEncoding
    $utf8ConsoleEncoding = New-Object System.Text.UTF8Encoding($false)
    try {
        [Console]::OutputEncoding = $utf8ConsoleEncoding
        $OutputEncoding = $utf8ConsoleEncoding
        # Run from repository root because tutorial paths are repository-relative.
        Push-Location $RepoRoot
        try {
            if ($ProgramArgs.Count -gt 0) { & $exe @ProgramArgs }
            else { & $exe }
            $runCode = $LASTEXITCODE
        } finally {
            Pop-Location
        }
    } finally {
        [Console]::OutputEncoding = $previousConsoleEncoding
        $OutputEncoding = $previousPipelineEncoding
    }
    exit $runCode
}

Write-Host "[done] $Config binaries in $BuildDir\$Config\" -ForegroundColor Green
