[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateRange(1, 25)]
    [int]$Day,
    [ValidateSet('Release', 'Debug', 'RelWithDebInfo')]
    [string]$Config = 'Release',
    [switch]$Run,
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ProgramArgs = @()
)

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Lesson = ('d{0:D2}' -f $Day)
$WorkDir = Join-Path $Root "work\$Lesson"
$Source = Join-Path $WorkDir 'task.cpp'
$BuildDir = Join-Path $Root "build\work-$Lesson"
$OpenCvDir = if ($env:OpenCV_DIR) { $env:OpenCV_DIR } else { 'E:/opencv/cmake/opencv4' }

if (-not (Test-Path -LiteralPath $WorkDir)) {
    & py -3 (Join-Path $Root 'tools\prepare_workspaces.py')
}
if (-not (Test-Path -LiteralPath $Source)) {
    throw "C++ work source not found: $Source. For Python lessons open work\$Lesson\task.py directly."
}

$cmake = Get-Command cmake -ErrorAction Stop
Write-Host "=== Build learner source $Lesson ==="
Write-Host "Source: $Source"
& $cmake.Source -S $Root -B $BuildDir -G 'Visual Studio 16 2019' -A x64 "-DOpenCV_DIR=$OpenCvDir" "-DLESSON_SOURCE=$Source"
if ($LASTEXITCODE -ne 0) { throw "CMake configure failed: $LASTEXITCODE" }
& $cmake.Source --build $BuildDir --config $Config --target railvision_lesson --parallel 8
if ($LASTEXITCODE -ne 0) { throw "Build failed: $LASTEXITCODE" }

if ($Run) {
    $exe = Join-Path $BuildDir "$Config\railvision_lesson.exe"
    if (-not (Test-Path -LiteralPath $exe)) { throw "Executable not found: $exe" }
    Push-Location $Root
    try {
        if ($ProgramArgs.Count -gt 0) { & $exe @ProgramArgs } else { & $exe }
        exit $LASTEXITCODE
    } finally { Pop-Location }
}
