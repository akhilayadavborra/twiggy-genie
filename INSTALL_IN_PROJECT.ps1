# Run this script from the Twiggy Genie project root.
$ErrorActionPreference = "Stop"
$zip = Join-Path $PSScriptRoot "twiggy_submission_pack.zip"
$temp = Join-Path $env:TEMP "twiggy_submission_pack"

if (-not (Test-Path $zip)) {
    throw "Keep twiggy_submission_pack.zip beside this script."
}
if (-not (Test-Path (Join-Path $PWD "backend"))) {
    throw "Run this script from the Twiggy Genie project root."
}

if (Test-Path $temp) { Remove-Item $temp -Recurse -Force }
Expand-Archive -Path $zip -DestinationPath $temp -Force

Copy-Item (Join-Path $temp "README.md") (Join-Path $PWD "README.md") -Force
Copy-Item (Join-Path $temp "ARCHITECTURE.md") (Join-Path $PWD "ARCHITECTURE.md") -Force
Copy-Item (Join-Path $temp ".env.example") (Join-Path $PWD ".env.example") -Force

Write-Host "Created README.md, ARCHITECTURE.md and .env.example in the project root."
Write-Host "Your existing .env and application code were not changed."
