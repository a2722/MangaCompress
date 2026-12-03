# Create a desktop shortcut that starts MangaCompress without a console window.
$ErrorActionPreference = 'Stop'

$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path $dir 'run_gui.py'
if (-not (Test-Path $script)) { throw "run_gui.py not found in $dir" }

$pyw = Get-Command pyw.exe -ErrorAction SilentlyContinue
$pythonw = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if (-not $pythonw) {
    throw 'pythonw.exe not found. Install Python 3 and add it to PATH.'
}

if ($pyw) {
    $target = $pyw.Source
    $arguments = '-3 "' + $script + '"'
} else {
    $target = $pythonw.Source
    $arguments = '"' + $script + '"'
}

$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'MangaCompress.lnk'

$sc = $ws.CreateShortcut($lnkPath)
$sc.TargetPath = $target
$sc.Arguments = $arguments
$sc.WorkingDirectory = $dir
$sc.IconLocation = "$($pythonw.Source),0"
$sc.Description = 'Manga / comic batch compressor'
$sc.Save()

Write-Host "Shortcut created: $lnkPath"
