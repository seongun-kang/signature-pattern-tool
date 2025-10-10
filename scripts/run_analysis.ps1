$ErrorActionPreference = "Stop"
$scriptRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptRoot
$env:PYTHONPATH = "$projectRoot\src"
python "$scriptRoot\run_analysis.py" @Args
