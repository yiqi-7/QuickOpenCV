[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateRange(1, 25)]
    [int]$Day,

    [ValidateSet('3d', 'deploy')]
    [string]$Track = '3d',

    [ValidateSet('Release', 'Debug', 'RelWithDebInfo')]
    [string]$Config = 'Release'
)

$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot
$Lesson = ('d{0:D2}' -f $Day)
$SolutionDir = Join-Path $Root "lessons\$Lesson\solution"

if (-not (Test-Path -LiteralPath $SolutionDir)) {
    throw "Solution directory not found: $SolutionDir"
}

$source = $null
if ($Day -eq 23 -and $Track -eq 'deploy' -and (Test-Path -LiteralPath (Join-Path $SolutionDir 'deploy.cpp'))) {
    $source = Get-Item -LiteralPath (Join-Path $SolutionDir 'deploy.cpp')
} else {
    $candidates = @('solution.cpp', 'solution.py', 'solution.md') | ForEach-Object {
        $candidate = Join-Path $SolutionDir $_
        if (Test-Path -LiteralPath $candidate) { Get-Item -LiteralPath $candidate }
    }
    if ($candidates.Count -gt 0) { $source = $candidates[0] }
}

if (-not $source) {
    throw "No solution.cpp, solution.py, or solution.md found in $SolutionDir"
}

Write-Host "=== RailVisionLab $Lesson complete source ==="
Write-Host "Source: $($source.FullName)"
Write-Host "Guide: $(Join-Path $Root "lessons\$Lesson\README.md")"

Push-Location $Root
try {
    switch ($source.Extension.ToLowerInvariant()) {
        '.py' {
            $py = Get-Command py -ErrorAction SilentlyContinue
            if ($py) {
                & py -3 $source.FullName
            } else {
                & python $source.FullName
            }
            exit $LASTEXITCODE
        }
        '.cpp' {
            $cmake = Get-Command cmake -ErrorAction SilentlyContinue
            if (-not $cmake) { throw 'cmake not found' }
            $buildDir = Join-Path $Root "build\solution-$Lesson"
            $opencvDir = if ($env:OpenCV_DIR) { $env:OpenCV_DIR } else { 'E:/opencv/cmake/opencv4' }
            & $cmake -S $Root -B $buildDir -G 'Visual Studio 16 2019' -A x64 "-DOpenCV_DIR=$opencvDir" "-DLESSON_SOURCE=$($source.FullName)"
            if ($LASTEXITCODE -ne 0) { throw "CMake configure failed: $LASTEXITCODE" }
            & $cmake --build $buildDir --config $Config --target railvision_lesson --parallel 8
            if ($LASTEXITCODE -ne 0) { throw "C++ build failed: $LASTEXITCODE" }
            $exe = Join-Path $buildDir "$Config\railvision_lesson.exe"
            if (-not (Test-Path -LiteralPath $exe)) { throw "Executable not found: $exe" }
            & $exe
            exit $LASTEXITCODE
        }
        '.md' {
            Write-Host "Markdown evidence lesson: $($source.FullName)"
            exit 0
        }
        default { throw "Unsupported source extension: $($source.Extension)" }
    }
} finally {
    Pop-Location
}
