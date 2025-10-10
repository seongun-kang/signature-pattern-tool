# PowerShell wrapper for database initialization
# Usage: .\scripts\init_database.ps1 [-Drop] [-Test]

param(
    [switch]$Drop,
    [switch]$Test
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

# Change to project root
Push-Location $ProjectRoot

try {
    # Activate virtual environment if it exists
    if (Test-Path ".venv\Scripts\Activate.ps1") {
        Write-Host "Activating virtual environment..." -ForegroundColor Cyan
        & .venv\Scripts\Activate.ps1
    }
    
    # Build arguments
    $args = @()
    if ($Drop) { $args += "--drop" }
    if ($Test) { $args += "--test" }
    
    # Run Python script
    python scripts/init_database.py @args
    
} finally {
    Pop-Location
}

