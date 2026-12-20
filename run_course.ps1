[CmdletBinding()]
param(
    [ValidateSet('Build', 'Smoke', 'Doctor', 'Lesson', 'Complete', 'ReferenceAll', 'Dnn')]
    [string]$Mode = 'Build',

    [ValidateRange(1, 25)]
    [int]$Day = 19,

    [switch]$All,

    [switch]$Reference,

    [ValidateSet('vision', '3d', 'deploy')]
    [string]$Track = 'vision',

    [string]$Model,
    [string]$Image,

    [ValidateRange(1, 8192)]
    [int]$Width = 640,

    [ValidateRange(1, 8192)]
    [int]$Height = 640,

    [double]$Scale = 0.00392156862745098,

    [string]$OpenCVDir
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonArgs = @()
$pythonCommand = $null

if (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonCommand = 'py'
    $pythonArgs = @('-3')
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonCommand = 'python'
} elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
    $pythonCommand = 'python3'
} else {
    [Console]::Error.WriteLine('ERROR: Python 3 not found; add py or python to PATH.')
    exit 127
}

$scriptPath = Join-Path $repoRoot 'tools\build_all.py'
$runScriptPath = Join-Path $repoRoot 'tools\run_lesson.py'
$pythonCommandArgs = @($pythonArgs)

switch ($Mode) {
    'Build' {
        $pythonCommandArgs += @($scriptPath)
        if (-not [string]::IsNullOrWhiteSpace($OpenCVDir)) {
            $pythonCommandArgs += @('--opencv-dir', $OpenCVDir)
        }
    }
    'Smoke' {
        $pythonCommandArgs += @($scriptPath, '--smoke-only')
        if (-not [string]::IsNullOrWhiteSpace($OpenCVDir)) {
            $pythonCommandArgs += @('--opencv-dir', $OpenCVDir)
        }
    }
    'Doctor' {
        $pythonCommandArgs += @($scriptPath, '--doctor')
        if (-not [string]::IsNullOrWhiteSpace($OpenCVDir)) {
            $pythonCommandArgs += @('--opencv-dir', $OpenCVDir)
        }
    }
    'Lesson' {
        $pythonCommandArgs += @($runScriptPath, '--day', $Day.ToString(), '--track', $Track)
        if ($Reference) {
            $pythonCommandArgs += '--reference'
        }
    }
    'Complete' {
        if ($All) {
            $pythonCommandArgs += @($runScriptPath, '--complete', '--all-reference', '--track', $Track)
        } else {
            $pythonCommandArgs += @($runScriptPath, '--complete', '--day', $Day.ToString(), '--track', $Track)
        }
    }
    'ReferenceAll' {
        $pythonCommandArgs += @($runScriptPath, '--all-reference', '--track', $Track)
    }
    'Dnn' {
        if ([string]::IsNullOrWhiteSpace($Model) -or [string]::IsNullOrWhiteSpace($Image)) {
            [Console]::Error.WriteLine('ERROR: Dnn mode requires both -Model and -Image.')
            exit 2
        }
        $pythonCommandArgs += @(
            $runScriptPath,
            '--dnn-model', $Model,
            '--image', $Image,
            '--width', $Width.ToString(),
            '--height', $Height.ToString(),
            '--scale', $Scale.ToString([Globalization.CultureInfo]::InvariantCulture)
        )
    }
}

Write-Host "=== RailVisionLab: $Mode ==="
Write-Host "Repository: $repoRoot"
Write-Host "Python: $pythonCommand $($pythonArgs -join ' ')"
Push-Location $repoRoot
try {
    & $pythonCommand @pythonCommandArgs
    $resultCode = $LASTEXITCODE
} catch {
    [Console]::Error.WriteLine("Execution failed: $($_.Exception.Message)")
    $resultCode = 1
} finally {
    Pop-Location
}
exit $resultCode
