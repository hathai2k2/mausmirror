$ErrorActionPreference = 'Stop'

$Repo = 'hathai2k2/mausmirror'
$ApiUrl = "https://api.github.com/repos/$Repo/releases/latest"
$InstallDir = Join-Path $env:LOCALAPPDATA 'Programs\MausMirror'
$TempZip = Join-Path $env:TEMP 'mausmirror-windows-x64.zip'

Write-Host '==> Checking latest MausMirror release...'
$Release = Invoke-RestMethod -Uri $ApiUrl -Headers @{ 'User-Agent' = 'MausMirror-Setup' }
$Asset = $Release.assets | Where-Object { $_.name -like '*-windows-x64.zip' } | Select-Object -First 1
if (-not $Asset) {
    throw 'Windows release asset not found.'
}

Write-Host "==> Downloading $($Asset.name)..."
Invoke-WebRequest -Uri $Asset.browser_download_url -OutFile $TempZip

Get-Process -Name 'MausMirror' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300

if (Test-Path $InstallDir) {
    Remove-Item -Path $InstallDir -Recurse -Force
}
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
Expand-Archive -Path $TempZip -DestinationPath $InstallDir -Force
Remove-Item -Path $TempZip -Force -ErrorAction SilentlyContinue

$ExePath = Join-Path $InstallDir 'MausMirror.exe'
if (-not (Test-Path $ExePath)) {
    throw "MausMirror.exe missing after extraction in $InstallDir"
}

$WshShell = New-Object -ComObject WScript.Shell
$StartMenuShortcut = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\MausMirror.lnk'
$DesktopShortcut = Join-Path $env:USERPROFILE 'Desktop\MausMirror.lnk'

foreach ($ShortcutPath in @($StartMenuShortcut, $DesktopShortcut)) {
    $Sc = $WshShell.CreateShortcut($ShortcutPath)
    $Sc.TargetPath = $ExePath
    $Sc.WorkingDirectory = $InstallDir
    $Sc.Description = 'MausMirror Android Wireless Mirroring'
    $Sc.Save()
}

Write-Host "Done! Installed at $ExePath."
Start-Process -FilePath $ExePath
