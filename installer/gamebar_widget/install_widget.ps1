# Helper script to enable localhost loopback & sideload Aqim Xbox Game Bar Widget (.msix)
param(
    [string]$MsixPath = ".\AqimGameBarWidget.msix"
)

Write-Host "Installing Aqim Xbox Game Bar Widget..." -ForegroundColor Green
if (Test-Path $MsixPath) {
    Add-AppxPackage -Path $MsixPath
} else {
    Write-Host "MSIX package not found at: $MsixPath" -ForegroundColor Yellow
}

# Allow the Game Bar UWP widget to read live prayer times from AqimOverlay (127.0.0.1:47821)
CheckNetIsolation LoopbackExempt -a -n="IMMortal8.AqimGameBarWidget_*" 2>$null
Write-Host "Done! Press Win+G in any fullscreen game and pin 'Aqim' widget." -ForegroundColor Cyan
